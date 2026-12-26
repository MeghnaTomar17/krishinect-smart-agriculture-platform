import { api } from './api';
import type { FarmerAnalytics } from '../types/analytics';

export const analyticsService = {
  async getFarmer(fromDate: string, toDate: string): Promise<FarmerAnalytics> {
    const { data } = await api.get<FarmerAnalytics>('/api/v1/analytics/farmer', { params: { from_date: fromDate, to_date: toDate } });
    return data;
  },
};
