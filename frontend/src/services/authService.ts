import { api, setAuthToken } from './api';
import type { User, UserRole } from '../types/user';

export interface TokenResponse {
  access_token: string;
  token_type: string;
  role: UserRole;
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

const TOKEN_KEY = 'krishinect_token';

export const authService = {
  getStoredToken(): string | null {
    return localStorage.getItem(TOKEN_KEY);
  },

  persistToken(token: string): void {
    localStorage.setItem(TOKEN_KEY, token);
    setAuthToken(token);
  },

  clearToken(): void {
    localStorage.removeItem(TOKEN_KEY);
    setAuthToken(null);
  },

  async login(email: string, password: string): Promise<TokenResponse> {
    const { data } = await api.post<TokenResponse>('/api/v1/auth/login', { email, password });
    this.persistToken(data.access_token);
    return data;
  },

  async registerFarmer(payload: FarmerRegisterPayload): Promise<TokenResponse> {
    const { data } = await api.post<TokenResponse>('/api/v1/auth/register/farmer', payload);
    this.persistToken(data.access_token);
    return data;
  },

  async registerBuyer(payload: BuyerRegisterPayload): Promise<TokenResponse> {
    const { data } = await api.post<TokenResponse>('/api/v1/auth/register/buyer', payload);
    this.persistToken(data.access_token);
    return data;
  },

  async getMe(): Promise<User> {
    const { data } = await api.get<User>('/api/v1/users/me');
    return data;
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

  logout(): void {
    this.clearToken();
  },
};
