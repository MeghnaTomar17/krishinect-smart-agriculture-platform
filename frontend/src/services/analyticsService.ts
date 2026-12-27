import { api } from './api';
import type { BuyerAnalytics, FarmerAnalytics } from '../types/analytics';

export const analyticsService = {
  async getBuyer(): Promise<BuyerAnalytics> {
    const { data } = await api.get<BuyerAnalytics>('/api/v1/analytics/buyer');
    return data;
  },

  async getFarmer(fromDate: string, toDate: string): Promise<FarmerAnalytics> {
    const { data } = await api.get<FarmerAnalytics>('/api/v1/analytics/farmer', { params: { from_date: fromDate, to_date: toDate } });
    return data;
  },
};
