from typing import Any, Dict, List, Optional

# Language metadata for Web Speech API STT & TTS across Indian scheduled languages

LANGUAGE_ALIASES = {
    "en-in": "en",
    "en-us": "en",
    "kn-in": "kn",
    "hi-in": "hi",
    "te-in": "te",
    "ta-in": "ta",
    "ml-in": "ml",
    "mr-in": "mr",
    "gu-in": "gu",
    "bn-in": "bn",
    "pa-in": "pa",
    "or-in": "or",
    "as-in": "as",
    "ur-in": "ur",
}


class SpeechService:
    SUPPORTED_LANGUAGES: List[Dict[str, Any]] = [
        {"code": "en", "name": "English", "native": "English", "tts_voice": "en-IN", "status": "fully_implemented"},
        {"code": "kn", "name": "Kannada", "native": "ಕನ್ನಡ", "tts_voice": "kn-IN", "status": "fully_implemented"},
        {"code": "hi", "name": "Hindi", "native": "हिन्दी", "tts_voice": "hi-IN", "status": "fully_implemented"},
        {"code": "ta", "name": "Tamil", "native": "தமிழ்", "tts_voice": "ta-IN", "status": "fully_implemented"},
        {"code": "te", "name": "Telugu", "native": "తెలుగు", "tts_voice": "te-IN", "status": "fully_implemented"},
        {"code": "ml", "name": "Malayalam", "native": "മലയാളം", "tts_voice": "ml-IN", "status": "fully_implemented"},
        {"code": "mr", "name": "Marathi", "native": "मराठी", "tts_voice": "mr-IN", "status": "fully_implemented"},
        {"code": "gu", "name": "Gujarati", "native": "ગુજરાતી", "tts_voice": "gu-IN", "status": "fully_implemented"},
        {"code": "bn", "name": "Bengali", "native": "বাংলা", "tts_voice": "bn-IN", "status": "fully_implemented"},
        {"code": "pa", "name": "Punjabi", "native": "ਪੰਜਾਬੀ", "tts_voice": "pa-IN", "status": "fully_implemented"},
        {"code": "or", "name": "Odia", "native": "ଓଡ଼ିଆ", "tts_voice": "or-IN", "status": "multilingual_ready"},
        {"code": "as", "name": "Assamese", "native": "অসমীয়া", "tts_voice": "as-IN", "status": "multilingual_ready"},
        {"code": "ur", "name": "Urdu", "native": "اردو", "tts_voice": "ur-IN", "status": "multilingual_ready"},
        {"code": "sa", "name": "Sanskrit", "native": "संस्कृतम्", "tts_voice": "sa-IN", "status": "architecture_ready"},
        {"code": "mai", "name": "Maithili", "native": "मैथिली", "tts_voice": "mai-IN", "status": "architecture_ready"},
        {"code": "sant", "name": "Santali", "native": "ᱥᱟᱱᱛᱟᱲᱤ", "tts_voice": "sat-IN", "status": "architecture_ready"},
        {"code": "ks", "name": "Kashmiri", "native": "कॉशुर", "tts_voice": "ks-IN", "status": "architecture_ready"},
        {"code": "ne", "name": "Nepali", "native": "नेपाली", "tts_voice": "ne-IN", "status": "architecture_ready"},
        {"code": "sd", "name": "Sindhi", "native": "سنڌي", "tts_voice": "sd-IN", "status": "architecture_ready"},
        {"code": "kok", "name": "Konkani", "native": "कोंकणी", "tts_voice": "kok-IN", "status": "architecture_ready"},
        {"code": "doi", "name": "Dogri", "native": "डोगरी", "tts_voice": "doi-IN", "status": "architecture_ready"},
        {"code": "brx", "name": "Bodo", "native": "बड़ो", "tts_voice": "brx-IN", "status": "architecture_ready"},
    ]

    @staticmethod
    def normalize_language_code(code: Optional[str]) -> str:
        if not code:
            return "en"
        lowered = code.strip().lower()
        if lowered in LANGUAGE_ALIASES:
            return LANGUAGE_ALIASES[lowered]
        base = lowered.split("-")[0]
        return LANGUAGE_ALIASES.get(lowered, base)

    @staticmethod
    def get_supported_languages() -> List[Dict[str, Any]]:
        return SpeechService.SUPPORTED_LANGUAGES

    @staticmethod
    def get_language_config(code: str) -> Dict[str, Any]:
        norm = SpeechService.normalize_language_code(code)
        for lang in SpeechService.SUPPORTED_LANGUAGES:
            if lang["code"] == norm:
                return lang
        return SpeechService.SUPPORTED_LANGUAGES[0]
