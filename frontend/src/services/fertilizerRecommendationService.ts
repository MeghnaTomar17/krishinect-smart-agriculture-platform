import { api } from './api';
import type { FertilizerRecommendationRequest, FertilizerRecommendationResponse } from '../types/fertilizerRecommendation';

export const fertilizerRecommendationService = {
  async recommendFertilizer(payload: FertilizerRecommendationRequest, fieldId?: string): Promise<FertilizerRecommendationResponse & { record_id?: string }> {
    const response = await api.post<FertilizerRecommendationResponse>('/api/v1/fertilizer-recommendation', payload, {
      params: fieldId ? { field_id: fieldId } : undefined,
    });
    const recordId = response.headers['x-prediction-record-id'];
    return { ...response.data, record_id: typeof recordId === 'string' ? recordId : undefined };
  },
};
