import { api } from './api';
import type { PaginatedResponse } from '../types/marketplace';
import type { AdminListing, AdminOverview, AdminUser, AuditEvent, KnowledgeSearchResult, Report } from '../types/platform';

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
  async search(query: string): Promise<KnowledgeSearchResult> {
    const { data } = await api.get<KnowledgeSearchResult>('/api/v1/knowledge/search', { params: { q: query } });
    return data;
  },
};
