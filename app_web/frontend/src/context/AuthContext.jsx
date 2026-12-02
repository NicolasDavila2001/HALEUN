import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import {
  clearStoredTokens,
  getMeApi,
  getStoredTokens,
  loginApi,
  logoutApi,
  registerApi,
  setStoredTokens,
  startLowestLevelApi,
} from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const refreshProfile = useCallback(async () => {
    const { access, refresh } = getStoredTokens();
    if (!access && !refresh) {
      setUser(null);
      return null;
    }
    try {
      const profile = await getMeApi();
      setUser(profile);
      return profile;
    } catch {
      clearStoredTokens();
      setUser(null);
      return null;
    }
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      await refreshProfile();
      if (active) {
        setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [refreshProfile]);

  const login = useCallback(async ({ email, password, remember = true }) => {
    const data = await loginApi({ email, password });
    setStoredTokens({
      access: data.access,
      refresh: data.refresh,
      remember,
    });
    setUser(data.user);
    return data.user;
  }, []);

  const register = useCallback(async ({ name, email, program, password, password_confirm }) => {
    const data = await registerApi({ name, email, program, password, password_confirm });
    setStoredTokens({
      access: data.access,
      refresh: data.refresh,
      remember: true,
    });
    setUser(data.user);
    return data.user;
  }, []);

  const logout = useCallback(async () => {
    const { refresh } = getStoredTokens();
    try {
      if (refresh) {
        await logoutApi(refresh);
      }
    } catch {
      // Clear local session regardless of server/network token state.
    } finally {
      clearStoredTokens();
      setUser(null);
    }
  }, []);

  const startLowestLevel = useCallback(async (languageCode = 'en') => {
    const updatedUser = await startLowestLevelApi(languageCode);
    setUser(updatedUser);
    return updatedUser;
  }, []);

  const value = {
    user,
    loading,
    isAuthenticated: Boolean(user),
    login,
    register,
    logout,
    refreshProfile,
    startLowestLevel,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
