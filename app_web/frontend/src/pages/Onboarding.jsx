import { useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';
import NachoO from '../assets/Nacho_onb.png';

export default function Onboarding() {
  const navigate = useNavigate();
  const { user, startLowestLevel } = useAuth();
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

  return (
    <div className="relative flex-1 w-full min-w-0 bg-background">
      <img
        src={NachoO}
        alt="Nacho asomándose desde detrás del encabezado"
        className="pointer-events-none absolute -top-8 left-1/2 z-0 h-44 w-auto -translate-x-1/2 object-contain sm:h-48"
      />

      <main className="relative z-10 mx-auto flex min-h-full w-full max-w-5xl flex-col items-center px-4 pb-5 pt-36 sm:px-6 sm:pb-6 sm:pt-40">
        <div className="relative z-10 flex w-full flex-col items-center">
          <span className="mb-2 rounded-full border border-unal-green/30 bg-unal-green-light px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-unal-green-dark">
            {t('onboarding.badge')}
          </span>
          <h1 className="text-center font-display text-xl font-bold text-unal-navy sm:text-2xl">
            {t('onboarding.title', { name: user?.name || '' })}
          </h1>
          <p className="mt-1.5 max-w-xl text-center text-xs text-slate-600 sm:text-sm">
            {t('onboarding.subtitle')}
          </p>

          {errorMsg && (
            <div role="alert" className="mt-3 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-2.5 text-xs text-error">
              <span className="material-symbols-outlined text-[16px]">error</span>
              <span>{errorMsg}</span>
            </div>
          )}

          <div className="mt-4 grid w-full grid-cols-1 gap-4 sm:mt-5 md:grid-cols-2 md:gap-5">
            <section className="flex flex-col justify-between rounded-2xl border border-slate-200/80 bg-white p-4 shadow-md sm:p-5">
              <div>
                <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-unal-green/15 text-unal-green">
                  <span className="material-symbols-outlined text-[24px]">stairs</span>
                </div>
                <h2 className="font-display text-lg font-bold text-unal-navy sm:text-xl">
                  {t('onboarding.lowestTitle')}
                </h2>
                <p className="mt-1.5 text-xs text-slate-600 sm:text-sm">{t('onboarding.lowestDescription')}</p>
              </div>
              <button
                type="button"
                disabled={loadingLowest}
                onClick={handleStartLowest}
                className="mt-4 flex w-full cursor-pointer items-center justify-center gap-2 rounded-xl bg-unal-green px-4 py-2.5 text-sm font-bold text-white shadow-sm transition-all hover:bg-unal-green-dark disabled:opacity-60"
              >
                <span>{loadingLowest ? t('onboarding.lowestLoading') : t('onboarding.lowestCta')}</span>
                <span className="material-symbols-outlined text-[18px]">arrow_forward</span>
              </button>
            </section>

            <section className="flex flex-col justify-between rounded-2xl border border-slate-200/80 bg-white p-4 shadow-md sm:p-5">
              <div>
                <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-unal-navy/10 text-unal-navy">
                  <span className="material-symbols-outlined text-[24px]">quiz</span>
                </div>
                <h2 className="font-display text-lg font-bold text-unal-navy sm:text-xl">
                  {t('onboarding.diagnosticTitle')}
                </h2>
                <p className="mt-1.5 text-xs text-slate-600 sm:text-sm">{t('onboarding.diagnosticDescription')}</p>
                <p className="mt-2 rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-[11px] text-amber-700 sm:text-xs">
                  {t('onboarding.diagnosticNote')}
                </p>
              </div>
              <button
                type="button"
                onClick={() => navigate('/examen?type=diagnostic')}
                className="mt-4 flex w-full cursor-pointer items-center justify-center gap-2 rounded-xl bg-unal-navy px-4 py-2.5 text-sm font-bold text-white shadow-sm transition-all hover:bg-unal-navy-dark"
              >
                <span>{t('onboarding.diagnosticCta')}</span>
                <span className="material-symbols-outlined text-[18px]">emoji_events</span>
              </button>
            </section>
          </div>
        </div>
      </main>
    </div>
  );
}
