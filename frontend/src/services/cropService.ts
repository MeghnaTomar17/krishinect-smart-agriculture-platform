import { api } from './api';
import type {
  CreateListingPayload,
  CropCategory,
  CropListing,
  ListingAnalytics,
  ListingFilters,
  PaginatedResponse,
} from '../types/marketplace';

const API_BASE = import.meta.env.VITE_API_URL ?? '';

export function resolveImageUrl(imageUrl: string | null | undefined): string | null {
  if (!imageUrl) return null;
  if (/^https?:\/\//i.test(imageUrl)) return imageUrl;
  if (!imageUrl.startsWith('/uploads/listings/') || imageUrl.split('/').includes('..')) return null;
  return `${API_BASE}${imageUrl}`;
}

export const cropService = {
  async getCategories(): Promise<CropCategory[]> {
    const { data } = await api.get<CropCategory[]>('/api/v1/crops/categories');
    return data;
  },

  async browseListings(filters: ListingFilters = {}): Promise<PaginatedResponse<CropListing>> {
    const { data } = await api.get<PaginatedResponse<CropListing>>('/api/v1/crops/listings', {
      params: filters,
    });
    return data;
  },

  async getMyListings(filters: ListingFilters = {}): Promise<PaginatedResponse<CropListing>> {
    const { data } = await api.get<PaginatedResponse<CropListing>>('/api/v1/crops/listings/mine', {
      params: filters,
    });
    return data;
  },

  async getListing(id: string): Promise<CropListing> {
    const { data } = await api.get<CropListing>(`/api/v1/crops/listings/${id}`);
    return data;
  },

  async createListing(payload: CreateListingPayload): Promise<CropListing> {
    const { data } = await api.post<CropListing>('/api/v1/crops/listings', payload);
    return data;
  },

  async updateListing(id: string, payload: Partial<CreateListingPayload>): Promise<CropListing> {
    const { data } = await api.put<CropListing>(`/api/v1/crops/listings/${id}`, payload);
    return data;
  },

  async updateListingStatus(id: string, status: CreateListingPayload['status']): Promise<CropListing> {
    const { data } = await api.patch<CropListing>(`/api/v1/crops/listings/${id}/status`, { status });
    return data;
  },

  async deleteListing(id: string): Promise<void> {
    await api.delete(`/api/v1/crops/listings/${id}`);
  },

  async getAnalytics(): Promise<ListingAnalytics> {
    const { data } = await api.get<ListingAnalytics>('/api/v1/crops/listings/analytics');
    return data;
  },

  async uploadImage(file: File): Promise<string> {
    const formData = new FormData();
    formData.append('file', file);
    const { data } = await api.post<{ image_url: string }>('/api/v1/crops/uploads/image', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data.image_url;
  },
};
