import { api } from './api';
import type {
  MandiDashboardCard,
  MandiFilterOptions,
  MandiFilters,
  MandiNearbyMarket,
  MandiPrice,
  MandiSourceStatus,
  MandiTrend,
} from '../types/mandi';
import type { PaginatedResponse } from '../types/marketplace';

export const mandiService = {
  async getPrices(filters: MandiFilters = {}): Promise<PaginatedResponse<MandiPrice>> {
    const { data } = await api.get<PaginatedResponse<MandiPrice>>('/api/v1/mandi/prices', {
      params: filters,
    });
    return data;
  },

  async getFilters(): Promise<MandiFilterOptions> {
    const { data } = await api.get<MandiFilterOptions>('/api/v1/mandi/filters');
    return data;
  },

  async getHistory(params: {
    crop_id: string;
    state: string;
    district?: string;
    days?: number;
    unit?: string;
  }): Promise<MandiTrend> {
    const { data } = await api.get<MandiTrend>('/api/v1/mandi/history', { params });
    return data;
  },

  async getNearby(params: { latitude: string; longitude: string; radius_km: string; crop_id?: string }): Promise<MandiNearbyMarket[]> {
    const { data } = await api.get<MandiNearbyMarket[]>('/api/v1/mandi/markets/nearby', { params });
    return data;
  },

  async getSources(): Promise<MandiSourceStatus[]> {
    const { data } = await api.get<MandiSourceStatus[]>('/api/v1/mandi/sources');
    return data;
  },

  async getDashboard(state?: string, limit = 6): Promise<MandiDashboardCard[]> {
    const { data } = await api.get<MandiDashboardCard[]>('/api/v1/mandi/dashboard', {
      params: { state, limit },
    });
    return data;
  },
};
