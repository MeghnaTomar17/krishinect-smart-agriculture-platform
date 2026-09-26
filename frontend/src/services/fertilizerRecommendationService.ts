import { api } from './api';
import type { FertilizerRecommendationRequest, FertilizerRecommendationResponse } from '../types/fertilizerRecommendation';

export const fertilizerRecommendationService = {
  async recommendFertilizer(payload: FertilizerRecommendationRequest): Promise<FertilizerRecommendationResponse> {
    const { data } = await api.post<FertilizerRecommendationResponse>('/api/v1/fertilizer-recommendation', payload);
    return data;
  },
};
