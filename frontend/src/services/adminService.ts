import { api } from './api';
import type { PaginatedResponse } from '../types/marketplace';
import type { MandiSyncStatus } from '../types/mandi';
import type { AdminListing, AdminOverview, AdminUser, AuditEvent, KnowledgeDocument, KnowledgeResource, KnowledgeSearchResult, Report } from '../types/platform';

const BASE = '/api/v1/admin';

async function page<T>(path: string, params: Record<string, unknown>): Promise<PaginatedResponse<T>> {
  const { data } = await api.get<PaginatedResponse<T>>(`${BASE}/${path}`, { params });
  return data;
}

export const adminService = {
  async overview(): Promise<AdminOverview> {
    const { data } = await api.get<AdminOverview>(`${BASE}/overview`);
    return data;
  },
  users: (search: string, pageNumber: number) => page<AdminUser>('users', { search: search || undefined, page: pageNumber }),
  listings: (search: string, pageNumber: number) => page<AdminListing>('listings', { search: search || undefined, page: pageNumber }),
  reports: (pageNumber: number) => page<Report>('reports', { status: 'open', page: pageNumber }),
  audit: (pageNumber: number) => page<AuditEvent>('audit', { page: pageNumber }),
  documents: (pageNumber: number) => page<KnowledgeDocument>('knowledge', { page: pageNumber }),
  async importKnowledge(payload: Record<string, unknown>): Promise<{ chunks: number }> {
    const { data } = await api.post<{ chunks: number }>(`${BASE}/knowledge`, payload);
    return data;
  },
  async removeKnowledge(id: string, reason: string): Promise<void> {
    await api.post(`${BASE}/knowledge/${id}/remove`, { reason });
  },
  async importMarketExport(payload: { csv_text: string; unit: string; permissions_confirmed: true; reason: string }): Promise<{ inserted_count: number; updated_count: number; unchanged_count: number; rejected_count: number; latest_observation: string | null; rejections: {line: number; reason: string}[] }> {
    const { data } = await api.post(`${BASE}/market-data/import`, payload);
    return data;
  },
  async marketSyncStatus(): Promise<MandiSyncStatus> {
    const { data } = await api.get<MandiSyncStatus>(`${BASE}/market-data/sync`);
    return data;
  },
  async synchronizeMarkets(reason: string): Promise<MandiSyncStatus> {
    const { data } = await api.post<MandiSyncStatus>(`${BASE}/market-data/sync`, {reason}, {timeout: 4_200_000});
    return data;
  },
  async addCategory(name: string, slug: string, reason: string): Promise<void> {
    await api.post(`${BASE}/categories`, {name, slug, reason});
  },
  async setUserActive(id: string, active: boolean, reason: string): Promise<void> {
    await api.post(`${BASE}/users/${id}/${active ? 'reactivate' : 'suspend'}`, { reason });
  },
  async setListingHidden(id: string, hidden: boolean, reason: string): Promise<void> {
    await api.post(`${BASE}/listings/${id}/${hidden ? 'hide' : 'restore'}`, { reason });
  },
  async resolveReport(id: string, status: 'resolved' | 'dismissed', note: string): Promise<void> {
    await api.post(`${BASE}/reports/${id}/resolve`, { status, note });
  },
};

export const knowledgeService = {
  async search(query: string, crop?: string, category?: string): Promise<KnowledgeSearchResult> {
    const { data } = await api.get<KnowledgeSearchResult>('/api/v1/knowledge/search', { params: { q: query, crop: crop || undefined, category: category || undefined } });
    return data;
  },
  async resources(category?: string): Promise<PaginatedResponse<KnowledgeDocument>> {
    const { data } = await api.get<PaginatedResponse<KnowledgeDocument>>('/api/v1/knowledge/resources', { params: { page: 1, page_size: 100, category: category || undefined } });
    return data;
  },
  async resource(sourceKey: string): Promise<KnowledgeResource> {
    const { data } = await api.get<KnowledgeResource>(`/api/v1/knowledge/resources/${encodeURIComponent(sourceKey)}`);
    return data;
  },
};
