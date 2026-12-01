import { createContext, useContext, useMemo, useState } from 'react';
import { translations } from '../i18n/translations';

const LANG_STORAGE_KEY = 'haleun_lang';

const I18nContext = createContext(null);

export function I18nProvider({ children }) {
  const [lang, setLangState] = useState(() => {
    const saved = localStorage.getItem(LANG_STORAGE_KEY);
    return saved === 'en' ? 'en' : 'es';
  });

  const setLang = (nextLang) => {
    const normalized = nextLang === 'en' ? 'en' : 'es';
    setLangState(normalized);
    localStorage.setItem(LANG_STORAGE_KEY, normalized);
  };

  const value = useMemo(() => {
    const t = (key, params = {}) => {
      const parts = key.split('.');
      let current = translations[lang] || translations.es;
      for (const part of parts) {
        current = current?.[part];
      }
      if (typeof current !== 'string') {
        return key;
      }
      return Object.entries(params).reduce(
        (acc, [paramKey, paramValue]) => acc.replace(`{${paramKey}}`, String(paramValue)),
        current,
      );
    };
    return { lang, setLang, t };
  }, [lang]);

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n() {
  const ctx = useContext(I18nContext);
  if (!ctx) {
    throw new Error('useI18n must be used inside I18nProvider');
  }
  return ctx;
}
