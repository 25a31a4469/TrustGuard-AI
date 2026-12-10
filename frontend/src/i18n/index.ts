import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

import en from '../locales/en.json';
import hi from '../locales/hi.json';
import te from '../locales/te.json';
import ta from '../locales/ta.json';
import kn from '../locales/kn.json';
import ml from '../locales/ml.json';
import bn from '../locales/bn.json';

export const SUPPORTED_LANGUAGES = ['en', 'hi', 'te', 'ta', 'kn', 'ml', 'bn'] as const;
export type SupportedLanguage = (typeof SUPPORTED_LANGUAGES)[number];

const savedLang = typeof window !== 'undefined' ? localStorage.getItem('tg_lang') : null;
const initialLang: SupportedLanguage =
  savedLang && (SUPPORTED_LANGUAGES as readonly string[]).includes(savedLang)
    ? (savedLang as SupportedLanguage)
    : 'en';

i18n.use(initReactI18next).init({
  resources: {
    en: { translation: en },
    hi: { translation: hi },
    te: { translation: te },
    ta: { translation: ta },
    kn: { translation: kn },
    ml: { translation: ml },
    bn: { translation: bn },
  },
  lng: initialLang,
  fallbackLng: 'en',
  interpolation: {
    escapeValue: false,
  },
});

if (typeof document !== 'undefined') {
  document.documentElement.lang = initialLang;
}

export default i18n;
