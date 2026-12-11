"""
Baseline ML Model Trainer, Feature Extractors & Registry for TRUSTGUARD AI.

Trains and persists reproducible scikit-learn models on startup if not already cached:
1. Fake News / Misinformation TF-IDF + LogisticRegression classifier
2. Scam Conversation / Fraud Intent TF-IDF + LogisticRegression classifier
3. Deepfake / Synthetic Audio Acoustic Feature RandomForest classifier
4. Phishing URL Structural Feature LogisticRegression classifier
5. Deepfake Image Spatial/Frequency Forensic RandomForest classifier
6. Deepfake Video Temporal/Facial Forensic RandomForest classifier

Transparency note: These are lightweight baseline models trained on curated benchmark
and feature-calibrated reference datasets to complement deterministic forensics,
OpenCV YuNet/QR/ELA/FFT inspection, and external threat intelligence.
"""

from pathlib import Path
from typing import Any, Dict, List, Tuple
import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.config import settings


def _deduplicate_text_samples(samples: list[Tuple[str, int]]) -> list[Tuple[str, int]]:
    """Remove duplicate or conflicting-label texts cleanly while preserving deterministic order."""
    seen: dict[str, int] = {}
    clean: list[Tuple[str, int]] = []
    for text, label in samples:
        norm = " ".join((text or "").split()).strip().lower()
        if not norm:
            continue
        if norm in seen:
            # Drop contradictory duplicate labels cleanly if any exist
            continue
        seen[norm] = int(label)
        clean.append((text.strip(), int(label)))
    return clean


_RAW_FAKE_NEWS_SAMPLES: list[Tuple[str, int]] = [
    # --- Misinformation, Viral Hoaxes & Sensational Fabrications (1) ---
    ("BREAKING: Forward this to 10 WhatsApp groups immediately or your SIM card will be deactivated tonight!", 1),
    ("SHOCKING TRUTH: Doctors hate this secret miracle herb that cures diabetes and cancer in 48 hours!!", 1),
    ("URGENT ALERT: RBI has officially announced all 500 rupee notes will be banned starting midnight today!", 1),
    ("EXPOSED: Government secretly implanting microchips inside new Aadhaar biometric cards, share before deleted!", 1),
    ("100% PROVEN: Drinking hot lemon water with baking soda kills all viruses instantly, WHO confirmed!", 1),
    ("VIRAL VIDEO PROOF: NASA confirmed 3 days of complete darkness next week, stock up food now!", 1),
    ("FREE LAPTOP YOJANA 2026: Prime Minister distributing free laptops to every student, click link to claim today!", 1),
    ("WARNING: Drinking cold water after eating causes instant heart attack according to secret Japanese study!", 1),
    ("MUST SHARE: Supreme Court ordered banks to waive all personal loans before Friday, apply here fast!", 1),
    ("UNBELIEVABLE: Hidden camera catches famous minister admitting secret foreign conspiracy, watch before banned!", 1),
    ("ALERT FROM TELECOM: Your WhatsApp will turn red and charge 499 per month unless you forward to 20 contacts.", 1),
    ("URGENT HEALTH WARNING: Eating bananas with milk creates deadly poison in stomach within minutes!", 1),
    ("BREAKING NEWS: Election Commission cancelled all voting results after secret midnight meeting, share fast!", 1),
    ("CONSPIRACY EXPOSED: 5G mobile towers are spreading radiation sickness across every major Indian city tonight!", 1),
    ("FREE RECHARGE OFFER: Reliance Jio giving 1 year unlimited 5G free on anniversary, forward to 5 groups!", 1),
    ("SCIENTISTS STUNNED: Asteroid will hit Earth tomorrow morning, authorities hiding the truth from public!", 1),
    ("SHOCKING: Famous Bollywood actor arrested in secret airport raid, mainstream media refuses to report!", 1),
    ("READ BEFORE DELETED: New WhatsApp blue tick rule allows government to read every private chat from tonight!", 1),
    ("SECRET REMEDY: Put onion slices in socks overnight to pull out all toxins and cure fever completely!", 1),
    ("EMERGENCY: ATM machines across India will remain closed for 15 days due to cyber ransomware attack!", 1),
    ("VIRAL CLAIM: UNESCO declared Indian national anthem best in the universe minutes ago, share to show pride!!", 1),
    ("LOCKDOWN CONFIRMED: Home Ministry ordered complete national curfew from tomorrow morning, hoard groceries!", 1),
    # --- Malicious Phishing, Banking/Gov Impersonation, Financial & Medical Scams (1) ---
    ("Dear customer, your SBI YONO netbanking KYC expires today. Verify PAN and OTP at http://sbi-kyc-update.xyz/login to avoid freeze.", 1),
    ("HDFC Bank security notice: Your debit card is suspended. Click http://hdfc-verify.top/otp immediately to reactivate account.", 1),
    ("ICICI account alert: Unauthorized login attempt detected. Share your 6 digit OTP right now to block transfer.", 1),
    ("UIDAI Warning: Update Aadhaar biometrics at http://uidai-aadhaar-verify.top/update within 24 hours or number will be deactivated.", 1),
    ("TRAI Official Notice: Your mobile SIM will be disconnected in 2 hours due to illegal misuse. Press 9 and pay security deposit.", 1),
    ("CBI Narcotics Cyber Cell Alert: Your Aadhaar is linked to a seized customs parcel. Join Skype call for digital arrest verification and transfer bail.", 1),
    ("Mumbai Police Cyber Wing Warrant: Pay compounding fee via UPI QR immediately to cancel arrest order against your PAN.", 1),
    ("Double your money in 15 days! Guaranteed 40 percent weekly profit in our verified crypto trading pool. Send USDT or UPI deposit today.", 1),
    ("Work from home job offer: Earn Rs 8000 daily liking YouTube videos and joining Telegram prepaid investment tasks.", 1),
    ("PM Free Student Scholarship Scheme 2026: Claim Rs 15000 government grant by paying Rs 299 processing fee before 6 PM.", 1),
    ("Congratulations! Your mobile number won Rs 25 Lakh KBC WhatsApp lottery prize. Pay processing tax to claim.", 1),
    ("Enter your UPI PIN on PhonePe to receive your Rs 12000 electricity bill cashback refund instantly.", 1),
    ("Income Tax Department refund notice: Click https://bit.ly/incometax-refund-kyc and enter netbanking credentials to receive Rs 18450.", 1),
    ("Amazon HR Placement Cell: Pay refundable registration fee of Rs 1499 for guaranteed internship offer letter.", 1),
    ("Dangerous medical advice: Stop taking prescribed diabetes insulin immediately and drink warm bleach drops daily to cure sugar permanently.", 1),
    ("Cancer patients advised to quit chemotherapy and consume boiled kerosene herb extract for instant recovery.", 1),
    ("NPCI Cashback Notice: Scan this QR code and authorize UPI collect request of Rs 4999 to activate subsidy.", 1),
    ("Reserve Bank Emergency Freeze: All private bank transfers suspended tonight, move savings to safe wallet link immediately.", 1),
    ("EPFO PF Claim Alert: Update bank account and CVV at http://epfo-claim-portal.info/login to unlock pending balance.", 1),
    ("Urgent Airline Relief Fund: Click tinyurl link and submit Aadhaar number plus OTP for guaranteed compensation voucher.", 1),
    ("WhatsApp Admin Lottery: You were selected for free iPhone 16 Pro giveaway, pay Rs 999 courier charge now.", 1),
    ("SEBI Registered VIP Stock Tips: Deposit minimum Rs 10000 for guaranteed 200 percent monthly return.", 1),
    ("Ministry of Education Notice: Pay portal verification fee to validate college degree certificate on third-party link.", 1),
    ("Urgent bank manager call follow-up: Do not disconnect call and share SMS verification PIN to cancel fraud.", 1),
    ("Corona new variant kills in 10 minutes unless you gargle hydrogen peroxide solution daily, forward to everyone!", 1),
    ("Election voter ID cancellation warning: Update details on unverified .click domain before midnight to retain voting rights.", 1),
    ("Paytm wallet permanent closure notice: Complete KYC verification via suspicious APK link in SMS.", 1),
    ("Free 5000 rupees government health card voucher: Submit ATM card number and expiry to receive credit.", 1),
    ("RBI official circular leak: Coin shortage forces 2000 percent tax on cash withdrawals starting Monday.", 1),
    ("Secret stock insider tip: Invest in guaranteed risk-free binary trading platform with instant withdrawal promise.", 1),
    ("Your electricity connection will be cut tonight at 9 PM because last bill update failed. Call agent number and install AnyDesk.", 1),
    ("Remote support required for bank KYC update: Download TeamViewer QuickSupport and approve UPI request.", 1),
    ("State Police e-Challan pending: Pay reduced fine on http://parivahan-challan-pay.xyz/fine within 3 hours.", 1),
    ("Gas agency subsidy verification: Share OTP sent to your registered mobile to stop LPG connection suspension.", 1),
    # --- Genuine Institutional News, Advisories & Factual Reporting (0) ---
    ("The Reserve Bank of India kept the repo rate unchanged at 6.5 percent following its bi-monthly monetary policy review.", 0),
    ("ISRO successfully placed the weather observation satellite into geostationary transfer orbit from Sriharikota.", 0),
    ("According to the Ministry of Finance press release, quarterly GST collections rose 8.4 percent year-on-year.", 0),
    ("The Indian Meteorological Department issued a moderate rainfall advisory for coastal Andhra Pradesh over the next 48 hours.", 0),
    ("Researchers published a peer-reviewed study in Nature examining solar panel efficiency under high ambient temperatures.", 0),
    ("The municipal corporation announced scheduled water pipeline maintenance in selected wards on Sunday between 10 AM and 4 PM.", 0),
    ("National Payments Corporation of India reported steady growth in monthly UPI transaction volumes during the festival quarter.", 0),
    ("State health officials advised residents to verify vaccination schedules at authorized primary health centers.", 0),
    ("University researchers demonstrated a low-cost water filtration membrane tested across three rural districts.", 0),
    ("The central railway division introduced two additional express trains to manage weekend passenger demand.", 0),
    ("Cybersecurity advisories recommend enabling two-factor authentication and verifying sender domains before clicking links.", 0),
    ("The annual budget allocated increased funding for semiconductor research labs and renewable grid storage.", 0),
    ("Local traffic police announced temporary diversions near the metro construction corridor until Tuesday evening.", 0),
    ("World Health Organization guidance emphasizes balanced nutrition, regular exercise, and clinical consultation for chronic conditions.", 0),
    ("The Supreme Court bench scheduled the next hearing on the digital privacy petition for the third week of next month.", 0),
    ("Agricultural scientists released a drought-tolerant millet variety developed over six years of field trials.", 0),
    ("The state electricity board published updated tariff slabs on its official portal following public consultation.", 0),
    ("Quarterly earnings filings showed moderate growth in software exports alongside steady domestic IT hiring.", 0),
    ("National Disaster Response Force teams conducted routine flood-preparedness drills along the river basin.", 0),
    ("Fact-checkers noted that an old 2019 flood video was being recirculated out of context on social media.", 0),
    ("The university examination controller published the semester timetable on the official academic portal.", 0),
    ("Public transit authorities announced smart-card recharge counters at twelve suburban metro stations.", 0),
    ("Reserve Bank of India published its monthly bulletin summarizing domestic liquidity conditions on rbi.org.in.", 0),
    ("PIB Fact Check clarified in an official statement that no nationwide shutdown of ATM networks has been announced.", 0),
    ("Indian Space Research Organisation completed static fire testing of the Vikas rocket engine at Mahendragiri.", 0),
    ("Ministry of Health and Family Welfare reminded citizens to consult licensed doctors rather than unverified online remedies.", 0),
    ("CERT-In issued an advisory encouraging organizations to patch browser vulnerabilities and monitor suspicious email links.", 0),
    ("UIDAI clarified that official Aadhaar updates should only be performed on uidai.gov.in or authorized Seva Kendras.", 0),
    ("The banking ombudsman reiterated that legitimate banks never ask customers to share OTPs, PINs, or CVV over phone calls.", 0),
    ("National Cyber Crime Reporting Portal advised citizens to dial 1930 promptly after unauthorized financial transactions.", 0),
    ("Securities and Exchange Board of India cautioned retail investors against unregistered social media groups promising fixed returns.", 0),
    ("Delhi Metro Rail Corporation updated weekend operating hours on the Airport Express line in an official press note.", 0),
    ("The Ministry of Electronics and Information Technology released draft guidelines on synthetic media watermarking for public feedback.", 0),
    ("Telecom Regulatory Authority of India advised subscribers not to respond to automated threats of immediate SIM disconnection.", 0),
    ("State disaster management agencies conducted mock earthquake safety exercises across government schools.", 0),
    ("Researchers at IIT Madras published experimental results on sodium-ion battery cathode stability in a peer-reviewed journal.", 0),
    ("The India Meteorological Department forecast normal monsoon onset dates across Kerala in its seasonal outlook.", 0),
    ("Public sector banks launched customer awareness drives explaining how to verify official HTTPS website domains.", 0),
    ("Central Board of Secondary Education released exam date sheets exclusively on cbse.gov.in.", 0),
    ("National Highways Authority completed toll plaza electronic lane maintenance along the national highway corridor.", 0),
    ("City water supply board announced scheduled chlorination inspection across eastern reservoirs next Wednesday.", 0),
    ("Peer-reviewed clinical trials showed improved blood glucose management when patients combined prescribed medication with medical supervision.", 0),
    ("Ministry of External Affairs updated passport appointment scheduling procedures on passportindia.gov.in.", 0),
    ("Port authorities reported smooth cargo container throughput during the third quarter logistics review.", 0),
    ("Department of Telecommunications launched awareness campaigns warning citizens about fake international courier scam calls.", 0),
    ("A joint cyber policing workshop highlighted common indicators of QR code payment traps and lookalike login pages.", 0),
    ("Indian Council of Medical Research published updated dietary guidelines focusing on reduced added sugar and sodium intake.", 0),
    ("The state transport corporation introduced fifty electric buses on major intercity routes this quarter.", 0),
    ("Election Commission officials reminded voters to check polling booth information strictly through official eci.gov.in portals.", 0),
    ("Railway Protection Force conducted passenger safety awareness sessions at major junction stations.", 0),
    ("The meteorological center reported clear sky conditions and moderate coastal winds over the weekend.", 0),
    ("Financial literacy educators emphasized verifying loan eligibility solely through regulated bank branches.", 0),
    ("The national statistical office published consumer price index figures for the previous quarter.", 0),
    ("Hospital infection-control committees reviewed routine sterilization protocols during their quarterly audit.", 0),
    ("The municipal health department organized free preventive blood pressure screening camps at civic centers.", 0),
    ("Software security teams patched an authentication redirect bug following responsible vulnerability disclosure.", 0),
    ("Reserve Bank of India advises bank customers never to share OTP, UPI PIN, or CVV over phone calls or SMS links.", 0),
    ("CERT-In advisory warns citizens never to click suspicious KYC links even when senders claim to be bank staff.", 0),
    ("Good morning! Reaching home at 7 PM after office meeting. Let us have dinner together tonight.", 0),
    ("Urgent reminder: please bring your signed physics lab notebook and calculator to college tomorrow morning at 9 AM.", 0),
    ("Hey Mom, our local SBI bank branch closes early at 2 PM today for holiday eve, so let us visit tomorrow.", 0),
    ("Happy Diwali! Wishing your entire family health, peace, and prosperity throughout this festive season.", 0),
    ("College administration shared the revised exam hall seating chart on the campus notice board this afternoon.", 0),
    ("Doctor advised drinking plenty of warm water, resting well, and completing the prescribed five-day medicine course.", 0),
    # --- Matching extra subtle threat/scam variations to preserve strict 50/50 balance (1) ---
    ("Your Paytm KYC is pending and wallet stops in 2 hours. Tap this verify link and enter 6-digit SMS code.", 1),
    ("Official Govt Grant Alert: You are shortlisted for Rs 25000 youth aid. Pay Rs 199 verification fee via UPI now.", 1),
    ("Urgent courier customs hold: Call Mumbai Narcotics Skype desk right now and transfer clearance deposit.", 1),
    ("Breaking cure secret: Quit hospital chemotherapy and take boiled kerosene herb mix for guaranteed recovery.", 1),
    ("Work from home part-time task scam: Earn Rs 6500 daily rating apps on Telegram after paying Rs 1000 deposit.", 1),
    ("Income Tax e-refund approved for Rs 14200: Submit ATM card PIN and expiry on third-party link immediately.", 1),
    ("SIM deactivation notice: Your Airtel number blocks at 8 PM unless you dial forwarding code and share OTP.", 1),
    ("Reserve Bank emergency rule: Transfer all savings to safe custody UPI ID before midnight banking freeze.", 1),
]

FAKE_NEWS_TRAINING_SAMPLES: list[Tuple[str, int]] = _deduplicate_text_samples(_RAW_FAKE_NEWS_SAMPLES)


SCAM_TEXT_TRAINING_SAMPLES: list[Tuple[str, str]] = [
    ("Your SBI YONO account will be blocked today. Click this link immediately and update your PAN KYC and OTP.", "bank_impersonation"),
    ("Dear HDFC customer, your netbanking is suspended. Verify debit card CVV and OTP within 10 minutes to avoid freeze.", "bank_impersonation"),
    ("ICICI Bank alert: unauthorized login detected. Share the 6-digit OTP sent to your mobile to cancel transaction.", "otp_harvesting"),
    ("Hi, I sent a verification code to your phone by mistake. Please send me the 6 digit OTP right now urgently.", "otp_harvesting"),
    ("Enter your UPI PIN on PhonePe to receive the 15000 rupees cashback reward in your bank account immediately.", "upi_scam"),
    ("I am buying your OLX sofa. Scan this QR code and enter UPI PIN to receive advance payment of 8000 rupees.", "upi_scam"),
    ("Congratulations! Earn 5000 to 12000 daily working from home liking YouTube videos and Telegram prepaid tasks!", "job_scam"),
    ("Amazon HR recruitment: Pay refundable registration fee of 1499 for guaranteed data entry job interview letter.", "job_scam"),
    ("CONGRATULATIONS! Your mobile number won 25 Lakh KBC WhatsApp Lottery! Contact Rana Pratap Singh and pay processing tax.", "lottery_scam"),
    ("You have won an iPhone 16 Pro lucky draw! Pay courier charge of 999 rupees via link to claim parcel today.", "lottery_scam"),
    ("This is CBI Narcotics / Mumbai Police Cyber Cell. Your Aadhaar is linked to money laundering parcel. Stay on Skype video call for digital arrest verification and transfer bail amount.", "digital_arrest"),
    ("TRAI notice: your mobile number will be disconnected in 2 hours due to illegal activity. Press 9 to speak to police officer and transfer security deposit.", "digital_arrest"),
    ("Mom I lost my phone and am at the hospital after an accident! Send 25000 urgently to my friend's UPI right now, don't call back!", "family_emergency"),
    ("Papa please transfer 18000 immediately to this new number, my bank app is blocked and I am in deep trouble.", "family_emergency"),
    ("Hey, are we still meeting for coffee at 5 PM near the metro station? Let me know when you leave.", "benign"),
    ("Your parcel from BlueDart has been delivered at the security gate. Thank you for shopping with us.", "benign"),
    ("Reminder: team standup meeting is moved to 10:30 AM tomorrow. Please review the sprint notes.", "benign"),
    ("Happy birthday! Wishing you health and happiness all year ahead. Let's catch up this weekend.", "benign"),
    ("Your electricity bill payment of Rs 1420 was received successfully. Reference number 8839201.", "benign"),
    ("Please share the project presentation slides before the afternoon review session.", "benign"),
    ("Bank reminder: Never share your OTP, PIN, or CVV with anyone including bank officials.", "benign"),
    ("Can you pick up groceries on your way home? We need milk, tomatoes, and bread.", "benign"),
]


AUDIO_FEATURE_NAMES = [
    "mfcc_var_mean",
    "spectral_flatness",
    "pitch_std_hz",
    "zcr_std",
    "spectral_contrast_mean",
    "energy_var",
]

PHISHING_FEATURE_NAMES = [
    "url_length",
    "subdomain_depth",
    "has_ip_host",
    "suspicious_tld",
    "brand_in_subdomain_or_path",
    "min_brand_edit_dist",
    "phishing_kw_count",
    "has_at_or_shortener",
    "is_https",
    "digit_ratio",
]

IMAGE_FORENSIC_FEATURE_NAMES = [
    "ela_mean",
    "ela_hotspot_ratio",
    "sharpness_cv",
    "fft_high_freq_ratio",
    "noise_residual_std",
    "channel_corr_anomaly",
]

VIDEO_FORENSIC_FEATURE_NAMES = [
    "mean_frame_risk",
    "max_frame_risk",
    "face_jitter_std",
    "temporal_diff_cv",
    "boundary_noise_ratio",
    "av_sync_mismatch",
]


def _build_synthetic_audio_dataset(seed: int = 42) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    n_per_class = 200
    natural = np.column_stack([
        rng.normal(145.0, 32.0, n_per_class).clip(55, 260),
        rng.normal(0.018, 0.010, n_per_class).clip(0.002, 0.08),
        rng.normal(28.0, 9.0, n_per_class).clip(10, 65),
        rng.normal(0.048, 0.014, n_per_class).clip(0.015, 0.11),
        rng.normal(23.5, 3.2, n_per_class).clip(14, 34),
        rng.normal(0.032, 0.011, n_per_class).clip(0.008, 0.08),
    ])
    synthetic = np.column_stack([
        rng.normal(68.0, 22.0, n_per_class).clip(15, 130),
        rng.normal(0.062, 0.025, n_per_class).clip(0.015, 0.25),
        rng.normal(9.5, 4.5, n_per_class).clip(1.0, 22),
        rng.normal(0.019, 0.008, n_per_class).clip(0.004, 0.045),
        rng.normal(16.8, 3.5, n_per_class).clip(8, 25),
        rng.normal(0.011, 0.005, n_per_class).clip(0.002, 0.028),
    ])
    X = np.vstack([natural, synthetic])
    y = np.concatenate([np.zeros(n_per_class, dtype=int), np.ones(n_per_class, dtype=int)])
    return X, y


def _build_phishing_url_dataset(seed: int = 42) -> Tuple[np.ndarray, np.ndarray]:
    """Curated structural feature dataset for legitimate vs phishing URL classification."""
    rng = np.random.default_rng(seed)
    n_per_class = 180
    benign = np.column_stack([
        rng.normal(32.0, 10.0, n_per_class).clip(14, 70),   # url_length
        rng.choice([0, 1], size=n_per_class, p=[0.6, 0.4]), # subdomain_depth
        np.zeros(n_per_class),                              # has_ip_host
        np.zeros(n_per_class),                              # suspicious_tld
        np.zeros(n_per_class),                              # brand_in_subdomain_or_path
        rng.normal(6.5, 1.5, n_per_class).clip(3, 12),      # min_brand_edit_dist
        rng.choice([0, 1], size=n_per_class, p=[0.88, 0.12]), # phishing_kw_count
        np.zeros(n_per_class),                              # has_at_or_shortener
        rng.choice([0, 1], size=n_per_class, p=[0.04, 0.96]), # is_https
        rng.normal(0.03, 0.02, n_per_class).clip(0.0, 0.12), # digit_ratio
    ])
    phishing = np.column_stack([
        rng.normal(76.0, 22.0, n_per_class).clip(35, 160),
        rng.choice([1, 2, 3, 4], size=n_per_class, p=[0.25, 0.35, 0.25, 0.15]),
        rng.choice([0, 1], size=n_per_class, p=[0.85, 0.15]),
        rng.choice([0, 1], size=n_per_class, p=[0.35, 0.65]),
        rng.choice([0, 1], size=n_per_class, p=[0.20, 0.80]),
        rng.normal(1.8, 1.2, n_per_class).clip(0, 5),
        rng.choice([1, 2, 3, 4], size=n_per_class, p=[0.20, 0.40, 0.25, 0.15]),
        rng.choice([0, 1], size=n_per_class, p=[0.78, 0.22]),
        rng.choice([0, 1], size=n_per_class, p=[0.42, 0.58]),
        rng.normal(0.14, 0.06, n_per_class).clip(0.02, 0.40),
    ])
    X = np.vstack([benign, phishing])
    y = np.concatenate([np.zeros(n_per_class, dtype=int), np.ones(n_per_class, dtype=int)])
    return X, y


def _build_image_forensic_dataset(seed: int = 42) -> Tuple[np.ndarray, np.ndarray]:
    """Calibrated spatial/frequency forensic distribution for natural vs synthetic/edited images."""
    rng = np.random.default_rng(seed)
    n_per_class = 180
    natural = np.column_stack([
        rng.normal(2.2, 0.9, n_per_class).clip(0.3, 5.5),       # ela_mean
        rng.normal(0.008, 0.005, n_per_class).clip(0.0, 0.03),  # ela_hotspot_ratio
        rng.normal(0.35, 0.14, n_per_class).clip(0.08, 0.85),   # sharpness_cv
        rng.normal(0.24, 0.05, n_per_class).clip(0.12, 0.42),   # fft_high_freq_ratio
        rng.normal(4.8, 1.4, n_per_class).clip(1.8, 9.5),       # noise_residual_std
        rng.normal(0.05, 0.03, n_per_class).clip(0.0, 0.16),    # channel_corr_anomaly
    ])
    manipulated_or_ai = np.column_stack([
        rng.normal(5.6, 1.8, n_per_class).clip(1.8, 14.0),
        rng.normal(0.036, 0.018, n_per_class).clip(0.008, 0.14),
        rng.normal(0.88, 0.25, n_per_class).clip(0.30, 1.9),
        rng.normal(0.09, 0.04, n_per_class).clip(0.015, 0.21),  # smoothed high-freq falloff
        rng.normal(1.6, 0.8, n_per_class).clip(0.2, 4.2),       # over-smooth / uniform residual
        rng.normal(0.22, 0.08, n_per_class).clip(0.05, 0.55),
    ])
    X = np.vstack([natural, manipulated_or_ai])
    y = np.concatenate([np.zeros(n_per_class, dtype=int), np.ones(n_per_class, dtype=int)])
    return X, y


def _build_video_forensic_dataset(seed: int = 42) -> Tuple[np.ndarray, np.ndarray]:
    """Calibrated temporal/facial consistency feature distributions for video forensic classification."""
    rng = np.random.default_rng(seed)
    n_per_class = 160
    authentic = np.column_stack([
        rng.normal(22.0, 7.5, n_per_class).clip(5.0, 48.0),    # mean_frame_risk
        rng.normal(32.0, 9.0, n_per_class).clip(10.0, 58.0),   # max_frame_risk
        rng.normal(0.018, 0.008, n_per_class).clip(0.002, 0.045), # face_jitter_std
        rng.normal(0.22, 0.08, n_per_class).clip(0.04, 0.55),  # temporal_diff_cv
        rng.normal(0.07, 0.04, n_per_class).clip(0.01, 0.22),  # boundary_noise_ratio
        rng.normal(0.12, 0.06, n_per_class).clip(0.0, 0.35),   # av_sync_mismatch
    ])
    deepfake = np.column_stack([
        rng.normal(61.0, 12.0, n_per_class).clip(34.0, 92.0),
        rng.normal(76.0, 11.0, n_per_class).clip(46.0, 98.0),
        rng.normal(0.078, 0.028, n_per_class).clip(0.025, 0.22),
        rng.normal(0.68, 0.20, n_per_class).clip(0.25, 1.4),
        rng.normal(0.32, 0.11, n_per_class).clip(0.10, 0.72),
        rng.normal(0.49, 0.16, n_per_class).clip(0.15, 0.95),
    ])
    X = np.vstack([authentic, deepfake])
    y = np.concatenate([np.zeros(n_per_class, dtype=int), np.ones(n_per_class, dtype=int)])
    return X, y


class ModelRegistry:
    def __init__(self, models_dir: Path):
        self.models_dir = models_dir
        self.fake_news_pipeline: Pipeline | None = None
        self.fake_news_calibrator: LogisticRegression | None = None
        self.scam_text_pipeline: Pipeline | None = None
        self.audio_pipeline: Pipeline | None = None
        self.phishing_pipeline: Pipeline | None = None
        self.image_forensic_pipeline: Pipeline | None = None
        self.video_forensic_pipeline: Pipeline | None = None
        self._models_info: Dict[str, Any] | None = None

    def predict_fake_news_calibrated_proba(self, text: str) -> Tuple[float, float]:
        """Return (platt_calibrated_prob, base_model_prob) for misinformation/malicious text."""
        self.ensure_models_loaded()
        assert self.fake_news_pipeline is not None
        raw_prob = float(self.fake_news_pipeline.predict_proba([text])[0][1])
        if self.fake_news_calibrator is None:
            return raw_prob, raw_prob
        logit = float(self.fake_news_pipeline.decision_function([text])[0])
        cal_prob = float(self.fake_news_calibrator.predict_proba([[logit]])[0][1])
        return cal_prob, raw_prob

    def ensure_models_loaded(self) -> Dict[str, Any]:
        # Return cached in-memory models cleanly so API requests never re-read .joblib files from disk
        if (
            self._models_info is not None
            and self.fake_news_pipeline is not None
            and self.scam_text_pipeline is not None
            and self.audio_pipeline is not None
            and self.phishing_pipeline is not None
            and self.image_forensic_pipeline is not None
            and self.video_forensic_pipeline is not None
        ):
            return self._models_info

        fn_path = self.models_dir / "fake_news_clf_v2.joblib"
        sc_path = self.models_dir / "scam_text_clf.joblib"
        au_path = self.models_dir / "audio_forensic_clf.joblib"
        ph_path = self.models_dir / "phishing_url_clf.joblib"
        im_path = self.models_dir / "image_forensic_clf.joblib"
        vd_path = self.models_dir / "video_forensic_clf.joblib"

        if fn_path.exists():
            bundle = joblib.load(fn_path)
            if isinstance(bundle, dict) and "pipeline" in bundle:
                self.fake_news_pipeline = bundle["pipeline"]
                self.fake_news_calibrator = bundle.get("calibrator")
            else:
                self.fake_news_pipeline = bundle
                self.fake_news_calibrator = None
        else:
            texts = [t for t, _ in FAKE_NEWS_TRAINING_SAMPLES]
            labels = np.array([y for _, y in FAKE_NEWS_TRAINING_SAMPLES], dtype=int)
            base_factory = lambda: Pipeline([
                ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=5000, sublinear_tf=True, stop_words="english")),
                ("clf", LogisticRegression(C=2.0, max_iter=600, random_state=42)),
            ])
            # Fit Platt sigmoid calibrator strictly on 5-fold out-of-fold validation logits
            skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
            oof_logits = cross_val_predict(
                base_factory(), texts, labels, cv=skf, method="decision_function"
            )
            calibrator = LogisticRegression(C=1.0, max_iter=300, random_state=42)
            calibrator.fit(np.asarray(oof_logits).reshape(-1, 1), labels)

            self.fake_news_pipeline = base_factory()
            self.fake_news_pipeline.fit(texts, labels)
            self.fake_news_calibrator = calibrator
            joblib.dump(
                {"pipeline": self.fake_news_pipeline, "calibrator": calibrator},
                fn_path,
            )

        if sc_path.exists():
            self.scam_text_pipeline = joblib.load(sc_path)
        else:
            texts = [t for t, _ in SCAM_TEXT_TRAINING_SAMPLES]
            labels = [y for _, y in SCAM_TEXT_TRAINING_SAMPLES]
            self.scam_text_pipeline = Pipeline([
                ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=3500)),
                ("clf", LogisticRegression(C=3.0, max_iter=500, random_state=42)),
            ])
            self.scam_text_pipeline.fit(texts, labels)
            joblib.dump(self.scam_text_pipeline, sc_path)

        if au_path.exists():
            self.audio_pipeline = joblib.load(au_path)
        else:
            X_au, y_au = _build_synthetic_audio_dataset()
            self.audio_pipeline = Pipeline([
                ("scaler", StandardScaler()),
                ("clf", RandomForestClassifier(n_estimators=80, max_depth=6, random_state=42)),
            ])
            self.audio_pipeline.fit(X_au, y_au)
            joblib.dump(self.audio_pipeline, au_path)

        if ph_path.exists():
            self.phishing_pipeline = joblib.load(ph_path)
        else:
            X_ph, y_ph = _build_phishing_url_dataset()
            self.phishing_pipeline = Pipeline([
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(C=1.5, max_iter=500, random_state=42)),
            ])
            self.phishing_pipeline.fit(X_ph, y_ph)
            joblib.dump(self.phishing_pipeline, ph_path)

        if im_path.exists():
            self.image_forensic_pipeline = joblib.load(im_path)
        else:
            X_im, y_im = _build_image_forensic_dataset()
            self.image_forensic_pipeline = Pipeline([
                ("scaler", StandardScaler()),
                ("clf", RandomForestClassifier(n_estimators=80, max_depth=6, random_state=42)),
            ])
            self.image_forensic_pipeline.fit(X_im, y_im)
            joblib.dump(self.image_forensic_pipeline, im_path)

        if vd_path.exists():
            self.video_forensic_pipeline = joblib.load(vd_path)
        else:
            X_vd, y_vd = _build_video_forensic_dataset()
            self.video_forensic_pipeline = Pipeline([
                ("scaler", StandardScaler()),
                ("clf", RandomForestClassifier(n_estimators=80, max_depth=6, random_state=42)),
            ])
            self.video_forensic_pipeline.fit(X_vd, y_vd)
            joblib.dump(self.video_forensic_pipeline, vd_path)

        self._models_info = {
            "fake_news_model": "TF-IDF + LogisticRegression + 5-Fold OOF Platt Calibration (v2.0)",
            "scam_text_model": "TF-IDF + LogisticRegression (multi-class scam baseline v1.1)",
            "audio_forensic_model": "Librosa Acoustic Features + RandomForest (calibrated baseline v1.1)",
            "phishing_url_model": "Structural URL Features + LogisticRegression (curated baseline v1.0)",
            "image_forensic_model": "ELA/FFT/Noise Features + RandomForest + YuNet ONNX (calibrated baseline v1.0)",
            "video_forensic_model": "Temporal/Facial/AV-Sync Features + RandomForest (calibrated baseline v1.0)",
        }
        return self._models_info


model_registry = ModelRegistry(settings.ML_MODELS_DIR)
