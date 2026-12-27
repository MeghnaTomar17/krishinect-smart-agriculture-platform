import { api } from './api';
import type { CropListing, PaginatedResponse } from '../types/marketplace';
import type { Inquiry, InquiryStatus } from '../types/platform';

export interface InquiryPayload {
  listing_id: string;
  quantity: string;
  proposed_price?: string;
  note?: string;
  pickup_timeframe?: string;
}

export const inquiryService = {
  /** The key makes a retried submission return the first inquiry instead of creating another. */
  async create(payload: InquiryPayload, idempotencyKey: string): Promise<Inquiry> {
    const { data } = await api.post<Inquiry>('/api/v1/inquiries', payload, { headers: { 'Idempotency-Key': idempotencyKey } });
    return data;
  },
  async list(params: { page?: number; status?: InquiryStatus } = {}): Promise<PaginatedResponse<Inquiry>> {
    const { data } = await api.get<PaginatedResponse<Inquiry>>('/api/v1/inquiries', { params });
    return data;
  },
  async respond(id: string, message: string, decline: boolean): Promise<void> {
    await api.post(`/api/v1/inquiries/${id}/respond`, { message, decline });
  },
  async withdraw(id: string): Promise<void> {
    await api.post(`/api/v1/inquiries/${id}/withdraw`);
  },
  async close(id: string): Promise<void> {
    await api.post(`/api/v1/inquiries/${id}/close`);
  },

  async listFavorites(page = 1): Promise<PaginatedResponse<CropListing>> {
    const { data } = await api.get<PaginatedResponse<CropListing>>('/api/v1/favorites', { params: { page } });
    return data;
  },
  async setFavorite(listingId: string, saved: boolean): Promise<void> {
    if (saved) await api.put(`/api/v1/favorites/${listingId}`);
    else await api.delete(`/api/v1/favorites/${listingId}`);
  },
  async reportListing(listingId: string, reason: string): Promise<void> {
    await api.post('/api/v1/reports', { listing_id: listingId, reason });
  },
};
