import { Outlet, useNavigate } from 'react-router-dom';
import LanguageSwitcher from './LanguageSwitcher';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';
import Logou from '../assets/Logou.png';
import LHaleun from '../assets/LHaleun.png';


function getInitials(name, email) {
  const source = (name || email || 'HU').trim();
  const parts = source.split(/\s+/).filter(Boolean);
  return (parts.length >= 2 ? `${parts[0][0]}${parts[1][0]}` : source.slice(0, 2)).toUpperCase();
}

export default function AppLayout() {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { t } = useI18n();
  const levelInfo = user?.learner?.level;
  const levelText = levelInfo
    ? `${levelInfo.code} ${levelInfo.name}`
    : user?.role === 'administrator'
      ? t('home.adminBadge')
      : t('home.noLevel');
  const tokens = user?.learner?.available_tokens;
  const subtitle = user?.learner?.program || user?.administrator?.department || t('common.universityName');

  const handleLogout = async () => {
    await logout();
    navigate('/', { replace: true });
  };

  return (
    <div className="min-h-screen w-full bg-background flex flex-col">
      <header className="w-full bg-white border-b border-slate-200/80 px-3 sm:px-6 py-2.5 grid grid-cols-[1fr_auto_1fr] items-center shadow-sm z-20 gap-2">
        <button
          type="button"
          onClick={() => navigate('/inicio')}
          aria-label="Ir al inicio"
          className="justify-self-start flex items-center gap-2 sm:gap-3 text-left rounded-lg hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-unal-green p-1 cursor-pointer"
        >
          <span className="h-10 w-10 sm:h-11 sm:w-11 flex-shrink-0 flex items-center justify-center p-0.5 rounded-lg bg-slate-50 border border-slate-200/70">
            <img alt="Escudo Universidad Nacional de Colombia" className="h-full w-full object-contain" src={LHaleun} />
          </span>
          <span className="hidden sm:flex flex-col">
            <span className="flex items-center gap-1.5">
              <span className="font-display font-bold text-lg text-unal-navy tracking-tight leading-none">HALEUN</span>
              <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-unal-green text-white tracking-wider uppercase leading-none">UNAL</span>
            </span>
            <span className="text-[11px] font-medium text-slate-500 leading-tight">{t('common.universitySubtitle')}</span>
          </span>
        </button>

        <div className="flex items-center justify-center gap-2 sm:gap-3">
          <div className="hidden sm:flex items-center gap-2 px-2.5 sm:px-3.5 py-1.5 rounded-full bg-unal-green-light border border-unal-green/30 shadow-xs">
            <span className="material-symbols-outlined text-unal-green text-[18px]">verified</span>
            <span className="flex items-center gap-1.5 text-xs text-slate-700">
              <span className="font-semibold text-slate-600">{t('home.currentLevel')}</span>
              <span className="font-bold text-unal-navy bg-white px-2 py-0.5 rounded-full shadow-2xs border border-unal-green/20">{levelText}</span>
            </span>
          </div>

          {typeof tokens === 'number' && (
            <button
              type="button"
              onClick={() => navigate('/modelos')}
              className="flex items-center gap-1 sm:gap-1.5 px-2 sm:px-3 py-1.5 rounded-full bg-slate-100 hover:bg-slate-200 text-[10px] sm:text-xs text-slate-700 font-semibold transition-colors cursor-pointer"
            >
              <span className="material-symbols-outlined text-[16px] text-unal-navy">auto_awesome</span>
              <span>{t('home.tokensLabel')} {tokens.toLocaleString()}</span>
            </button>
          )}
                    <span className="h-10 w-10 sm:h-11 sm:w-11 flex-shrink-0 flex items-center justify-center p-0.5 rounded-lg bg-slate-50 border border-slate-200/70">
            <img alt="Escudo Universidad Nacional de Colombia" className="h-full w-full object-contain" src={Logou} />
          </span>
        </div>
        <div className="justify-self-end flex items-center gap-2 sm:gap-3">
          <LanguageSwitcher />
          <div className="hidden sm:flex flex-col items-end text-right">
            <span className="font-bold text-xs md:text-sm text-unal-navy leading-tight">{user?.name || user?.email}</span>
            <span className="text-[11px] text-slate-500 leading-tight">{subtitle}</span>
            <button type="button" onClick={handleLogout} className="mt-0.5 inline-flex items-center gap-1 text-[11px] font-semibold text-unal-maroon hover:text-unal-maroon-dark hover:underline transition-colors cursor-pointer">
              <span className="material-symbols-outlined text-[13px]">logout</span>
              <span>{t('common.logout')}</span>
            </button>
          </div>
          <button type="button" onClick={handleLogout} aria-label={t('common.logout')} className="w-9 h-9 rounded-full bg-unal-navy text-white flex items-center justify-center font-bold text-xs ring-2 ring-unal-green/40 shadow-xs cursor-pointer">
            {getInitials(user?.name, user?.email)}
          </button>
        </div>
      </header>

      <Outlet />

      <footer className="w-full bg-white border-t border-slate-200/90 px-4 sm:px-6 py-2.5 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-500 z-20">
        <div className="flex items-center gap-2">
          <span className="inline-block w-2 h-2 rounded-full bg-unal-green" />
          <span className="font-medium text-slate-700">{t('common.universityName')}</span>
          <span className="hidden md:inline text-slate-300">·</span>
          <span className="hidden md:inline text-slate-500">{t('common.footerSubtitle')}</span>
        </div>
        <div className="flex items-center gap-4 text-[11px] font-semibold text-slate-600">
          <a className="hover:text-unal-green transition-colors" href="#guide">{t('common.studentGuide')}</a>
          <span className="text-slate-300">|</span>
          <a className="hover:text-unal-green transition-colors" href="#help">{t('common.helpdesk')}</a>
          <span className="text-slate-300">|</span>
          <a className="hover:text-unal-green transition-colors" href="#terms">{t('common.terms')}</a>
        </div>
      </footer>
    </div>
  );
}
