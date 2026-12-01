import { useNavigate } from 'react-router-dom';
import nachoHome from '../assets/Nacho_Home.png';
import LanguageSwitcher from '../components/LanguageSwitcher';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';

function getInitials(name, email) {
  const source = (name || email || 'HU').trim();
  const parts = source.split(/\s+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  }
  return source.slice(0, 2).toUpperCase();
}

export default function Home() {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { t } = useI18n();

  const levelInfo = user?.learner?.level;
  const levelText = levelInfo
    ? `${levelInfo.code} ${levelInfo.name}`
    : user?.role === 'administrator'
      ? t('home.adminBadge')
      : t('home.noLevel');
  const subtitle =
    user?.learner?.program || user?.administrator?.department || t('common.universityName');
  const availableTokens = user?.learner?.available_tokens;

  const handleLogout = async () => {
    await logout();
    navigate('/', { replace: true });
  };

  return (
    <div className="min-h-screen w-full bg-background flex flex-col justify-between relative overflow-hidden">
      <header className="w-full bg-white border-b border-slate-200/80 px-4 sm:px-6 py-2.5 flex items-center justify-between shadow-sm z-20 gap-3">
        <div className="flex items-center gap-3">
          <div className="h-11 w-11 flex-shrink-0 flex items-center justify-center p-0.5 rounded-lg bg-slate-50 border border-slate-200/70">
            <img
              alt="Escudo Universidad Nacional de Colombia"
              className="h-full w-full object-contain"
              src="https://lh3.googleusercontent.com/aida-public/AB6AXuBoOtDMlWpTpgGFOEAH6_g7EsiymDrKlsnwpukBI429tWoPMWG0EsfVqs4nBi1Lng5md8kKdKiNmHIeUQ-trmYqYSl-LW7deNAiBJaJBOnZ4V4iyAwW5Dg8jThWhYXHtRbMSA43qIL9k3ixhe9yL_07ytjyGTdcy72y_Mw0alheGXuC_L3MaR6p1LSloD4fz-V1UEBn8iSryC0GV421nd_9ffeJ9jwY_fwobi0OzjQcuy6xPv4d9vcesXJ2Dw2YRsoFDQ"
            />
          </div>
          <div className="h-7 w-[1px] bg-slate-200" />
          <div className="flex items-center gap-2">
            <div className="flex flex-col">
              <div className="flex items-center gap-1.5">
                <span className="font-display font-bold text-lg text-unal-navy tracking-tight leading-none">
                  HALEUN
                </span>
                <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-unal-green text-white tracking-wider uppercase leading-none">
                  UNAL
                </span>
              </div>
              <span className="text-[11px] font-medium text-slate-500 leading-tight">
                {t('common.universitySubtitle')}
              </span>
            </div>
          </div>
        </div>

        <div className="hidden md:flex items-center gap-2">
          <div className="flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-unal-green-light border border-unal-green/30 shadow-xs">
            <span className="material-symbols-outlined text-unal-green text-[18px]">verified</span>
            <div className="flex items-center gap-1.5 text-xs text-slate-700">
              <span className="font-semibold text-slate-600">{t('home.currentLevel')}</span>
              <span className="font-bold text-unal-navy bg-white px-2 py-0.5 rounded-full shadow-2xs border border-unal-green/20">
                {levelText}
              </span>
            </div>
          </div>
          {typeof availableTokens === 'number' && (
            <button
              type="button"
              onClick={() => navigate('/modelos')}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-slate-100 hover:bg-slate-200 text-xs text-slate-700 font-semibold transition-colors cursor-pointer"
            >
              <span className="material-symbols-outlined text-[16px] text-unal-navy">
                auto_awesome
              </span>
              <span>
                {t('home.tokensLabel')} {availableTokens.toLocaleString()}
              </span>
            </button>
          )}
        </div>

        <div className="flex items-center gap-3">
          <LanguageSwitcher />
          <div className="flex flex-col items-end text-right">
            <span className="font-bold text-xs md:text-sm text-unal-navy leading-tight">
              {user?.name || user?.email}
            </span>
            <span className="text-[11px] text-slate-500 leading-tight">{subtitle}</span>
            <button
              className="mt-0.5 inline-flex items-center gap-1 text-[11px] font-semibold text-unal-maroon hover:text-unal-maroon-dark hover:underline transition-colors cursor-pointer group"
              type="button"
              onClick={handleLogout}
            >
              <span className="material-symbols-outlined text-[13px] group-hover:-translate-x-0.5 transition-transform">
                logout
              </span>
              <span>{t('common.logout')}</span>
            </button>
          </div>
          <div className="w-9 h-9 rounded-full bg-unal-navy text-white flex items-center justify-center font-bold text-xs ring-2 ring-unal-green/40 shadow-xs">
            {getInitials(user?.name, user?.email)}
          </div>
        </div>
      </header>

      <main className="flex-1 bg-gradient-to-b from-[#f8fafc] via-[#f0f7ea]/35 to-[#f8fafc] px-4 sm:px-8 py-6 flex flex-col items-center justify-between relative overflow-hidden">
        <div className="absolute -top-16 -left-16 w-64 h-64 rounded-full bg-unal-green/5 blur-3xl pointer-events-none" />
        <div className="absolute top-1/3 -right-20 w-80 h-80 rounded-full bg-unal-navy/5 blur-3xl pointer-events-none" />

        <div className="text-center max-w-xl mx-auto z-10 pt-1">
          <h1 className="font-display font-bold text-2xl sm:text-3xl md:text-[32px] text-unal-navy tracking-tight leading-tight">
            {t('home.greetingPrefix')} <span className="text-unal-green inline-block">HALEUN</span>!
          </h1>
          <p className="font-sans text-xs sm:text-sm md:text-base text-slate-600 font-medium mt-0.5">
            {t('home.question')}
          </p>
        </div>

        <div className="w-full max-w-[880px] grid grid-cols-1 sm:grid-cols-3 gap-4 md:gap-5 my-4 z-10">
          <button
            className="group relative bg-white hover:bg-slate-50/80 rounded-xl p-5 border-2 border-transparent hover:border-unal-green/50 shadow-sm hover:shadow-md transition-all duration-200 flex flex-col items-center justify-center text-center cursor-pointer"
            type="button"
            onClick={() => navigate('/lecciones')}
          >
            <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-unal-green to-emerald-500 rounded-t-xl" />
            <div className="w-13 h-13 rounded-xl bg-unal-green/15 text-unal-green flex items-center justify-center mb-3 group-hover:scale-105 group-hover:bg-unal-green group-hover:text-white transition-all shadow-inner">
              <span className="material-symbols-outlined text-[28px]">menu_book</span>
            </div>
            <h2 className="font-display font-bold text-base sm:text-lg text-unal-navy group-hover:text-unal-green-dark transition-colors">
              {t('home.lessonsTitle')}
            </h2>
            <p className="mt-1 text-xs text-slate-500">{t('home.lessonsDesc')}</p>
          </button>

          <button
            className="group relative bg-white hover:bg-slate-50/80 rounded-xl p-5 border-2 border-transparent hover:border-unal-navy/40 shadow-sm hover:shadow-md transition-all duration-200 flex flex-col items-center justify-center text-center cursor-pointer"
            type="button"
            onClick={() => navigate('/conversacion')}
          >
            <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-unal-navy to-sky-500 rounded-t-xl" />
            <div className="w-13 h-13 rounded-xl bg-unal-navy/10 text-unal-navy flex items-center justify-center mb-3 group-hover:scale-105 group-hover:bg-unal-navy group-hover:text-white transition-all shadow-inner">
              <span className="material-symbols-outlined text-[28px]">mic</span>
            </div>
            <h2 className="font-display font-bold text-base sm:text-lg text-unal-navy group-hover:text-blue-700 transition-colors">
              {t('home.conversationTitle')}
            </h2>
            <p className="mt-1 text-xs text-slate-500">{t('home.conversationDesc')}</p>
          </button>

          <button
            className="group relative bg-white hover:bg-slate-50/80 rounded-xl p-5 border-2 border-transparent hover:border-unal-maroon/40 shadow-sm hover:shadow-md transition-all duration-200 flex flex-col items-center justify-center text-center cursor-pointer"
            type="button"
            onClick={() => navigate('/examen')}
          >
            <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-unal-maroon to-amber-500 rounded-t-xl" />
            <div className="w-13 h-13 rounded-xl bg-unal-maroon/10 text-unal-maroon flex items-center justify-center mb-3 group-hover:scale-105 group-hover:bg-unal-maroon group-hover:text-white transition-all shadow-inner">
              <span className="material-symbols-outlined text-[28px]">emoji_events</span>
            </div>
            <h2 className="font-display font-bold text-base sm:text-lg text-unal-navy group-hover:text-unal-maroon transition-colors">
              {t('home.examTitle')}
            </h2>
            <p className="mt-1 text-xs text-slate-500">{t('home.examDesc')}</p>
          </button>
        </div>

        <div className="w-full flex flex-col items-center justify-center relative mt-1">
          <div className="absolute w-44 h-44 rounded-full bg-unal-green/20 blur-2xl -z-10" />
          <div className="h-44 sm:h-52 md:h-56 select-none flex items-center justify-center">
            <img
              alt="Búho Mascota Universidad Nacional con alas levantadas señalando las opciones"
              className="h-full w-auto object-contain [mix-blend-mode:multiply] drop-shadow-md hover:scale-105 transition-transform duration-300"
              src={nachoHome}
            />
          </div>
        </div>
      </main>

      <footer className="w-full bg-white border-t border-slate-200/90 px-4 sm:px-6 py-2.5 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-500 z-20">
        <div className="flex items-center gap-2">
          <span className="inline-block w-2 h-2 rounded-full bg-unal-green" />
          <span className="font-medium text-slate-700">{t('common.universityName')}</span>
          <span className="hidden md:inline text-slate-300">·</span>
          <span className="hidden md:inline text-slate-500">{t('common.footerSubtitle')}</span>
        </div>
        <div className="flex items-center gap-4 text-[11px] font-semibold text-slate-600">
          <a className="hover:text-unal-green transition-colors" href="#guide">
            {t('common.studentGuide')}
          </a>
          <span className="text-slate-300">|</span>
          <a className="hover:text-unal-green transition-colors" href="#help">
            {t('common.helpdesk')}
          </a>
          <span className="text-slate-300">|</span>
          <a className="hover:text-unal-green transition-colors" href="#terms">
            {t('common.terms')}
          </a>
        </div>
      </footer>
    </div>
  );
}
