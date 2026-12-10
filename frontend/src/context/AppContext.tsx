import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { api, getStoredToken, setStoredToken } from '../services/api';
import { SupportedLanguage, ThreatAlert, UserProfile } from '../types';

export const LANGUAGE_META: Record<SupportedLanguage, { name: string; native: string; speechCode: string }> = {
  en: { name: 'English', native: 'English', speechCode: 'en-IN' },
  hi: { name: 'Hindi', native: 'हिन्दी', speechCode: 'hi-IN' },
  te: { name: 'Telugu', native: 'తెలుగు', speechCode: 'te-IN' },
  ta: { name: 'Tamil', native: 'தமிழ்', speechCode: 'ta-IN' },
  kn: { name: 'Kannada', native: 'ಕನ್ನಡ', speechCode: 'kn-IN' },
  ml: { name: 'Malayalam', native: 'മലയാളം', speechCode: 'ml-IN' },
  bn: { name: 'Bengali', native: 'বাংলা', speechCode: 'bn-IN' },
};

const VALID_LANGS: SupportedLanguage[] = ['en', 'hi', 'te', 'ta', 'kn', 'ml', 'bn'];

interface AppContextValue {
  user: UserProfile | null;
  authLoading: boolean;
  language: SupportedLanguage;
  setLanguage: (lang: SupportedLanguage) => void;
  familySimpleMode: boolean;
  setFamilySimpleMode: (val: boolean) => void;
  alerts: ThreatAlert[];
  unreadAlerts: number;
  refreshAlerts: () => Promise<void>;
  loginSuccess: (token: string, user: UserProfile) => void;
  logout: () => void;
  updateUserLocal: (user: UserProfile) => void;
  speakText: (text: string, lang?: SupportedLanguage) => void;
  stopSpeech: () => void;
}

const AppContext = createContext<AppContextValue | undefined>(undefined);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { i18n } = useTranslation();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [language, setLanguageState] = useState<SupportedLanguage>(() => {
    const saved = localStorage.getItem('tg_lang') as SupportedLanguage;
    return VALID_LANGS.includes(saved) ? saved : 'en';
  });
  const [familySimpleMode, setFamilySimpleMode] = useState(false);
  const [alerts, setAlerts] = useState<ThreatAlert[]>([]);
  const [unreadAlerts, setUnreadAlerts] = useState(0);

  const applyLanguage = useCallback(
    (lang: SupportedLanguage) => {
      const safeLang: SupportedLanguage = VALID_LANGS.includes(lang) ? lang : 'en';
      setLanguageState(safeLang);
      localStorage.setItem('tg_lang', safeLang);
      i18n.changeLanguage(safeLang);
      if (typeof document !== 'undefined') {
        document.documentElement.lang = safeLang;
      }
    },
    [i18n]
  );

  const refreshAlerts = useCallback(async () => {
    try {
      const data = await api.listAlerts();
      setAlerts(data.alerts);
      setUnreadAlerts(data.unread_count);
    } catch {
      // Backend might still be starting
    }
  }, []);

  useEffect(() => {
    i18n.changeLanguage(language);
    if (typeof document !== 'undefined') {
      document.documentElement.lang = language;
    }
  }, [i18n, language]);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setAuthLoading(false);
      refreshAlerts();
      return;
    }
    api
      .me()
      .then((res) => {
        setUser(res.user);
        const userLang = res.user.preferred_language as SupportedLanguage;
        if (VALID_LANGS.includes(userLang)) {
          applyLanguage(userLang);
        }
        setFamilySimpleMode(res.user.family_simple_mode || false);
      })
      .catch(() => {
        setStoredToken(null);
      })
      .finally(() => {
        setAuthLoading(false);
        refreshAlerts();
      });
  }, [applyLanguage, refreshAlerts]);

  const setLanguage = (lang: SupportedLanguage) => {
    applyLanguage(lang);
    if (user) {
      api.updateSettings({ preferred_language: lang }).catch(() => {});
    }
  };

  const loginSuccess = (token: string, u: UserProfile) => {
    setStoredToken(token);
    setUser(u);
    applyLanguage((u.preferred_language as SupportedLanguage) || 'en');
    setFamilySimpleMode(u.family_simple_mode || false);
    refreshAlerts();
  };

  const logout = () => {
    setStoredToken(null);
    setUser(null);
  };

  const updateUserLocal = (u: UserProfile) => {
    setUser(u);
    applyLanguage((u.preferred_language as SupportedLanguage) || 'en');
    setFamilySimpleMode(u.family_simple_mode || false);
  };

  const speakText = (text: string, lang: SupportedLanguage = language) => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    const targetCode = LANGUAGE_META[lang]?.speechCode || 'en-IN';
    utter.lang = targetCode;
    utter.rate = 0.94;
    const voices = window.speechSynthesis.getVoices();
    const match =
      voices.find((v) => v.lang.toLowerCase().startsWith(lang)) ||
      voices.find((v) => v.lang.toLowerCase() === targetCode.toLowerCase());
    if (match) utter.voice = match;
    window.speechSynthesis.speak(utter);
  };

  const stopSpeech = () => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
  };

  return (
    <AppContext.Provider
      value={{
        user,
        authLoading,
        language,
        setLanguage,
        familySimpleMode,
        setFamilySimpleMode,
        alerts,
        unreadAlerts,
        refreshAlerts,
        loginSuccess,
        logout,
        updateUserLocal,
        speakText,
        stopSpeech,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used within AppProvider');
  return ctx;
}
