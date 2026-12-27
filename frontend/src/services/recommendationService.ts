import { api } from './api';
import type { CropRecommendationRequest, CropRecommendationResponse } from '../types/recommendation';

export const recommendationService = {
  async recommendCrop(payload: CropRecommendationRequest, fieldId?: string): Promise<CropRecommendationResponse & { record_id?: string; history_status?: string }> {
    const response = await api.post<CropRecommendationResponse>('/api/v1/crop-recommendation', payload, {
      params: fieldId ? { field_id: fieldId } : undefined,
    });
    const recordId = response.headers['x-prediction-record-id'];
    return { ...response.data, history_status: response.headers['x-prediction-history-status'], record_id: typeof recordId === 'string' ? recordId : undefined };
  },
};
