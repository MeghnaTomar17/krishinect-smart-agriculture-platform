import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { authService } from '../services/authService';
import type { User, UserRole } from '../types/user';

interface AuthContextValue {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<UserRole>;
  registerFarmer: (payload: {
    email: string;
    password: string;
    display_name: string;
    phone?: string;
    district?: string;
    state?: string;
  }) => Promise<void>;
  registerBuyer: (payload: {
    email: string;
    password: string;
    display_name: string;
    organization?: string;
    phone?: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
  logoutAll: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: React.PropsWithChildren): React.ReactElement {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    if (!authService.getStoredToken()) await authService.restoreSession();
    const me = await authService.getMe();
    setUser(me);
  }, []);

  useEffect(() => {
    const onSessionExpired = () => setUser(null);
    window.addEventListener('krishinect:session-expired', onSessionExpired);
    return () => window.removeEventListener('krishinect:session-expired', onSessionExpired);
  }, []);

  useEffect(() => {
    let active = true;
    const bootstrap = async () => {
      try {
        if (!authService.getStoredToken()) await authService.restoreSession();
        // Ignore the discarded StrictMode effect without cancelling the shared rotation.
        if (!active) return;
        const me = await authService.getMe();
        if (active) setUser(me);
      } catch {
        if (active) {
          authService.clearToken();
          setUser(null);
        }
      } finally {
        if (active) setIsLoading(false);
      }
    };
    void bootstrap();
    return () => { active = false; };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const tokenResponse = await authService.login(email, password);
    const me = await authService.getMe();
    setUser(me);
    return tokenResponse.role;
  }, []);

  const registerFarmer = useCallback(
    async (payload: {
      email: string;
      password: string;
      display_name: string;
      phone?: string;
      district?: string;
      state?: string;
    }) => {
      await authService.registerFarmer(payload);
      setUser(null);
    },
    [],
  );

  const registerBuyer = useCallback(
    async (payload: {
      email: string;
      password: string;
      display_name: string;
      organization?: string;
      phone?: string;
    }) => {
      await authService.registerBuyer(payload);
      setUser(null);
    },
    [],
  );

  const logout = useCallback(async () => {
    try {
      await authService.logout();
    } finally {
      setUser(null);
    }
  }, []);

  const logoutAll = useCallback(async () => {
    try {
      await authService.logoutAll();
    } finally {
      setUser(null);
    }
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isAuthenticated: user !== null,
      isLoading,
      login,
      registerFarmer,
      registerBuyer,
      logout,
      logoutAll,
      refreshUser,
    }),
    [user, isLoading, login, registerFarmer, registerBuyer, logout, logoutAll, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
}
