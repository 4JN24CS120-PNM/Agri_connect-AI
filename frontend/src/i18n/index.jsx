import React, { createContext, useContext, useState, useEffect } from 'react';
import en from './locales/en.json';
import kn from './locales/kn.json';
import hi from './locales/hi.json';

const translations = {
  en,
  kn,
  hi
};

export const SCHEDULED_LANGUAGES = [
  { code: 'en', name: 'English', native: 'English', supported: true },
  { code: 'kn', name: 'Kannada', native: 'ಕನ್ನಡ', supported: true },
  { code: 'hi', name: 'Hindi', native: 'हिन्दी', supported: true },
  { code: 'te', name: 'Telugu', native: 'తెలుగు', supported: false },
  { code: 'ta', name: 'Tamil', native: 'தமிழ்', supported: false },
  { code: 'ml', name: 'Malayalam', native: 'മലയാളം', supported: false },
  { code: 'mr', name: 'Marathi', native: 'मराठी', supported: false },
  { code: 'gu', name: 'Gujarati', native: 'ગુજરાતી', supported: false },
  { code: 'bn', name: 'Bengali', native: 'বাংলা', supported: false },
  { code: 'pa', name: 'Punjabi', native: 'ਪੰਜਾਬੀ', supported: false },
  { code: 'or', name: 'Odia', native: 'ଓଡ଼ିଆ', supported: false },
  { code: 'as', name: 'Assamese', native: 'অসমীয়া', supported: false },
  { code: 'ur', name: 'Urdu', native: 'اردو', supported: false },
  { code: 'sa', name: 'Sanskrit', native: 'संस्कृतम्', supported: false },
  { code: 'mai', name: 'Maithili', native: 'मैथिली', supported: false },
  { code: 'sant', name: 'Santali', native: 'ᱥᱟᱱᱛᱟᱲᱤ', supported: false },
  { code: 'ks', name: 'Kashmiri', native: 'कॉशुर', supported: false },
  { code: 'ne', name: 'Nepali', native: 'नेपाली', supported: false },
  { code: 'sd', name: 'Sindhi', native: 'سنڌي', supported: false },
  { code: 'kok', name: 'Konkani', native: 'कोंकणी', supported: false },
  { code: 'doi', name: 'Dogri', native: 'डोगरी', supported: false },
  { code: 'brx', name: 'Bodo', native: 'बड़ो', supported: false }
];

const LanguageContext = createContext();

export const LanguageProvider = ({ children }) => {
  const [currentLang, setCurrentLang] = useState(() => {
    return localStorage.getItem('agriconnect_language') || 'en';
  });

  const changeLanguage = (langCode) => {
    setCurrentLang(langCode);
    localStorage.setItem('agriconnect_language', langCode);
  };

  const t = (path, fallback = '') => {
    const keys = path.split('.');
    let dict = translations[currentLang] || translations.en;
    let result = dict;

    for (const key of keys) {
      if (result && result[key] !== undefined) {
        result = result[key];
      } else {
        result = null;
        break;
      }
    }

    if (result !== null && result !== undefined) {
      return result;
    }

    // Fallback to English
    let enResult = translations.en;
    for (const key of keys) {
      if (enResult && enResult[key] !== undefined) {
        enResult = enResult[key];
      } else {
        enResult = null;
        break;
      }
    }

    return enResult !== null && enResult !== undefined ? enResult : (fallback || path);
  };

  return (
    <LanguageContext.Provider value={{ currentLang, changeLanguage, t, languages: SCHEDULED_LANGUAGES }}>
      {children}
    </LanguageContext.Provider>
  );
};

export const useLanguage = () => useContext(LanguageContext);
