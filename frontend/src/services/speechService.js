// Unified Client-Side Speech-to-Text (STT) and Text-to-Speech (TTS) Service
// Supports Indian scheduled languages cleanly with Web Speech API + manual typing fallback.

const LANG_BCP47_MAP = {
  en: 'en-IN',
  kn: 'kn-IN',
  hi: 'hi-IN',
  te: 'te-IN',
  ta: 'ta-IN',
  ml: 'ml-IN',
  mr: 'mr-IN',
  gu: 'gu-IN',
  bn: 'bn-IN',
  pa: 'pa-IN',
  or: 'or-IN',
  as: 'as-IN',
  ur: 'ur-IN',
  sa: 'sa-IN',
  mai: 'mai-IN',
  sant: 'sat-IN',
  ks: 'ks-IN',
  ne: 'ne-IN',
  sd: 'sd-IN',
  kok: 'kok-IN',
  doi: 'doi-IN',
  brx: 'brx-IN'
};

export const SPEECH_LANGUAGES = [
  { code: 'en', name: 'English', native: 'English' },
  { code: 'kn', name: 'Kannada', native: 'ಕನ್ನಡ' },
  { code: 'hi', name: 'Hindi', native: 'हिन्दी' },
  { code: 'ta', name: 'Tamil', native: 'தமிழ்' },
  { code: 'te', name: 'Telugu', native: 'తెలుగు' },
  { code: 'ml', name: 'Malayalam', native: 'മലയാളം' },
  { code: 'mr', name: 'Marathi', native: 'मराठी' },
  { code: 'gu', name: 'Gujarati', native: 'ગુજરાતી' },
  { code: 'bn', name: 'Bengali', native: 'বাংলা' },
  { code: 'pa', name: 'Punjabi', native: 'ਪੰਜਾਬੀ' }
];

export const speechService = {
  isSupported: () => {
    return typeof window !== 'undefined' && !!(window.SpeechRecognition || window.webkitSpeechRecognition);
  },

  isTtsSupported: () => {
    return typeof window !== 'undefined' && 'speechSynthesis' in window;
  },

  getBcp47Locale: (langCode = 'en') => {
    const clean = (langCode || 'en').split('-')[0].toLowerCase();
    return LANG_BCP47_MAP[clean] || `${clean}-IN`;
  },

  detectScriptLanguage: (text = '', fallback = 'en') => {
    if (!text) return fallback;
    if (/[\u0C80-\u0CFF]/.test(text)) return 'kn';
    if (/[\u0900-\u097F]/.test(text)) return 'hi';
    if (/[\u0B80-\u0BFF]/.test(text)) return 'ta';
    if (/[\u0C00-\u0C7F]/.test(text)) return 'te';
    if (/[\u0D00-\u0D7F]/.test(text)) return 'ml';
    if (/[\u0A80-\u0AFF]/.test(text)) return 'gu';
    if (/[\u0980-\u09FF]/.test(text)) return 'bn';
    if (/[\u0A00-\u0A7F]/.test(text)) return 'pa';
    return (fallback || 'en').split('-')[0].toLowerCase();
  },

  createRecognizer: ({ onInterim, onFinal, onError, onEnd, lang = 'en' }) => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      onError?.('Browser speech recognition is unavailable here. Please type manually.');
      return null;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = speechService.getBcp47Locale(lang);
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.maxAlternatives = 1;

    recognition.onresult = (event) => {
      let interimTranscript = '';
      let finalTranscript = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const transcript = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          finalTranscript += transcript;
        } else {
          interimTranscript += transcript;
        }
      }
      if (interimTranscript && onInterim) onInterim(interimTranscript.trim());
      if (finalTranscript && onFinal) onFinal(finalTranscript.trim());
    };

    recognition.onerror = (event) => {
      if (event.error === 'not-allowed') {
        onError?.('Microphone permission denied. Please enable microphone access.');
      } else if (event.error === 'no-speech') {
        onError?.('No speech detected. Please speak clearly.');
      } else if (event.error === 'audio-capture') {
        onError?.('No microphone found.');
      } else if (event.error === 'aborted') {
        return;
      } else {
        onError?.(`Speech recognition error: ${event.error}`);
      }
    };

    recognition.onend = () => onEnd?.();
    return recognition;
  },

  speakText: (text, lang = 'en', options = {}) => {
    if (!text) return;
    speechService.stopSpeaking();

    const { rate = 1.0, onStart, onEnd, onError } = options;
    const cleanText = String(text)
      .replace(/\*\*/g, '')
      .replace(/[#_`]/g, '')
      .replace(/\[([^\]]+)\]\([^\)]+\)/g, '$1')
      .trim();
    if (!cleanText) return;

    if (!speechService.isTtsSupported()) {
      onError?.('Browser speech synthesis is not supported on this device.');
      onEnd?.();
      return;
    }

    const detectedLang = speechService.detectScriptLanguage(cleanText, lang);
    const targetLocale = speechService.getBcp47Locale(detectedLang);
    const baseCode = detectedLang.split('-')[0].toLowerCase();

    const voices = window.speechSynthesis.getVoices() || [];
    const matchingVoice = voices.find((v) => {
      const vl = (v.lang || '').toLowerCase();
      return vl === targetLocale.toLowerCase() || vl.startsWith(`${baseCode}-`) || vl === baseCode;
    });

    if (!matchingVoice && baseCode !== 'en') {
      onError?.(
        `No native ${targetLocale} system voice is installed in this browser for spoken playback.`
      );
      onEnd?.();
      return;
    }

    const utterance = new SpeechSynthesisUtterance(cleanText);
    utterance.lang = targetLocale;
    utterance.rate = rate;
    if (matchingVoice) utterance.voice = matchingVoice;
    utterance.onstart = () => onStart?.({ provider: 'browser_tts', voice: matchingVoice?.name || targetLocale });
    utterance.onend = () => onEnd?.();
    utterance.onerror = () => onEnd?.();
    window.speechSynthesis.speak(utterance);
  },

  stopSpeaking: () => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
  }
};

export default speechService;
