"""
Indian Regional Language Intelligence Service.

Supports 7 languages:
- English (en)
- Telugu (te)
- Hindi (hi)
- Tamil (ta)
- Kannada (kn)
- Malayalam (ml)
- Bengali (bn)

Capabilities:
- Unicode script detection + Romanized Indian-language scam lexicon
- Translation to English for unified NLP/scam analysis and back to user's chosen language
- Localized warning explanations & Telugu voice-guidance scripts
"""

from typing import Any, Dict, List
import re
from deep_translator import GoogleTranslator

from app.detectors.scam_chat_detector import analyze_scam_conversation


SUPPORTED_LANGUAGES = {
    "en": {"name": "English", "native": "English", "speech_code": "en-IN"},
    "te": {"name": "Telugu", "native": "తెలుగు", "speech_code": "te-IN"},
    "hi": {"name": "Hindi", "native": "हिन्दी", "speech_code": "hi-IN"},
    "ta": {"name": "Tamil", "native": "தமிழ்", "speech_code": "ta-IN"},
    "kn": {"name": "Kannada", "native": "ಕನ್ನಡ", "speech_code": "kn-IN"},
    "ml": {"name": "Malayalam", "native": "മലയാളം", "speech_code": "ml-IN"},
    "bn": {"name": "Bengali", "native": "বাংলা", "speech_code": "bn-IN"},
}

SCRIPT_RANGES = {
    "te": r"[\u0C00-\u0C7F]",
    "hi": r"[\u0900-\u097F]",
    "ta": r"[\u0B80-\u0BFF]",
    "kn": r"[\u0C80-\u0CFF]",
    "ml": r"[\u0D00-\u0D7F]",
    "bn": r"[\u0980-\u09FF]",
}

# Romanized + native script regional scam cues
REGIONAL_SCAM_KEYWORDS = [
    ("te", r"\b(dabbulu|pampandi|otp\s*cheppandi|bank\s*nundi|block\s*avuthundi|urgent\s*ga|pin\s*kottandi|lottery\s*gelicharu)\b", "Telugu scam urgency/payment phrasing"),
    ("hi", r"\b(paise\s*bhejo|otp\s*batao|khata\s*band|kyc\s*karo|turant|naam\s*par\s*inaam|police\s*case)\b", "Hindi scam urgency/payment phrasing"),
    ("ta", r"\b(panam\s*anuppunga|otp\s*sollunga|bank\s*account\s*block|udane|parisu)\b", "Tamil scam urgency/payment phrasing"),
    ("kn", r"\b(hana\s*kalisi|otp\s*heli|khate\s*block|taksna)\b", "Kannada scam urgency/payment phrasing"),
    ("ml", r"\b(panam\s*ayakkuka|otp\s*parayoo|account\s*block|udane)\b", "Malayalam scam urgency/payment phrasing"),
    ("bn", r"\b(taka\s*pathao|otp\s*bolo|khata\s*bondho|ekhuni)\b", "Bengali scam urgency/payment phrasing"),
]

LOCALIZED_WARNINGS = {
    "en": {
        "high": "WARNING: High-risk scam indicators detected! Do NOT share OTPs, UPI PINs, or send money. Verify independently.",
        "medium": "CAUTION: Suspicious patterns detected. Verify the sender through an official phone number before taking action.",
        "low": "LOW RISK: No strong scam keywords detected, though always stay alert for unexpected money or OTP requests.",
        "voice_guidance": "Warning from TrustGuard AI. This message shows suspicious scam signs. Never share your OTP, UPI PIN, or transfer money urgently without calling your bank or family member on a known number.",
    },
    "te": {
        "high": "హెచ్చరిక: ఈ సందేశంలో మోసపూరిత (స్కామ్) సంకేతాలు కనిపించాయి! ఎట్టి పరిస్థితుల్లోనూ OTP, UPI PIN లేదా డబ్బు పంపకండి. వెంటనే మీ బ్యాంక్ లేదా కుటుంబ సభ్యులను తెలిసిన నంబర్‌కు కాల్ చేసి నిర్ధారించుకోండి.",
        "medium": "జాగ్రత్త: అనుమానాస్పద అంశాలు గుర్తించబడ్డాయి. ఎటువంటి లింక్ క్లిక్ చేయకండి మరియు అధికారిక నంబర్ ద్వారా నిర్ధారించుకోండి.",
        "low": "తక్కువ ప్రమాదం: బలమైన స్కామ్ సంకేతాలు లేవు, కానీ తెలియని వ్యక్తులకు OTP లేదా డబ్బు వివరాలు ఇవ్వకండి.",
        "voice_guidance": "ట్రస్ట్‌గార్డ్ ఏఐ హెచ్చరిక. ఈ సందేశంలో లేదా కాల్‌లో అనుమానాస్పద మోసపూరిత సంకేతాలు ఉన్నాయి. దయచేసి ఎవరికీ మీ ఓటీపీ, యూపీఐ పిన్ చెప్పకండి, మరియు అత్యవసరంగా డబ్బు పంపకండి.",
    },
    "hi": {
        "high": "चेतावनी: इस संदेश में उच्च-जोखिम वाले घोटाले (स्कैम) के संकेत मिले हैं! अपना OTP, UPI PIN साझा न करें और पैसे न भेजें।",
        "medium": "सावधान: संदिग्ध पैटर्न पाए गए हैं। किसी भी लिंक पर क्लिक करने से पहले आधिकारिक नंबर से पुष्टि करें।",
        "low": "कम जोखिम: कोई गंभीर स्कैम संकेत नहीं मिला, फिर भी अनजान अनुरोधों से सतर्क रहें।",
        "voice_guidance": "ट्रस्टगार्ड एआई की चेतावनी। इस संदेश में संदिग्ध धोखाधड़ी के संकेत हैं। कृपया अपना ओटीपी या यूपीआई पिन किसी के साथ साझा न करें।",
    },
    "ta": {
        "high": "எச்சரிக்கை: இந்தச் செய்தியில் அதிக ஆபத்தான மோசடி அறிகுறிகள் உள்ளன! OTP, UPI PIN அல்லது பணத்தை ஒருபோதும் பகிர வேண்டாம்.",
        "medium": "கவனம்: சந்தேகத்திற்கிடமான அறிகுறிகள் கண்டறியப்பட்டுள்ளன. அதிகாரப்பூர்வ எண்ணில் சரிபார்க்கவும்.",
        "low": "குறைந்த ஆபத்து: தீவிர மோசடி அறிகுறிகள் இல்லை; இருப்பினும் எச்சரிக்கையாக இருங்கள்.",
        "voice_guidance": "டிரஸ்ட் கார்ட் ஏஐ எச்சரிக்கை. இந்தச் செய்தியில் மோசடி அறிகுறிகள் உள்ளன. உங்கள் ஓடிபி மற்றும் யுபிஐ பின் எண்ணை யாருக்கும் பகிர வேண்டாம்.",
    },
    "kn": {
        "high": "ಎಚ್ಚರಿಕೆ: ಈ ಸಂದೇಶದಲ್ಲಿ ವಂಚನೆಯ (ಸ್ಕ್ಯಾಮ್) ಗಂಭೀರ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿವೆ! OTP, UPI PIN ಅಥವಾ ಹಣವನ್ನು ಹಂಚಿಕೊಳ್ಳಬೇಡಿ.",
        "medium": "ಜಾಗ್ರತೆ: ಅನುಮಾನಾಸ್ಪದ ಅಂಶಗಳು ಪತ್ತೆಯಾಗಿವೆ. ಕ್ರಮ ಕೈಗೊಳ್ಳುವ ಮೊದಲು ಅಧಿಕೃತ ಸಂಖ್ಯೆಯಿಂದ ದೃಢೀಕರಿಸಿ.",
        "low": "ಕಡಿಮೆ ಅಪಾಯ: ಪ್ರಬಲ ವಂಚನೆ ಲಕ್ಷಣಗಳಿಲ್ಲ, ಆದರೂ ಅಪರಿಚಿತ ವಿನಂತಿಗಳ ಬಗ್ಗೆ ಎಚ್ಚರದಿಂದಿರಿ.",
        "voice_guidance": "ಟ್ರಸ್ಟ್‌ಗಾರ್ಡ್ ಎಐ ಎಚ್ಚರಿಕೆ. ಈ ಸಂದೇಶದಲ್ಲಿ ಅನುಮಾನಾಸ್ಪದ ವಂಚನೆ ಲಕ್ಷಣಗಳಿವೆ. ದಯವಿಟ್ಟು ನಿಮ್ಮ ಒಟಿಪಿ ಅಥವಾ ಯುಪಿಐ ಪಿನ್ ಹಂಚಿಕೊಳ್ಳಬೇಡಿ.",
    },
    "ml": {
        "high": "മുന്നറിയിപ്പ്: ഈ സന്ദേശത്തിൽ ഗുരുതരമായ തട്ടിപ്പ് ലക്ഷണങ്ങൾ കണ്ടെത്തി! OTP, UPI PIN എന്നിവ പങ്കിടുകയോ പണം അയയ്ക്കുകയോ ചെയ്യരുത്.",
        "medium": "ജാഗ്രത: സംശയാസ്പദമായ സൂചനകൾ കണ്ടെത്തി. ഔദ്യോഗിക നമ്പറിൽ വിളിച്ചു ഉറപ്പാക്കുക.",
        "low": "കുറഞ്ഞ അപകടസാധ്യത: ശക്തമായ തട്ടിപ്പ് ലക്ഷണങ്ങളില്ല, എങ്കിലും ജാഗ്രത പാലിക്കുക.",
        "voice_guidance": "ട്രസ്റ്റ്‌ഗാർഡ് എഐ മുന്നറിയിപ്പ്. ഈ സന്ദേശത്തിൽ തട്ടിപ്പ് ലക്ഷണങ്ങൾ ഉണ്ട്. ദയവായി ഒടിപി അല്ലെങ്കിൽ യുപിഐ പിൻ പങ്കിടരുത്.",
    },
    "bn": {
        "high": "সতর্কতা: এই বার্তায় উচ্চ-ঝুঁকিপূর্ণ প্রতারণার (স্ক্যাম) লক্ষণ পাওয়া গেছে! কখনোই OTP, UPI PIN শেয়ার করবেন না বা টাকা পাঠাবেন না।",
        "medium": "সাবধান: সন্দেহজনক প্যাটার্ন শনাক্ত হয়েছে। কোনো পদক্ষেপ নেওয়ার আগে অফিসিয়াল নম্বরে যাচাই করুন।",
        "low": "কম ঝুঁকি: কোনো বড় প্রতারণার লক্ষণ পাওয়া যায়নি, তবে অজানা অনুরোধে সতর্ক থাকুন।",
        "voice_guidance": "ট্রাস্টগার্ড এআই সতর্কবার্তা। এই বার্তায় সন্দেহজনক প্রতারণার ইঙ্গিত রয়েছে। অনুগ্রহ করে আপনার ওটিপি বা ইউপিআই পিন কারো সাথে শেয়ার করবেন না।",
    },
}


def detect_script_language(text: str) -> str:
    for lang_code, pattern in SCRIPT_RANGES.items():
        if re.search(pattern, text):
            return lang_code
    lower = text.lower()
    for lang_code, pattern, _ in REGIONAL_SCAM_KEYWORDS:
        if re.search(pattern, lower):
            return lang_code
    return "en"


def safe_translate(text: str, target: str = "en") -> Dict[str, Any]:
    if not text.strip():
        return {"translated": "", "status": "empty"}
    try:
        translated = GoogleTranslator(source="auto", target=target).translate(text[:3500])
        return {"translated": translated or text, "status": "translated"}
    except Exception as exc:
        return {"translated": text, "status": f"fallback_offline ({type(exc).__name__})"}


def analyze_regional_text(text: str, target_language: str = "te") -> Dict[str, Any]:
    cleaned = (text or "").strip()
    if len(cleaned) < 4:
        return {"success": False, "error": "Please provide text or audio speech in any supported language."}

    if target_language not in SUPPORTED_LANGUAGES:
        target_language = "en"

    detected_lang = detect_script_language(cleaned)
    en_translation = safe_translate(cleaned, target="en") if detected_lang != "en" or any(ord(c) > 127 for c in cleaned) else {
        "translated": cleaned, "status": "native_english"
    }

    english_text = en_translation["translated"]
    # Run unified scam conversation analyzer on English translation + original text
    scam_res = analyze_scam_conversation(f"{english_text}\n{cleaned}" if english_text != cleaned else cleaned)
    if not scam_res.get("success"):
        return scam_res

    # Check regional Romanized / native cues directly
    regional_hits: List[Dict[str, Any]] = []
    lower = cleaned.lower()
    extra_score = 0.0
    for lang_code, pattern, label in REGIONAL_SCAM_KEYWORDS:
        if re.search(pattern, lower):
            extra_score += 22.0
            regional_hits.append({
                "indicator": label,
                "category": f"regional_{lang_code}",
                "detail": f"Matched regional scam expression in {SUPPORTED_LANGUAGES[lang_code]['name']}.",
                "weight": 22,
            })

    combined_score = min(98.0, scam_res["risk_score"] + extra_score)
    if combined_score >= 75:
        risk_level = "CRITICAL"
        tier = "high"
    elif combined_score >= 50:
        risk_level = "HIGH"
        tier = "high"
    elif combined_score >= 28:
        risk_level = "MEDIUM"
        tier = "medium"
    else:
        risk_level = "LOW"
        tier = "low"

    loc_pack = LOCALIZED_WARNINGS.get(target_language, LOCALIZED_WARNINGS["en"])
    localized_warning = loc_pack[tier]
    voice_guidance_text = loc_pack["voice_guidance"]

    # Translate detailed explanation into target language if not English
    translated_summary = scam_res["explanation"]
    if target_language != "en":
        tr_sum = safe_translate(scam_res["explanation"], target=target_language)
        if tr_sum["status"] == "translated":
            translated_summary = tr_sum["translated"]

    return {
        "success": True,
        "detected_language": detected_lang,
        "detected_language_name": SUPPORTED_LANGUAGES.get(detected_lang, {}).get("name", "English"),
        "target_language": target_language,
        "target_language_name": SUPPORTED_LANGUAGES[target_language]["name"],
        "target_speech_code": SUPPORTED_LANGUAGES[target_language]["speech_code"],
        "original_text": cleaned,
        "english_translation": english_text,
        "translation_status": en_translation["status"],
        "scam_category": scam_res["scam_category"],
        "risk_score": round(combined_score, 1),
        "risk_level": risk_level,
        "detection_confidence": scam_res["detection_confidence"],
        "localized_warning": localized_warning,
        "localized_explanation": translated_summary,
        "voice_guidance_script": voice_guidance_text,
        "telugu_voice_guidance": LOCALIZED_WARNINGS["te"]["voice_guidance"],
        "indicators": scam_res["indicators"] + regional_hits,
        "suspicious_phrases": scam_res["suspicious_phrases"],
        "recommendations": scam_res["recommendations"],
    }
