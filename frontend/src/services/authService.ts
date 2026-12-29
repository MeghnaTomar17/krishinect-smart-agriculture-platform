import { api, getAuthToken, refreshSession, setAuthToken, waitForSessionRefresh } from './api';
import type { User, UserRole } from '../types/user';

export interface TokenResponse {
  access_token: string;
  token_type: string;
  role: UserRole;
}

export interface GoogleStatus {
  enabled: boolean;
  linked?: boolean | null;
  has_password?: boolean | null;
}

export interface GoogleOnboardingProfile {
  display_name: string;
  email: string;
}

export type GoogleOnboardingPayload = {
  role: 'farmer' | 'buyer';
  display_name: string;
  phone?: string;
  district?: string;
  state?: string;
  organization?: string;
};

export interface AuthSession {
  id: string;
  created_at: string;
  last_used_at: string;
  expires_at: string;
  is_current: boolean;
}

export interface FarmerRegisterPayload {
  email: string;
  password: string;
  display_name: string;
  phone?: string;
  district?: string;
  state?: string;
}

export interface BuyerRegisterPayload {
  email: string;
  password: string;
  display_name: string;
  organization?: string;
  phone?: string;
}

export interface FarmerProfile {
  id: string;
  user_id: string;
  display_name: string;
  phone: string | null;
  district: string | null;
  state: string | null;
  created_at: string;
}

export interface BuyerProfile {
  id: string;
  user_id: string;
  display_name: string;
  organization: string | null;
  phone: string | null;
  created_at: string;
}

export interface FarmerStats {
  listings_count: number;
  active_listings_count: number;
}

function csrfHeaders(): Record<string, string> {
  const cookie = document.cookie.split('; ').find((item) => item.startsWith('krishinect_csrf='))
    ?? document.cookie.split('; ').find((item) => item.startsWith('__Host-krishinect_csrf='));
  const token = cookie ? decodeURIComponent(cookie.slice(cookie.indexOf('=') + 1)) : '';
  return token ? { 'X-CSRF-Token': token } : {};
}

function persistToken(token: string): void {
  setAuthToken(token);
}

export const authService = {
  getStoredToken(): string | null {
    return getAuthToken();
  },

  clearToken(): void {
    setAuthToken(null);
  },

  async restoreSession(): Promise<void> {
    await refreshSession();
  },

  async login(email: string, password: string): Promise<TokenResponse> {
    await waitForSessionRefresh();
    const { data } = await api.post<TokenResponse>('/api/v1/auth/login', { email, password });
    persistToken(data.access_token);
    return data;
  },

  async googleStatus(): Promise<GoogleStatus> {
    const { data } = await api.get<GoogleStatus>('/api/v1/auth/google/status');
    return data;
  },

  async startGoogle(): Promise<string> {
    await waitForSessionRefresh();
    const { data } = await api.post<{ authorization_url: string }>('/api/v1/auth/google/start');
    return data.authorization_url;
  },

  async googleOnboarding(): Promise<GoogleOnboardingProfile> {
    const { data } = await api.get<GoogleOnboardingProfile>('/api/v1/auth/google/onboarding');
    return data;
  },

  async completeGoogleOnboarding(payload: GoogleOnboardingPayload): Promise<TokenResponse> {
    await waitForSessionRefresh();
    const { data } = await api.post<TokenResponse>('/api/v1/auth/google/onboarding', payload);
    persistToken(data.access_token);
    return data;
  },

  async startGoogleLink(current_password: string): Promise<string> {
    await waitForSessionRefresh();
    const { data } = await api.post<{ authorization_url: string }>('/api/v1/auth/google/link/start', { current_password });
    return data.authorization_url;
  },

  async registerFarmer(payload: FarmerRegisterPayload): Promise<void> {
    await api.post('/api/v1/auth/register/farmer', payload);
    this.clearToken();
  },

  async registerBuyer(payload: BuyerRegisterPayload): Promise<void> {
    await api.post('/api/v1/auth/register/buyer', payload);
    this.clearToken();
  },

  async getMe(): Promise<User> {
    const { data } = await api.get<User>('/api/v1/users/me');
    return data;
  },

  async logout(): Promise<void> {
    try {
      await waitForSessionRefresh();
      await api.post('/api/v1/auth/logout', {}, { headers: csrfHeaders() });
    } finally {
      this.clearToken();
    }
  },

  async logoutAll(): Promise<void> {
    try {
      await waitForSessionRefresh();
      await api.post('/api/v1/auth/logout-all');
    } finally {
      this.clearToken();
    }
  },

  async listSessions(): Promise<AuthSession[]> {
    const { data } = await api.get<AuthSession[]>('/api/v1/auth/sessions');
    return data;
  },

  async revokeSession(sessionId: string): Promise<void> {
    await api.delete(`/api/v1/auth/sessions/${sessionId}`);
  },

  async changePassword(current_password: string, new_password: string): Promise<void> {
    const { data } = await api.post<TokenResponse>('/api/v1/auth/password/change', {
      current_password,
      new_password,
    });
    persistToken(data.access_token);
  },

  async requestPasswordReset(email: string): Promise<void> {
    await api.post('/api/v1/auth/password/forgot', { email });
  },

  async resetPassword(token: string, new_password: string): Promise<void> {
    await api.post('/api/v1/auth/password/reset', { token, new_password });
  },

  async requestEmailVerification(): Promise<void> {
    await api.post('/api/v1/auth/email/verification/request');
  },

  async confirmEmailVerification(token: string): Promise<void> {
    await api.post('/api/v1/auth/email/verification/confirm', { token });
  },

  async requestEmailVerificationFor(email: string): Promise<void> {
    await api.post('/api/v1/auth/email/verification/request', { email });
  },

  async getFarmerProfile(): Promise<FarmerProfile> {
    const { data } = await api.get<FarmerProfile>('/api/v1/farmers/profile');
    return data;
  },

  async updateFarmerProfile(payload: Partial<FarmerProfile>): Promise<FarmerProfile> {
    const { data } = await api.put<FarmerProfile>('/api/v1/farmers/profile', payload);
    return data;
  },

  async getBuyerProfile(): Promise<BuyerProfile> {
    const { data } = await api.get<BuyerProfile>('/api/v1/buyers/profile');
    return data;
  },

  async updateBuyerProfile(payload: Partial<BuyerProfile>): Promise<BuyerProfile> {
    const { data } = await api.put<BuyerProfile>('/api/v1/buyers/profile', payload);
    return data;
  },

  async getFarmerStats(): Promise<FarmerStats> {
    const { data } = await api.get<FarmerStats>('/api/v1/farmers/stats');
    return data;
  },
};
