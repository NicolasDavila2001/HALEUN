import { useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import LanguageSwitcher from '../components/LanguageSwitcher';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';

export default function Onboarding() {
  const navigate = useNavigate();
  const { user, startLowestLevel, logout } = useAuth();
  const { t } = useI18n();

  const [loadingLowest, setLoadingLowest] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  if (user && !user.needs_onboarding) {
    return <Navigate to="/inicio" replace />;
  }

  const handleStartLowest = async () => {
    setErrorMsg('');
    setLoadingLowest(true);
    try {
      await startLowestLevel('en');
      navigate('/inicio', { replace: true });
    } catch (err) {
      setErrorMsg(err.message || 'No fue posible asignar el nivel inicial.');
    } finally {
      setLoadingLowest(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/', { replace: true });
  };

  return (
    <div className="min-h-screen w-full bg-background flex flex-col justify-between">
      <header className="w-full bg-white border-b border-slate-200/80 px-4 sm:px-6 py-3 flex items-center justify-between shadow-sm">
        <div className="flex items-center gap-2">
          <span className="font-display font-bold text-lg text-unal-navy">HALEUN</span>
          <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-unal-green text-white uppercase">
            UNAL
          </span>
        </div>
        <div className="flex items-center gap-3">
          <LanguageSwitcher />
          <button
            type="button"
            onClick={handleLogout}
            className="inline-flex items-center gap-1 text-xs font-semibold text-unal-maroon hover:underline cursor-pointer"
          >
            <span className="material-symbols-outlined text-[15px]">logout</span>
            <span>{t('common.logout')}</span>
          </button>
        </div>
      </header>

      <main className="flex-1 flex flex-col items-center justify-center px-6 py-10 max-w-4xl mx-auto w-full">
        <span className="px-3 py-1 rounded-full bg-unal-green-light border border-unal-green/30 text-unal-green-dark text-xs font-bold uppercase tracking-wider mb-3">
          {t('onboarding.badge')}
        </span>
        <h1 className="font-display font-bold text-2xl sm:text-3xl text-unal-navy text-center">
          {t('onboarding.title', { name: user?.name || '' })}
        </h1>
        <p className="mt-2 text-slate-600 text-sm sm:text-base text-center max-w-xl">
          {t('onboarding.subtitle')}
        </p>

        {errorMsg && (
          <div
            role="alert"
            className="mt-4 p-3 rounded-xl bg-red-50 border border-red-200 text-error text-xs flex items-center gap-2"
          >
            <span className="material-symbols-outlined text-[16px]">error</span>
            <span>{errorMsg}</span>
          </div>
        )}

        <div className="w-full grid grid-cols-1 md:grid-cols-2 gap-6 mt-8">
          <div className="bg-white rounded-2xl p-6 shadow-md border border-slate-200/80 flex flex-col justify-between">
            <div>
              <div className="w-12 h-12 rounded-xl bg-unal-green/15 text-unal-green flex items-center justify-center mb-4">
                <span className="material-symbols-outlined text-[28px]">stairs</span>
              </div>
              <h2 className="font-display font-bold text-xl text-unal-navy">
                {t('onboarding.lowestTitle')}
              </h2>
              <p className="mt-2 text-sm text-slate-600">{t('onboarding.lowestDescription')}</p>
            </div>
            <button
              type="button"
              disabled={loadingLowest}
              onClick={handleStartLowest}
              className="mt-6 w-full py-3 px-5 rounded-xl bg-unal-green hover:bg-unal-green-dark text-white font-bold text-sm shadow-sm transition-all flex items-center justify-center gap-2 cursor-pointer disabled:opacity-60"
            >
              <span>{loadingLowest ? t('onboarding.lowestLoading') : t('onboarding.lowestCta')}</span>
              <span className="material-symbols-outlined text-[18px]">arrow_forward</span>
            </button>
          </div>

          <div className="bg-white rounded-2xl p-6 shadow-md border border-slate-200/80 flex flex-col justify-between">
            <div>
              <div className="w-12 h-12 rounded-xl bg-unal-navy/10 text-unal-navy flex items-center justify-center mb-4">
                <span className="material-symbols-outlined text-[28px]">quiz</span>
              </div>
              <h2 className="font-display font-bold text-xl text-unal-navy">
                {t('onboarding.diagnosticTitle')}
              </h2>
              <p className="mt-2 text-sm text-slate-600">{t('onboarding.diagnosticDescription')}</p>
              <p className="mt-2 text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-2.5 py-1.5">
                {t('onboarding.diagnosticNote')}
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate('/examen')}
              className="mt-6 w-full py-3 px-5 rounded-xl bg-unal-navy hover:bg-unal-navy-dark text-white font-bold text-sm shadow-sm transition-all flex items-center justify-center gap-2 cursor-pointer"
            >
              <span>{t('onboarding.diagnosticCta')}</span>
              <span className="material-symbols-outlined text-[18px]">emoji_events</span>
            </button>
          </div>
        </div>
      </main>
    </div>
  );
}
