import { api } from './api';
import type { WeatherRead } from '../types/weather';

export const weatherService = {
  async getFarmWeather(farmId: string, days = 7): Promise<WeatherRead> {
    const { data } = await api.get<WeatherRead>(`/api/v1/weather/farms/${farmId}`, { params: { days } });
    return data;
  },
};
