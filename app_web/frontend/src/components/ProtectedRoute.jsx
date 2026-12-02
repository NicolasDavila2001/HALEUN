import { Navigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useI18n } from '../context/I18nContext';

function FullScreenLoader() {
  const { t } = useI18n();
  return (
    <div className="min-h-screen w-full bg-background flex flex-col items-center justify-center gap-3 text-primary">
      <div className="w-9 h-9 rounded-full border-4 border-primary/20 border-t-primary animate-spin" />
      <p className="text-sm font-medium text-on-surface-variant">{t('common.loading')}</p>
    </div>
  );
}

export function ProtectedRoute({ children, allowedRoles, requireOnboarded = true }) {
  const { user, loading, isAuthenticated } = useAuth();

  if (loading) {
    return <FullScreenLoader />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to="/inicio" replace />;
  }

  if (requireOnboarded && user.needs_onboarding) {
    return <Navigate to="/onboarding" replace />;
  }

  return children;
}

export function GuestOnlyRoute({ children }) {
  const { user, loading, isAuthenticated } = useAuth();

  if (loading) {
    return <FullScreenLoader />;
  }

  if (isAuthenticated) {
    return <Navigate to={user.needs_onboarding ? '/onboarding' : '/inicio'} replace />;
  }

  return children;
}
