import { api } from './api';
import type {
  FarmLocationCreatePayload,
  GeoJSONFeature,
  GeoJSONFeatureCollection,
} from '../types/map';

export const mapService = {
  async listFarms(): Promise<GeoJSONFeatureCollection> {
    const { data } = await api.get<GeoJSONFeatureCollection>('/api/v1/maps/farms');
    return data;
  },

  async createFarm(payload: FarmLocationCreatePayload): Promise<GeoJSONFeature> {
    const { data } = await api.post<GeoJSONFeature>('/api/v1/maps/farms', payload);
    return data;
  },

  async updateFarm(
    farmId: string,
    payload: Partial<FarmLocationCreatePayload>,
  ): Promise<GeoJSONFeature> {
    const { data } = await api.put<GeoJSONFeature>(`/api/v1/maps/farms/${farmId}`, payload);
    return data;
  },

  async deleteFarm(farmId: string): Promise<void> {
    await api.delete(`/api/v1/maps/farms/${farmId}`);
  },
};
