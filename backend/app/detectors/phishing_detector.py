"""
Phishing & Fraudulent Link Scanner.

Strictly safe URL analysis:
- Never opens malicious links in browser or renders remote HTML.
- Blocks SSRF against private/loopback/link-local IPs before any passive TLS/HEAD probe.
- Detects typosquatting (Levenshtein distance), IDN homographs, IP URLs, suspicious TLDs,
  brand impersonation in subdomains/paths, credential harvesting terms, and redirect anomalies.
"""

from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse
import ipaddress
import re
import socket
import ssl
import tldextract
import httpx

from app.services.ml_trainer import model_registry
from app.services.shap_explainer import explain_tabular_model_shap


PROTECTED_BRANDS = [
    "sbi", "onlinesbi", "hdfcbank", "icicibank", "axisbank", "kotak", "npci",
    "paytm", "phonepe", "googlepay", "gpay", "bhim", "amazon", "flipkart",
    "epfindia", "incometax", "uidai", "aadhaar", "digilocker", "irctc",
    "whatsapp", "google", "microsoft", "paypal", "apple", "netflix", "facebook",
]

SUSPICIOUS_TLDS = {
    "xyz", "top", "click", "tk", "ml", "ga", "cf", "gq", "loan", "buzz",
    "work", "monster", "icu", "cam", "rest", "surf", "zip", "mov",
}

PHISHING_PATH_KEYWORDS = {
    "login", "signin", "verify", "kyc", "update", "pan", "aadhaar", "otp",
    "secure", "account", "suspend", "blocked", "refund", "claim", "reward",
    "lottery", "wallet", "upi", "webscr", "confirm", "unlock",
}

URL_SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "rb.gy", "cutt.ly", "is.gd", "shorturl.at", "ow.ly"}


def _levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        return _levenshtein(b, a)
    if len(b) == 0:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a):
        curr = [i + 1]
        for j, cb in enumerate(b):
            ins = prev[j + 1] + 1
            dele = curr[j] + 1
            sub = prev[j] + (ca != cb)
            curr.append(min(ins, dele, sub))
        prev = curr
    return prev[-1]


def _is_public_host(hostname: str) -> Tuple[bool, Optional[str]]:
    """Resolve hostname and ensure it is NOT private, loopback, reserved, or link-local (SSRF guard)."""
    try:
        # Direct IP literal check
        try:
            ip_obj = ipaddress.ip_address(hostname)
            if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved or ip_obj.is_multicast:
                return False, str(ip_obj)
            return True, str(ip_obj)
        except ValueError:
            pass

        infos = socket.getaddrinfo(hostname, None, proto=socket.IPPROTO_TCP)
        for info in infos:
            ip_str = info[4][0]
            ip_obj = ipaddress.ip_address(ip_str)
            if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved or ip_obj.is_multicast:
                return False, ip_str
        return True, infos[0][4][0] if infos else None
    except Exception:
        return False, None


def _inspect_tls_and_headers(url: str, hostname: str, scheme: str) -> Dict[str, Any]:
    """Passive, SSRF-guarded TLS certificate & redirect check (never executes scripts)."""
    is_pub, resolved_ip = _is_public_host(hostname)
    if not is_pub:
        return {
            "resolved_ip": resolved_ip,
            "tls_checked": False,
            "tls_valid": None,
            "tls_issuer": None,
            "tls_expires": None,
            "redirects": [],
            "note": "Live network probe skipped (host unreachable, unresolvable, or restricted private IP).",
        }

    tls_info: Dict[str, Any] = {
        "resolved_ip": resolved_ip,
        "tls_checked": False,
        "tls_valid": None,
        "tls_issuer": None,
        "tls_expires": None,
        "redirects": [],
        "note": "",
    }

    if scheme == "https":
        try:
            ctx = ssl.create_default_context()
            with socket.create_connection((hostname, 443), timeout=2.5) as sock:
                with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                    cert = ssock.getpeercert()
                    tls_info["tls_checked"] = True
                    tls_info["tls_valid"] = True
                    issuer_dict = dict(x[0] for x in cert.get("issuer", [])) if cert else {}
                    tls_info["tls_issuer"] = issuer_dict.get("organizationName") or issuer_dict.get("commonName")
                    tls_info["tls_expires"] = cert.get("notAfter") if cert else None
        except ssl.SSLError as exc:
            tls_info["tls_checked"] = True
            tls_info["tls_valid"] = False
            tls_info["note"] = f"TLS certificate verification warning: {exc}"
        except Exception as exc:
            tls_info["note"] = f"TLS check timed out or refused: {type(exc).__name__}"

    # Safe HEAD request only to observe redirects without downloading page body
    try:
        with httpx.Client(timeout=2.5, follow_redirects=False) as client:
            resp = client.head(url, headers={"User-Agent": "TrustGuardURLInspector/1.0"})
            if 300 <= resp.status_code < 400 and resp.headers.get("location"):
                tls_info["redirects"].append({
                    "status": resp.status_code,
                    "location": resp.headers.get("location")[:200],
                })
    except Exception:
        pass

    return tls_info


def analyze_url(raw_url: str, check_network: bool = True) -> Dict[str, Any]:
    url_str = (raw_url or "").strip()
    if not url_str:
        return {"success": False, "error": "Please enter a URL to scan."}

    if not re.match(r"^https?://", url_str, flags=re.IGNORECASE):
        url_str = "http://" + url_str

    parsed = urlparse(url_str)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return {"success": False, "error": "Invalid URL format. Only http:// and https:// URLs are supported."}

    hostname = (parsed.hostname or "").lower()
    if not hostname:
        return {"success": False, "error": "Could not extract a valid hostname from the URL."}

    ext = tldextract.extract(hostname)
    domain_root = ext.domain.lower()
    suffix = ext.suffix.lower()
    subdomain = ext.subdomain.lower()
    registered_domain = f"{domain_root}.{suffix}" if suffix else domain_root

    indicators: List[Dict[str, Any]] = []
    score = 0.0

    # 1. HTTPS check
    if parsed.scheme.lower() != "https":
        score += 18.0
        indicators.append({
            "indicator": "Insecure HTTP protocol (no TLS encryption)",
            "detail": "Link uses unencrypted http:// instead of https://.",
            "severity": "MEDIUM",
        })

    # 2. IP-based URL
    is_ip = False
    try:
        ipaddress.ip_address(hostname)
        is_ip = True
    except ValueError:
        pass
    if is_ip:
        score += 35.0
        indicators.append({
            "indicator": "Direct IP-address URL",
            "detail": f"URL points directly to IP address ({hostname}) instead of a registered brand domain.",
            "severity": "HIGH",
        })

    # 3. @ credential/userinfo obfuscation
    if "@" in parsed.netloc:
        score += 32.0
        indicators.append({
            "indicator": "URL '@' authority obfuscation",
            "detail": "Contains '@' before host, a classic trick to disguise the true destination domain.",
            "severity": "HIGH",
        })

    # 4. Punycode / IDN homograph
    if "xn--" in hostname:
        score += 28.0
        indicators.append({
            "indicator": "Punycode / Internationalized Domain (IDN)",
            "detail": "Hostname contains 'xn--' encoding, which can disguise lookalike homograph characters.",
            "severity": "HIGH",
        })

    # 5. Suspicious TLD
    tld_parts = suffix.split(".")
    if any(t in SUSPICIOUS_TLDS for t in tld_parts):
        score += 20.0
        indicators.append({
            "indicator": f"High-risk / abused TLD (.{suffix})",
            "detail": f"Top-level domain '.{suffix}' is frequently associated with disposable phishing campaigns.",
            "severity": "MEDIUM",
        })

    # 6. URL shortener
    if registered_domain in URL_SHORTENERS:
        score += 18.0
        indicators.append({
            "indicator": "URL shortener masks true destination",
            "detail": f"Uses shortening service ({registered_domain}); true target domain is hidden until redirect.",
            "severity": "MEDIUM",
        })

    # 7. Excessive URL length & subdomains
    if len(url_str) > 85:
        score += 10.0
        indicators.append({
            "indicator": "Unusually long URL",
            "detail": f"Length is {len(url_str)} characters, often used to push deceptive parameters off-screen.",
            "severity": "LOW",
        })
    sub_count = len([s for s in subdomain.split(".") if s])
    if sub_count >= 3:
        score += 18.0
        indicators.append({
            "indicator": "Excessive subdomain nesting",
            "detail": f"Contains {sub_count} subdomain levels ({subdomain}), often used to mimic official portals.",
            "severity": "MEDIUM",
        })

    # 8. Typosquatting & brand impersonation
    full_path_query = f"{parsed.path} {parsed.query}".lower()
    matched_brand = None
    for brand in PROTECTED_BRANDS:
        # Brand appears in subdomain or path while root domain is NOT the brand
        if (brand in subdomain or brand in full_path_query) and brand not in domain_root:
            matched_brand = brand
            score += 34.0
            indicators.append({
                "indicator": f"Brand impersonation in subdomain/path ({brand})",
                "detail": f"Mentions '{brand}' outside the main domain '{registered_domain}'.",
                "severity": "CRITICAL",
            })
            break

        # Typosquatting: domain_root is 1-2 edits away from protected brand, or contains brand + extra chars
        if domain_root and domain_root != brand:
            if brand in domain_root and len(domain_root) > len(brand):
                # e.g. sbi-kyc-update.xyz or paytm-reward.com
                matched_brand = brand
                score += 32.0
                indicators.append({
                    "indicator": f"Lookalike / combo-squatting domain mimicking '{brand}'",
                    "detail": f"Domain '{registered_domain}' embeds '{brand}' alongside extra words/hyphens.",
                    "severity": "HIGH",
                })
                break
            if len(brand) >= 5 and _levenshtein(domain_root, brand) <= 1:
                matched_brand = brand
                score += 36.0
                indicators.append({
                    "indicator": f"Typosquatting similarity to '{brand}'",
                    "detail": f"Domain '{domain_root}' differs by only 1 character from '{brand}'.",
                    "severity": "CRITICAL",
                })
                break

    # 9. Suspicious login / KYC / credential keywords in URL
    kw_hits = [kw for kw in PHISHING_PATH_KEYWORDS if kw in f"{subdomain} {domain_root} {full_path_query}"]
    if kw_hits:
        pts = min(24.0, len(kw_hits) * 7.0)
        score += pts
        indicators.append({
            "indicator": "Credential / KYC harvesting keywords in URL",
            "detail": f"Detected sensitive lure terms: {', '.join(kw_hits[:6])}.",
            "severity": "HIGH" if len(kw_hits) >= 2 else "MEDIUM",
        })

    # 10. Passive TLS & Redirect inspection
    net_info = _inspect_tls_and_headers(url_str, hostname, parsed.scheme.lower()) if check_network else {
        "resolved_ip": None,
        "tls_checked": False,
        "tls_valid": None,
        "tls_issuer": None,
        "tls_expires": None,
        "redirects": [],
        "note": "Passive network inspection skipped.",
    }
    if net_info.get("tls_valid") is False:
        score += 25.0
        indicators.append({
            "indicator": "Invalid or untrusted TLS certificate",
            "detail": net_info.get("note") or "SSL certificate verification failed.",
            "severity": "HIGH",
        })
    if net_info.get("redirects"):
        score += 12.0
        indicators.append({
            "indicator": "HTTP redirect detected",
            "detail": f"Redirects to {net_info['redirects'][0]['location']}",
            "severity": "MEDIUM",
        })

    # Structural URL ML prediction + real SHAP LinearExplainer explanation
    model_registry.ensure_models_loaded()
    min_brand_dist = min((_levenshtein(domain_root, b) for b in PROTECTED_BRANDS), default=6) if domain_root else 6
    digit_ratio = sum(1 for c in url_str if c.isdigit()) / max(1, len(url_str))
    url_vec = [
        float(len(url_str)),
        float(sub_count),
        1.0 if is_ip else 0.0,
        1.0 if any(t in SUSPICIOUS_TLDS for t in tld_parts) else 0.0,
        1.0 if (matched_brand is not None and (matched_brand in subdomain or matched_brand in full_path_query)) else 0.0,
        float(min_brand_dist),
        float(len(kw_hits)),
        1.0 if ("@" in parsed.netloc or registered_domain in URL_SHORTENERS) else 0.0,
        1.0 if parsed.scheme.lower() == "https" else 0.0,
        round(float(digit_ratio), 4),
    ]
    ml_prob = float(model_registry.phishing_pipeline.predict_proba([url_vec])[0][1])
    shap_info = explain_tabular_model_shap(model_key="phishing", feature_vector=url_vec)

    score = min(99.0, max(score, round(ml_prob * 65.0 + score * 0.45, 1)) if score >= 20 else round(0.75 * score + 0.25 * ml_prob * 100.0, 1))
    if score >= 75:
        risk_level = "CRITICAL"
        threat_cat = "High-Risk Phishing / Brand Impersonation"
    elif score >= 50:
        risk_level = "HIGH"
        threat_cat = "Suspicious Phishing / Credential Lure"
    elif score >= 25:
        risk_level = "MEDIUM"
        threat_cat = "Potentially Risky or Unverified Link"
    else:
        risk_level = "LOW"
        threat_cat = "No Strong Phishing Indicators Detected"

    confidence = 70.0 + (12.0 if net_info.get("tls_checked") else 0.0) + (8.0 if indicators else 4.0)
    return {
        "success": True,
        "url": url_str,
        "ml_phishing_probability": round(ml_prob * 100.0, 1),
        "shap_explanation": shap_info,
        "domain_info": {
            "scheme": parsed.scheme.lower(),
            "hostname": hostname,
            "registered_domain": registered_domain,
            "subdomain": subdomain or "(none)",
            "tld": suffix or "(none)",
            "resolved_ip": net_info.get("resolved_ip"),
            "tls_valid": net_info.get("tls_valid"),
            "tls_issuer": net_info.get("tls_issuer"),
            "tls_expires": net_info.get("tls_expires"),
            "redirects": net_info.get("redirects", []),
            "network_note": net_info.get("note") or "Passive DNS/TLS metadata inspected safely.",
        },
        "risk_score": round(score, 1),
        "risk_level": risk_level,
        "detection_confidence": round(min(94.0, confidence), 1),
        "threat_category": threat_cat,
        "impersonated_brand": matched_brand,
        "indicators": indicators,
        "recommendations": [
            "Do NOT enter banking credentials, UPI PINs, Aadhaar numbers, or OTPs on this link.",
            "Navigate directly by typing the official bank/service URL or using its verified mobile app.",
            "If you already clicked and entered details, freeze your bank card/UPI immediately and call 1930 (National Cyber Crime Helpline).",
        ] if score >= 25 else [
            "No major structural phishing patterns found, but still verify the sender and TLS padlock before entering sensitive data.",
        ],
        "limitations": [
            "Domain WHOIS registration age requires an external WHOIS/registrar API; structural, brand-similarity, and passive TLS checks were used.",
            "A newly registered clean-looking domain can still host malicious content; never trust links from unsolicited messages blindly.",
        ],
    }
