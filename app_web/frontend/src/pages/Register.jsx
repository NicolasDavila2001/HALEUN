import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import LanguageSwitcher from '../components/LanguageSwitcher';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';

function isValidUnalEmail(email) {
  const normalized = email.trim().toLowerCase();
  return normalized.endsWith('@unal.edu.co') && normalized.length > '@unal.edu.co'.length;
}

export default function Register() {
  const navigate = useNavigate();
  const { register } = useAuth();
  const { t } = useI18n();

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [program, setProgram] = useState('');
  const [password, setPassword] = useState('');
  const [passwordConfirm, setPasswordConfirm] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const emailIsValid = isValidUnalEmail(email);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorMsg('');

    if (!emailIsValid) {
      setErrorMsg(t('login.emailInvalid'));
      return;
    }

    if (password !== passwordConfirm) {
      setErrorMsg(t('register.passwordMismatch'));
      return;
    }

    setSubmitting(true);
    try {
      await register({
        name,
        email,
        program,
        password,
        password_confirm: passwordConfirm,
      });
      navigate('/onboarding', { replace: true });
    } catch (err) {
      setErrorMsg(err.message || 'No fue posible completar el registro.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen w-full bg-background flex flex-col justify-center items-center px-6 py-8 relative overflow-hidden">
      <header className="w-full max-w-lg flex items-center justify-between mb-4 px-1">
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center justify-center w-7 h-7 rounded-full bg-surface-container text-primary">
            <span className="material-symbols-outlined text-[16px]">school</span>
          </span>
          <span className="font-label-sm uppercase tracking-wider text-outline font-bold text-[10px] sm:text-[11px]">
            {t('common.portalTag')}
          </span>
        </div>
        <LanguageSwitcher />
      </header>

      <div className="w-full max-w-lg bg-surface-container-lowest rounded-2xl shadow-xl shadow-primary/5 p-6 sm:p-8 relative z-10 flex flex-col">
        <div className="text-center mb-5">
          <span className="inline-block px-2.5 py-0.5 rounded-full bg-secondary-container text-on-secondary-container text-[10px] font-bold mb-2">
            {t('common.systemTag')}
          </span>
          <h1 className="font-display font-bold text-2xl text-unal-navy">
            {t('register.title')}
          </h1>
          <p className="mt-1 text-on-surface-variant text-[13px]">{t('register.subtitle')}</p>
        </div>

        <form className="space-y-3.5" onSubmit={handleSubmit}>
          <div>
            <label className="block font-label-md text-primary mb-1" htmlFor="reg-name">
              {t('register.nameLabel')}
            </label>
            <input
              id="reg-name"
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={t('register.namePlaceholder')}
              className="block w-full px-3.5 py-2.5 rounded-xl bg-surface-container-low text-on-surface text-[14px] focus:bg-surface-container-lowest focus:outline-none focus:ring-2 focus:ring-primary/20"
            />
          </div>

          <div>
            <label className="block font-label-md text-primary mb-1" htmlFor="reg-email">
              {t('register.emailLabel')}
            </label>
            <div className="relative rounded-xl bg-surface-container-low">
              <input
                id="reg-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder={t('register.emailPlaceholder')}
                className="block w-full px-3.5 pr-10 py-2.5 bg-transparent text-on-surface text-[14px] focus:outline-none"
                autoComplete="email"
              />
              {emailIsValid && (
                <div className="absolute inset-y-0 right-0 pr-3.5 flex items-center pointer-events-none text-secondary">
                  <span className="material-symbols-outlined text-[18px]">check_circle</span>
                </div>
              )}
            </div>
          </div>

          <div>
            <label className="block font-label-md text-primary mb-1" htmlFor="reg-program">
              {t('register.programLabel')}
            </label>
            <input
              id="reg-program"
              type="text"
              required
              value={program}
              onChange={(e) => setProgram(e.target.value)}
              placeholder={t('register.programPlaceholder')}
              className="block w-full px-3.5 py-2.5 rounded-xl bg-surface-container-low text-on-surface text-[14px] focus:bg-surface-container-lowest focus:outline-none focus:ring-2 focus:ring-primary/20"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block font-label-md text-primary mb-1" htmlFor="reg-password">
                {t('register.passwordLabel')}
              </label>
              <div className="relative rounded-xl bg-surface-container-low">
                <input
                  id="reg-password"
                  type={showPassword ? 'text' : 'password'}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="block w-full px-3.5 pr-10 py-2.5 bg-transparent text-on-surface text-[14px] focus:outline-none"
                  autoComplete="new-password"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  className="absolute inset-y-0 right-0 pr-3 flex items-center text-outline hover:text-primary cursor-pointer"
                >
                  <span className="material-symbols-outlined text-[18px]">
                    {showPassword ? 'visibility_off' : 'visibility'}
                  </span>
                </button>
              </div>
            </div>

            <div>
              <label className="block font-label-md text-primary mb-1" htmlFor="reg-confirm">
                {t('register.passwordConfirmLabel')}
              </label>
              <input
                id="reg-confirm"
                type={showPassword ? 'text' : 'password'}
                required
                value={passwordConfirm}
                onChange={(e) => setPasswordConfirm(e.target.value)}
                placeholder="••••••••••••"
                className="block w-full px-3.5 py-2.5 rounded-xl bg-surface-container-low text-on-surface text-[14px] focus:bg-surface-container-lowest focus:outline-none focus:ring-2 focus:ring-primary/20"
                autoComplete="new-password"
              />
            </div>
          </div>

          {errorMsg && (
            <div
              role="alert"
              className="p-2.5 rounded-xl bg-red-50 border border-red-200 text-error text-[12px] flex items-center gap-2"
            >
              <span className="material-symbols-outlined text-[16px]">error</span>
              <span>{errorMsg}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-3 px-6 rounded-xl bg-primary text-on-primary font-headline-sm text-[16px] shadow-md hover:bg-primary-container transition-all flex items-center justify-center gap-2 cursor-pointer disabled:opacity-60"
          >
            <span>{submitting ? t('register.submitting') : t('register.submit')}</span>
            <span className="material-symbols-outlined text-[18px]">person_add</span>
          </button>
        </form>

        <div className="mt-6 pt-4 bg-surface-container-low/50 -mx-6 sm:-mx-8 -mb-6 sm:-mb-8 p-4 rounded-b-2xl flex items-center justify-between gap-2">
          <span className="text-[13px] text-on-surface-variant">{t('register.hasAccount')}</span>
          <Link
            to="/"
            className="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-lg bg-surface-container text-primary hover:bg-primary-fixed font-bold text-[12px]"
          >
            <span>{t('register.loginCta')}</span>
            <span className="material-symbols-outlined text-[14px]">login</span>
          </Link>
        </div>
      </div>
    </div>
  );
}
