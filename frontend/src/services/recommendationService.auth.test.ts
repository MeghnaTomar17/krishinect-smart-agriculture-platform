import { AxiosHeaders, type InternalAxiosRequestConfig } from 'axios';
import { afterEach, expect, it, vi } from 'vitest';
import { api, setAuthToken } from './api';
import { recommendationService } from './recommendationService';
import { fertilizerRecommendationService } from './fertilizerRecommendationService';

const originalAdapter = api.defaults.adapter;
afterEach(() => {
  setAuthToken(null);
  api.defaults.adapter = originalAdapter;
  vi.restoreAllMocks();
});

it('sends the active bearer token with both prediction requests', async () => {
  setAuthToken('farmer-access-token');
  const adapter = vi.fn(async (config: InternalAxiosRequestConfig) => ({
    data: {}, status: 200, statusText: 'OK', headers: new AxiosHeaders(), config,
  }));
  api.defaults.adapter = adapter;
  await recommendationService.recommendCrop({ N: 90, P: 42, K: 43, temperature: 25, humidity: 82, ph: 6.5, rainfall: 203 });
  await fertilizerRecommendationService.recommendFertilizer({ District_Name: 'Satara', Soil_color: 'Dark Brown', Crop: 'Wheat', Nitrogen: 100, Phosphorus: 45, Potassium: 45, pH: 6.5, Rainfall: 500, Temperature: 15 });
  expect(adapter.mock.calls.map(([config]) => [config.url, config.headers.Authorization])).toEqual([
    ['/api/v1/crop-recommendation', 'Bearer farmer-access-token'],
    ['/api/v1/fertilizer-recommendation', 'Bearer farmer-access-token'],
  ]);
});
