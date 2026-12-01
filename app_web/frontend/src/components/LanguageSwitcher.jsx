import { useState } from 'react';
import { useI18n } from '../context/I18nContext';

const OPTIONS = [
  { code: 'es', label: 'Español', short: 'ES' },
  { code: 'en', label: 'English', short: 'EN' },
];

export default function LanguageSwitcher() {
  const { lang, setLang } = useI18n();
  const [open, setOpen] = useState(false);

  const currentOption = OPTIONS.find((opt) => opt.code === lang) || OPTIONS[0];

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-surface-container-lowest shadow-sm hover:bg-surface-container text-on-surface text-label-md font-label-md transition-all cursor-pointer border border-slate-200/70"
      >
        <span className="material-symbols-outlined text-[15px] text-secondary">translate</span>
        <span>
          {currentOption.label} ({currentOption.short})
        </span>
        <span
          className={`material-symbols-outlined text-[15px] text-outline transition-transform ${
            open ? 'rotate-180' : ''
          }`}
        >
          expand_more
        </span>
      </button>

      {open && (
        <div className="absolute right-0 mt-1.5 w-40 rounded-xl bg-surface-container-lowest shadow-xl py-1.5 z-40 border border-slate-200/70">
          {OPTIONS.map((opt) => {
            const active = opt.code === lang;
            return (
              <button
                key={opt.code}
                type="button"
                onClick={() => {
                  setLang(opt.code);
                  setOpen(false);
                }}
                className={`w-full text-left px-3.5 py-1.5 font-label-md text-label-md flex items-center justify-between hover:bg-surface-container-low transition-colors cursor-pointer ${
                  active ? 'text-primary font-bold' : 'text-on-surface-variant'
                }`}
              >
                <span>{opt.label}</span>
                <span
                  className={`text-[10px] font-bold ${
                    active ? 'text-secondary' : 'text-outline'
                  }`}
                >
                  {opt.short}
                </span>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
