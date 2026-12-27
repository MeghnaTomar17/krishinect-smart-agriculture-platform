import { api } from './api';
import type { CropRecommendationRequest, CropRecommendationResponse } from '../types/recommendation';

export const recommendationService = {
  async recommendCrop(payload: CropRecommendationRequest, fieldId?: string): Promise<CropRecommendationResponse & { record_id?: string }> {
    const response = await api.post<CropRecommendationResponse>('/api/v1/crop-recommendation', payload, {
      params: fieldId ? { field_id: fieldId } : undefined,
    });
    const recordId = response.headers['x-prediction-record-id'];
    return { ...response.data, record_id: typeof recordId === 'string' ? recordId : undefined };
  },
};
