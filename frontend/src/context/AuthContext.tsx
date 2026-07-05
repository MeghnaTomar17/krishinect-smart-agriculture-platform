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
  }) => Promise<UserRole>;
  registerBuyer: (payload: {
    email: string;
    password: string;
    display_name: string;
    organization?: string;
    phone?: string;
  }) => Promise<UserRole>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: React.PropsWithChildren): React.ReactElement {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const token = authService.getStoredToken();
    if (!token) {
      setUser(null);
      return;
    }
    const me = await authService.getMe();
    setUser(me);
  }, []);

  useEffect(() => {
    const bootstrap = async () => {
      try {
        await refreshUser();
      } catch {
        authService.logout();
        setUser(null);
      } finally {
        setIsLoading(false);
      }
    };
    void bootstrap();
  }, [refreshUser]);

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
      const tokenResponse = await authService.registerFarmer(payload);
      const me = await authService.getMe();
      setUser(me);
      return tokenResponse.role;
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
      const tokenResponse = await authService.registerBuyer(payload);
      const me = await authService.getMe();
      setUser(me);
      return tokenResponse.role;
    },
    [],
  );

  const logout = useCallback(() => {
    authService.logout();
    setUser(null);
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
      refreshUser,
    }),
    [user, isLoading, login, registerFarmer, registerBuyer, logout, refreshUser],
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
