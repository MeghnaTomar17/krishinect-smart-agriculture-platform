import { api } from './api';
import type { CropRecommendationRequest, CropRecommendationResponse } from '../types/recommendation';

export const recommendationService = {
  async recommendCrop(payload: CropRecommendationRequest): Promise<CropRecommendationResponse> {
    const { data } = await api.post<CropRecommendationResponse>('/api/v1/crop-recommendation', payload);
    return data;
  },
};
