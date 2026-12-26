import { api } from './api';
import type {
  FarmLocationCreatePayload,
  GeoJSONFeature,
  GeoJSONFeatureCollection,
  GeoJSONFeaturePage,
} from '../types/map';

export const mapService = {
  async listFarms(page = 1, pageSize = 20): Promise<GeoJSONFeaturePage> {
    const { data } = await api.get<GeoJSONFeaturePage>('/api/v1/maps/farms/page', { params: { page, page_size: pageSize } });
    return data;
  },

  async exportFarms(): Promise<GeoJSONFeatureCollection> {
    const { data } = await api.get<GeoJSONFeatureCollection>('/api/v1/maps/farms');
    return data;
  },

  async importFarms(features: GeoJSONFeature[]): Promise<GeoJSONFeatureCollection> {
    const { data } = await api.post<GeoJSONFeatureCollection>('/api/v1/maps/farms/import', { type: 'FeatureCollection', features });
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
