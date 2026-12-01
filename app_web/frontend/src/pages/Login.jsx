import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import LanguageSwitcher from '../components/LanguageSwitcher';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';

function isValidUnalEmail(email) {
  const normalized = email.trim().toLowerCase();
  return normalized.endsWith('@unal.edu.co') && normalized.length > '@unal.edu.co'.length;
}

export default function Login() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const { t } = useI18n();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [infoMsg, setInfoMsg] = useState('');

  const emailIsValid = isValidUnalEmail(email);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorMsg('');
    setInfoMsg('');

    if (!emailIsValid) {
      setErrorMsg(t('login.emailInvalid'));
      return;
    }

    setSubmitting(true);
    try {
      const user = await login({ email, password, remember: rememberMe });
      navigate(user.needs_onboarding ? '/onboarding' : '/inicio', { replace: true });
    } catch (err) {
      setErrorMsg(err.message || t('login.invalidCredentials'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen w-full bg-background flex flex-col justify-center items-center px-6 py-8 relative overflow-hidden">
      <header className="w-full max-w-lg flex items-center justify-between mb-4 px-1">
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center justify-center w-7 h-7 rounded-full bg-surface-container text-primary font-headline-sm">
            <span className="material-symbols-outlined text-[16px]">public</span>
          </span>
          <span className="font-label-sm uppercase tracking-wider text-outline font-bold text-[10px] sm:text-[11px]">
            {t('common.portalTag')}
          </span>
        </div>
        <LanguageSwitcher />
      </header>

      <div className="w-full max-w-lg bg-surface-container-lowest rounded-2xl shadow-xl shadow-primary/5 p-6 sm:p-8 relative z-10 flex flex-col">
        <div className="flex items-center justify-center gap-2 mb-3">
          <span className="px-2.5 py-0.5 rounded-full bg-secondary-container text-on-secondary-container text-label-sm font-label-sm text-[10px]">
            {t('common.campuses')}
          </span>
        </div>

        <div className="flex flex-col items-center text-center mb-5">
          <div className="relative w-28 h-28 sm:w-32 sm:h-32 mb-1 flex items-center justify-center rounded-2xl overflow-hidden p-1">
            <img
              alt="Logotipo oficial de HALEUN"
              className="w-full h-full object-contain filter drop-shadow-sm transition-transform hover:scale-105 duration-300"
              src="https://lh3.googleusercontent.com/aida-public/AB6AXuBE1lsn4i7fjh8N-y2QMdr2_iLc1O03FNOz2AbEfKZ3TA8BvXdhlfJx7yhzDxDmQnqUBKuDoez3bVgwLccZ7d2iQX0EQpgmJ_DDV_TyULcCCHEi6Sj-lPDxHFDS5KuD6RVUxR7nM2oq_7wekjRxrGh4hnqJVBLuQPuaE12I55-rhOU7kBcD9otYBWp2pjMYKADV6ynDDXSrW6Sb_4bzBy92cszdv3i4tiXT6BOsQbm5-sGAuCcAiuQyVjzcN1rFXjW3wg"
            />
          </div>
          <div className="flex items-center gap-2 mt-1">
            <span className="inline-block w-2 h-2 rounded-full bg-secondary animate-pulse" />
            <span className="font-label-md text-label-md text-secondary font-bold tracking-wide uppercase">
              {t('common.systemTag')}
            </span>
          </div>
          <p className="mt-1.5 text-on-surface-variant font-body-sm text-body-sm text-[13px] max-w-sm">
            {t('login.subtitle')}
          </p>
        </div>

        <form className="space-y-3.5" id="haleun-login-form" onSubmit={handleSubmit}>
          <div>
            <label
              className="block font-label-md text-label-md text-primary mb-1"
              htmlFor="email-input"
            >
              {t('login.emailLabel')}
            </label>
            <div className="relative rounded-xl bg-surface-container-low transition-all focus-within:bg-surface-container-lowest focus-within:shadow-md">
              <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-primary">
                <span className="material-symbols-outlined text-[18px]">alternate_email</span>
              </div>
              <input
                className="block w-full pl-10 pr-10 py-2.5 bg-transparent text-on-surface font-body-sm text-[14px] placeholder:text-outline/70 focus:outline-none"
                id="email-input"
                name="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder={t('login.emailPlaceholder')}
                required
                type="email"
                autoComplete="email"
              />
              {emailIsValid && (
                <div className="absolute inset-y-0 right-0 pr-3.5 flex items-center pointer-events-none text-secondary">
                  <span className="material-symbols-outlined text-[18px]">check_circle</span>
                </div>
              )}
            </div>
            <p className="mt-1 font-label-sm text-[11px] text-outline pl-1">
              {t('login.emailHelper')}
            </p>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label
                className="block font-label-md text-label-md text-primary"
                htmlFor="password-input"
              >
                {t('login.passwordLabel')}
              </label>
              <button
                type="button"
                onClick={() => {
                  setErrorMsg('');
                  setInfoMsg(t('login.forgotPasswordInfo'));
                }}
                className="font-label-sm text-[12px] text-secondary hover:text-on-secondary-container transition-colors cursor-pointer"
              >
                {t('login.forgotPassword')}
              </button>
            </div>
            <div className="relative rounded-xl bg-surface-container-low transition-all focus-within:bg-surface-container-lowest focus-within:shadow-md">
              <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-primary">
                <span className="material-symbols-outlined text-[18px]">lock</span>
              </div>
              <input
                className="block w-full pl-10 pr-10 py-2.5 bg-transparent text-on-surface font-body-sm text-[14px] placeholder:text-outline/70 focus:outline-none"
                id="password-input"
                name="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••••"
                required
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
              />
              <button
                aria-label={t('login.togglePasswordAria')}
                className="absolute inset-y-0 right-0 pr-3.5 flex items-center text-outline hover:text-primary transition-colors cursor-pointer"
                onClick={() => setShowPassword((prev) => !prev)}
                type="button"
              >
                <span className="material-symbols-outlined text-[18px]">
                  {showPassword ? 'visibility_off' : 'visibility'}
                </span>
              </button>
            </div>
          </div>

          <div className="flex items-center justify-between pt-0.5">
            <label className="flex items-center gap-2 cursor-pointer select-none">
              <input
                className="w-4 h-4 rounded text-secondary bg-surface-container focus:ring-secondary accent-secondary cursor-pointer"
                id="remember-me"
                checked={rememberMe}
                onChange={(e) => setRememberMe(e.target.checked)}
                type="checkbox"
              />
              <span className="font-body-sm text-[13px] text-on-surface-variant">
                {t('login.rememberMe')}
              </span>
            </label>
            <div className="flex items-center gap-1 text-outline">
              <span className="material-symbols-outlined text-[15px]">verified_user</span>
              <span className="font-label-sm text-[11px]">{t('common.sslSecure')}</span>
            </div>
          </div>

          {errorMsg && (
            <div
              role="alert"
              className="p-2.5 rounded-xl bg-red-50 border border-red-200 text-error font-label-md text-[12px] flex items-center gap-2"
            >
              <span className="material-symbols-outlined text-[16px]">error</span>
              <span>{errorMsg}</span>
            </div>
          )}

          {infoMsg && (
            <div className="p-2.5 rounded-xl bg-secondary-container/40 text-on-secondary-container font-label-md text-[12px] flex items-center gap-2">
              <span className="material-symbols-outlined text-[16px]">info</span>
              <span>{infoMsg}</span>
            </div>
          )}

          <button
            className="w-full mt-1 py-3 px-6 rounded-xl bg-primary text-on-primary font-headline-sm text-[17px] tracking-wide shadow-md hover:bg-primary-container active:scale-[0.99] transition-all flex items-center justify-center gap-2 cursor-pointer group disabled:opacity-60 disabled:cursor-not-allowed"
            id="login-button"
            disabled={submitting}
            type="submit"
          >
            <span>{submitting ? t('login.submitting') : t('login.submit')}</span>
            <span className="material-symbols-outlined text-[18px] transition-transform group-hover:translate-x-1">
              arrow_forward
            </span>
          </button>
        </form>

        <div className="mt-6 pt-4 border-t-0 bg-surface-container-low/50 -mx-6 sm:-mx-8 -mb-6 sm:-mb-8 p-4 rounded-b-2xl text-center flex flex-col sm:flex-row items-center justify-between gap-2">
          <div className="text-left">
            <p className="font-label-sm text-label-sm font-semibold text-on-surface">
              {t('login.noAccount')}
            </p>
            <p className="font-body-sm text-[12px] text-outline">{t('login.registerHint')}</p>
          </div>
          <Link
            className="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-lg bg-surface-container text-primary hover:bg-primary-fixed hover:text-on-primary-fixed transition-colors font-label-sm text-label-sm font-bold"
            to="/registro"
          >
            <span>{t('login.registerCta')}</span>
            <span className="material-symbols-outlined text-[14px]">open_in_new</span>
          </Link>
        </div>
      </div>

      <footer className="w-full max-w-lg mt-4 flex flex-col sm:flex-row items-center justify-between gap-3 text-center sm:text-left px-1">
        <div className="flex items-center gap-2">
          <span className="px-2 py-0.5 rounded-md bg-surface-container text-primary font-label-sm text-[10px] font-bold">
            Inglés
          </span>
          <span className="px-2 py-0.5 rounded-md bg-surface-container text-secondary font-label-sm text-[10px] font-bold">
            Francés ({t('common.comingSoon')})
          </span>
        </div>
        <div className="flex items-center gap-3 text-outline font-label-sm text-[11px]">
          <a className="hover:text-primary transition-colors" href="#terms">
            {t('common.terms')}
          </a>
          <span>•</span>
          <a className="hover:text-primary transition-colors" href="#privacy">
            {t('common.privacy')}
          </a>
          <span>•</span>
          <a className="hover:text-primary transition-colors" href="#help">
            {t('common.helpdesk')}
          </a>
        </div>
      </footer>
    </div>
  );
}
