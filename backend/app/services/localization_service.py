"""
Multilingual AI Output Localization Service for TRUSTGUARD AI.

Strategy:
1. Built-in native dictionary for deterministic, instant, accurate translations of standard
   threat categories, verdicts, recommendations, and core warnings across all 7 languages.
2. Single-batch GoogleTranslator call (joining dynamic texts with a delimiter) to stay well
   within rate limits while translating dynamic evidence details and explanations.
3. Never pretends untranslated English is translated: explicitly sets `translation_status`.
"""

from functools import lru_cache
from typing import Any, Dict, List
import re
from deep_translator import GoogleTranslator


SUPPORTED_LANGS = {"en", "hi", "te", "ta", "kn", "ml", "bn"}

LANG_NAMES = {
    "en": "English",
    "hi": "हिन्दी (Hindi)",
    "te": "తెలుగు (Telugu)",
    "ta": "தமிழ் (Tamil)",
    "kn": "ಕನ್ನಡ (Kannada)",
    "ml": "മലയാളം (Malayalam)",
    "bn": "বাংলা (Bengali)",
}

_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
_SEP = "\n<<<TG_SPLIT>>>\n"

# Built-in verified translations for frequent detector phrases (instant + offline-resilient)
PHRASE_DICT: Dict[str, Dict[str, str]] = {
    "High-Risk Phishing / Brand Impersonation": {
        "hi": "उच्च-जोखिम फ़िशिंग / ब्रांड प्रतिरूपण",
        "te": "అధిక-ప్రమాద ఫిషింగ్ / బ్రాండ్ అనుకరణ",
        "ta": "அதிக ஆபத்து ஃபிஷிங் / பிராண்ட் ஆள்மாறாட்டம்",
        "kn": "ಹೆಚ್ಚು-ಅಪಾಯದ ಫಿಶಿಂಗ್ / ಬ್ರ್ಯಾಂಡ್ ನಕಲು",
        "ml": "ഉയർന്ന അപകട ഫിഷിംഗ് / ബ്രാൻഡ് അനുകരണം",
        "bn": "উচ্চ-ঝুঁকির ফিশিং / ব্র্যান্ড ছদ্মবেশ",
    },
    "Suspicious Phishing / Credential Lure": {
        "hi": "संदिग्ध फ़िशिंग / क्रेडेंशियल जाल",
        "te": "అనుమానాస్పద ఫిషింగ్ / వివరాల దొంగతనం ప్రయత్నం",
        "ta": "சந்தேகமான ஃபிஷிங் / தகவல் திருட்டு முயற்சி",
        "kn": "ಸಂಶಯಾಸ್ಪದ ಫಿಶಿಂಗ್ / ಮಾಹಿತಿ ಕಳ್ಳತನದ ಬಲೆ",
        "ml": "സംശയാസ്പദ ഫിഷിംഗ് / വിവര മോഷണ ശ്രമം",
        "bn": "সন্দেহজনক ফিশিং / তথ্য চুরির ফাঁদ",
    },
    "No Strong Phishing Indicators Detected": {
        "hi": "कोई मजबूत फ़िशिंग संकेत नहीं मिला",
        "te": "బలమైన ఫిషింగ్ సంకేతాలు కనుగొనబడలేదు",
        "ta": "வலுவான ஃபிஷிங் அறிகுறிகள் இல்லை",
        "kn": "ಬಲವಾದ ಫಿಶಿಂಗ್ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿಲ್ಲ",
        "ml": "ശക്തമായ ഫിഷിംഗ് സൂചനകളൊന്നും കണ്ടെത്തിയില്ല",
        "bn": "কোনো জোরালো ফিশিং লক্ষণ পাওয়া যায়নি",
    },
    "Potentially misleading": {
        "hi": "संभावित रूप से भ्रामक",
        "te": "తప్పుదారి పట్టించే అవకాశం ఉంది",
        "ta": "தவறாக வழிநடத்தக்கூடியது",
        "kn": "ದಾರಿತಪ್ಪಿಸುವ ಸಾಧ್ಯತೆ ಇದೆ",
        "ml": "തെറ്റിദ്ധരിപ്പിക്കാൻ സാധ്യതയുണ്ട്",
        "bn": "সম্ভাব্য বিভ্রান্তিকর",
    },
    "Suspicious": {
        "hi": "संदिग्ध",
        "te": "అనుమానాస్పదం",
        "ta": "சந்தேகத்திற்குரியது",
        "kn": "ಸಂಶಯಾಸ್ಪದ",
        "ml": "സംശയാസ്പദം",
        "bn": "সন্দেহজনক",
    },
    "No strong warning signs detected": {
        "hi": "कोई मजबूत चेतावनी संकेत नहीं मिला",
        "te": "బలమైన హెచ్చరిక సంకేతాలు లేవు",
        "ta": "கடுமையான எச்சரிக்கை அறிகுறிகள் இல்லை",
        "kn": "ಬಲವಾದ ಎಚ್ಚರಿಕೆ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿಲ್ಲ",
        "ml": "ശക്തമായ മുന്നറിയിപ്പ് സൂചനകളില്ല",
        "bn": "কোনো জোরালো সতর্কতা সংকেত পাওয়া যায়নি",
    },
    "Unable to verify": {
        "hi": "सत्यापित करने में असमर्थ",
        "te": "ధృవీకరించలేకపోయాము",
        "ta": "சரிபார்க்க முடியவில்லை",
        "kn": "ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ",
        "ml": "സ്ഥിരീകരിക്കാനായില്ല",
        "bn": "যাচাই করা সম্ভব হয়নি",
    },
    "NEEDS MANUAL REVIEW": {
        "hi": "मैनुअल समीक्षा आवश्यक",
        "te": "మాన్యువల్ సమీక్ష అవసరం",
        "ta": "கைமுறை சரிபார்ப்பு தேவை",
        "kn": "ಮ್ಯಾನ್ಯುವಲ್ ಪರಿಶೀಲನೆ ಅಗತ್ಯ",
        "ml": "മാനുവൽ പരിശോധന ആവശ്യമാണ്",
        "bn": "ম্যানুয়াল পর্যালোচনা প্রয়োজন",
    },
    "Possible synthetic audio": {
        "hi": "संभावित सिंथेटिक (AI) ऑडियो",
        "te": "కృత్రిమ (AI) ఆడియో అయ్యే అవకాశం ఉంది",
        "ta": "செயற்கை (AI) ஆடியோவாக இருக்கலாம்",
        "kn": "ಕೃತಕ (AI) ಆಡಿಯೋ ಆಗಿರುವ ಸಾಧ್ಯತೆ",
        "ml": "കൃത്രിമ (AI) ഓഡിയോ ആകാൻ സാധ്യത",
        "bn": "সম্ভাব্য সিন্থেটিক (AI) অডিও",
    },
    "No strong synthetic indicators detected": {
        "hi": "कोई मजबूत सिंथेटिक संकेत नहीं मिला",
        "te": "బలమైన కృత్రిమ ఆడియో సంకేతాలు లేవు",
        "ta": "செயற்கை ஒலி அறிகுறிகள் இல்லை",
        "kn": "ಬಲವಾದ ಕೃತಕ ಧ್ವನಿ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿಲ್ಲ",
        "ml": "കൃത്രിമ ശബ്ദ സൂചനകളൊന്നുമില്ല",
        "bn": "কোনো জোরালো সিন্থেটিক সংকেত পাওয়া যায়নি",
    },
    "Inconclusive": {
        "hi": "अनिर्णायक (पर्याप्त स्पष्टता नहीं)",
        "te": "నిర్ధారించలేనిది",
        "ta": "உறுதிப்படுத்த முடியாதது",
        "kn": "ಅನಿರ್ಣಾಯಕ",
        "ml": "തീർച്ചപ്പെടുത്താനാകാത്തത്",
        "bn": "অমীমাংসিত",
    },
    "Do NOT enter banking credentials, UPI PINs, Aadhaar numbers, or OTPs on this link.": {
        "hi": "इस लिंक पर बैंकिंग पासवर्ड, UPI PIN, आधार नंबर या OTP बिल्कुल दर्ज न करें।",
        "te": "ఈ లింక్‌లో బ్యాంకింగ్ పాస్‌వర్డ్‌లు, UPI PIN, ఆధార్ నంబర్ లేదా OTP లను ఎట్టి పరిస్థితుల్లోనూ నమోదు చేయవద్దు.",
        "ta": "இந்த இணைப்பில் வங்கி கடவுச்சொல், UPI PIN, ஆதார் எண் அல்லது OTP-ஐ உள்ளிட வேண்டாம்.",
        "kn": "ಈ ಲಿಂಕ್‌ನಲ್ಲಿ ಬ್ಯಾಂಕಿಂಗ್ ಪಾಸ್‌ವರ್ಡ್, UPI PIN, ಆಧಾರ್ ಸಂಖ್ಯೆ ಅಥವಾ OTP ನಮೂದಿಸಬೇಡಿ.",
        "ml": "ഈ ലിങ്കിൽ ബാങ്കിംഗ് പാസ്‌വേഡുകൾ, UPI PIN, ആധാർ നമ്പർ, OTP എന്നിവ നൽകരുത്.",
        "bn": "এই লিংকে ব্যাংকিং তথ্য, UPI PIN, আধার নম্বর বা OTP কখনোই দেবেন না।",
    },
    "Navigate directly by typing the official bank/service URL or using its verified mobile app.": {
        "hi": "आधिकारिक बैंक/सेवा का URL स्वयं टाइप करें या सत्यापित मोबाइल ऐप का उपयोग करें।",
        "te": "అధికారిక బ్యాంక్/సేవ వెబ్‌సైట్‌ను నేరుగా టైప్ చేయండి లేదా ధృవీకరించబడిన మొబైల్ యాప్‌ను ఉపయోగించండి.",
        "ta": "அதிகாரப்பூர்வ வங்கி/சேவை இணையதளத்தை நேரடியாகத் தட்டச்சு செய்யவும் அல்லது சரிபார்க்கப்பட்ட செயலியைப் பயன்படுத்தவும்.",
        "kn": "ಅಧಿಕೃತ ಬ್ಯಾಂಕ್ ವೆಬ್‌ಸೈಟ್ ಅನ್ನು ನೇರವಾಗಿ ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಅಧಿಕೃತ ಮೊಬೈಲ್ ಆ್ಯಪ್ ಬಳಸಿ.",
        "ml": "ഔദ്യോഗിക ബാങ്ക് വെബ്സൈറ്റ് നേരിട്ട് ടൈപ്പ് ചെയ്യുകയോ ഔദ്യോഗിക മൊബൈൽ ആപ്പ് ഉപയോഗിക്കുകയോ ചെയ്യുക.",
        "bn": "সরাসরি অফিসিয়াল ব্যাংক/সেবার URL টাইপ করুন অথবা যাচাইকৃত মোবাইল অ্যাপ ব্যবহার করুন।",
    },
    "If you already clicked and entered details, freeze your bank card/UPI immediately and call 1930 (National Cyber Crime Helpline).": {
        "hi": "यदि आपने पहले ही विवरण दर्ज कर दिया है, तो तुरंत बैंक कार्ड/UPI ब्लॉक करें और 1930 (राष्ट्रीय साइबर हेल्पलाइन) पर कॉल करें।",
        "te": "మీరు ఇప్పటికే వివరాలు నమోదు చేసి ఉంటే, వెంటనే మీ బ్యాంక్ కార్డ్/UPI ని బ్లాక్ చేసి 1930 (సైబర్ క్రైమ్ హెల్ప్‌లైన్)కు కాల్ చేయండి.",
        "ta": "நீங்கள் ஏற்கனவே விவரங்களை உள்ளிட்டிருந்தால், உடனே வங்கி அட்டை/UPI-ஐ முடக்கி 1930-க்கு அழைக்கவும்.",
        "kn": "ನೀವು ಈಗಾಗಲೇ ವಿವರಗಳನ್ನು ನಮೂದಿಸಿದ್ದರೆ, ತಕ್ಷಣ ಬ್ಯಾಂಕ್ ಕಾರ್ಡ್/UPI ಬ್ಲಾಕ್ ಮಾಡಿ ಮತ್ತು 1930 ಗೆ ಕರೆ ಮಾಡಿ.",
        "ml": "നിങ്ങൾ ഇതിനകം വിവരങ്ങൾ നൽകിയിട്ടുണ്ടെങ്കിൽ, ഉടൻ ബാങ്ക് കാർഡ്/UPI ബ്ലോക്ക് ചെയ്ത് 1930-ൽ വിളിക്കുക.",
        "bn": "আপনি যদি ইতিমধ্যেই তথ্য দিয়ে থাকেন, অবিলম্বে ব্যাংক কার্ড/UPI বন্ধ করুন এবং 1930 নম্বরে কল করুন।",
    },
    "STOP: Do not transfer funds, scan payment QR codes, or share any OTP/PIN/CVV.": {
        "hi": "रुकें: पैसे ट्रांसफर न करें, QR कोड स्कैन न करें, और कोई भी OTP/PIN/CVV साझा न करें।",
        "te": "ఆగండి: డబ్బు పంపవద్దు, QR కోడ్ స్కాన్ చేయవద్దు, మరియు OTP/PIN/CVV ఎవరికీ చెప్పవద్దు.",
        "ta": "நிறுத்துங்கள்: பணம் அனுப்பாதீர்கள், QR குறியீட்டை ஸ்கேன் செய்யாதீர்கள், OTP/PIN/CVV பகிராதீர்கள்.",
        "kn": "ನಿಲ್ಲಿಸಿ: ಹಣ ವರ್ಗಾಯಿಸಬೇಡಿ, QR ಕೋಡ್ ಸ್ಕ್ಯಾನ್ ಮಾಡಬೇಡಿ, OTP/PIN/CVV ಹಂಚಿಕೊಳ್ಳಬೇಡಿ.",
        "ml": "നിർത്തുക: പണം അയക്കരുത്, QR കോഡ് സ്കാൻ ചെയ്യരുത്, OTP/PIN/CVV പങ്കിടരുത്.",
        "bn": "থামুন: টাকা পাঠাবেন না, QR কোড স্ক্যান করবেন না এবং OTP/PIN/CVV শেয়ার করবেন না।",
    },
}


@lru_cache(maxsize=512)
def _batch_google_translate(joined_text: str, target_lang: str) -> tuple[str, bool]:
    """Single batched GoogleTranslator request with URL preservation."""
    try:
        urls = _URL_RE.findall(joined_text)
        masked = joined_text
        for idx, u in enumerate(urls):
            masked = masked.replace(u, f"__URL{idx}__", 1)
        translated = GoogleTranslator(source="auto", target=target_lang).translate(masked[:4500])
        if not translated:
            return joined_text, False
        for idx, u in enumerate(urls):
            translated = translated.replace(f"__URL{idx}__", u)
        return translated, True
    except Exception:
        return joined_text, False


def _translate_strings_batch(texts: List[str], target_lang: str) -> tuple[List[str], int, int]:
    """
    Translate a list of strings using PHRASE_DICT first, then 1 batched GoogleTranslator
    request for remaining strings. Returns (translated_list, translated_count, total_count).
    """
    if not texts:
        return [], 0, 0

    results = list(texts)
    missing_indices: List[int] = []
    translated_count = 0

    for idx, txt in enumerate(texts):
        s = (txt or "").strip()
        if not s:
            translated_count += 1
            continue
        if s in PHRASE_DICT and target_lang in PHRASE_DICT[s]:
            results[idx] = PHRASE_DICT[s][target_lang]
            translated_count += 1
        else:
            missing_indices.append(idx)

    if missing_indices:
        # Chunk up to 3800 chars per single batch request
        chunk_indices: List[int] = []
        chunk_len = 0
        batches: List[List[int]] = []
        for idx in missing_indices:
            t_len = len(texts[idx]) + len(_SEP)
            if chunk_indices and chunk_len + t_len > 3600:
                batches.append(chunk_indices)
                chunk_indices = [idx]
                chunk_len = t_len
            else:
                chunk_indices.append(idx)
                chunk_len += t_len
        if chunk_indices:
            batches.append(chunk_indices)

        for batch in batches[:2]:  # cap at 2 requests to respect Google Translate rate limit
            joined = _SEP.join(texts[i] for i in batch)
            tr_joined, ok = _batch_google_translate(joined, target_lang)
            if ok:
                parts = re.split(r"\s*<<<\s*TG_SPLIT\s*>>>\s*", tr_joined)
                if len(parts) == len(batch):
                    for pos, orig_idx in enumerate(batch):
                        results[orig_idx] = parts[pos].strip()
                        translated_count += 1
                else:
                    # Even if delimiter drifted slightly, assign full translated block only if single item
                    if len(batch) == 1:
                        results[batch[0]] = tr_joined.strip()
                        translated_count += 1

    return results, translated_count, len(texts)


def localize_scan_result(
    summary: str,
    threat_category: str,
    result: Dict[str, Any],
    target_lang: str,
) -> tuple[str, str, Dict[str, Any]]:
    lang = target_lang if target_lang in SUPPORTED_LANGS else "en"
    if lang == "en":
        result["localization"] = {
            "language": "en",
            "language_name": LANG_NAMES["en"],
            "status": "native_english",
            "note": "",
        }
        return summary, threat_category, result

    # Collect all strings to translate in a single pass
    slots: List[tuple[str, Any]] = []
    strings: List[str] = []

    def add_slot(kind: str, ref: Any, val: str):
        if val and str(val).strip():
            slots.append((kind, ref))
            strings.append(str(val))

    add_slot("summary", None, summary)
    add_slot("category", None, threat_category)
    if result.get("explanation"):
        add_slot("field", (result, "explanation"), result["explanation"])
    if result.get("risk_reasoning") and result.get("risk_reasoning") != result.get("explanation"):
        add_slot("field", (result, "risk_reasoning"), result["risk_reasoning"])
    if result.get("verdict"):
        add_slot("field", (result, "verdict"), result["verdict"])

    for idx, rec in enumerate(result.get("recommendations") or []):
        add_slot("list_item", (result["recommendations"], idx), rec)
    for idx, lim in enumerate(result.get("limitations") or []):
        add_slot("list_item", (result["limitations"], idx), lim)
    for ind in (result.get("indicators") or [])[:8]:
        add_slot("field", (ind, "indicator"), ind.get("indicator", ""))
        add_slot("field", (ind, "detail"), ind.get("detail", ""))

    imp = result.get("voice_impersonation")
    if isinstance(imp, dict):
        for k in ("warning_type", "identity_warning", "recommended_action"):
            if imp.get(k):
                add_slot("field", (imp, k), imp[k])

    xai = result.get("explainable_ai")
    if isinstance(xai, dict):
        for k in ("what_was_detected", "confidence_vs_probability_note"):
            if xai.get(k):
                add_slot("field", (xai, k), xai[k])
        for lk in ("could_not_be_verified", "model_limitations", "recommended_actions"):
            for idx, item in enumerate(xai.get(lk) or []):
                add_slot("list_item", (xai[lk], idx), item)
        for ev in (xai.get("evidence_items") or [])[:8]:
            add_slot("field", (ev, "indicator"), ev.get("indicator", ""))
            add_slot("field", (ev, "detail"), ev.get("detail", ""))

    translated_list, tr_count, total_count = _translate_strings_batch(strings, lang)

    loc_summary = summary
    loc_cat = threat_category
    for (kind, ref), tr_val in zip(slots, translated_list):
        if kind == "summary":
            loc_summary = tr_val
        elif kind == "category":
            loc_cat = tr_val
        elif kind == "field":
            obj, key = ref
            obj[key] = tr_val
        elif kind == "list_item":
            lst, idx = ref
            lst[idx] = tr_val

    if total_count == 0 or tr_count == total_count:
        status = "translated"
        note = ""
    elif tr_count > 0:
        status = "partial_fallback"
        note = (
            f"Translated {tr_count}/{total_count} AI fields into {LANG_NAMES[lang]}; "
            "remaining dynamic technical notes remain in English."
        )
    else:
        status = "offline_fallback"
        note = f"Translation service unavailable right now; displaying original English AI output instead of {LANG_NAMES[lang]}."

    result["localization"] = {
        "language": lang,
        "language_name": LANG_NAMES[lang],
        "status": status,
        "note": note,
    }
    return loc_summary, loc_cat, result
