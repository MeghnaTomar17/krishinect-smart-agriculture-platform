import { api } from './api';
import type { PaginatedResponse } from '../types/marketplace';
import type {
  CropCycle,
  CycleStatus,
  Farm,
  Field,
  FieldActivity,
  PredictionRecord,
  SoilMeasurement,
  SoilObservation,
  TimelineItem,
} from '../types/field';

const BASE = '/api/v1';

export const fieldService = {
  async listFarms(includeArchived = false): Promise<PaginatedResponse<Farm>> {
    const { data } = await api.get<PaginatedResponse<Farm>>(`${BASE}/farms`, {
      params: { page_size: 100, include_archived: includeArchived },
    });
    return data;
  },
  async createFarm(payload: { name: string; locality?: string | null }): Promise<Farm> {
    const { data } = await api.post<Farm>(`${BASE}/farms`, payload);
    return data;
  },
  async updateFarm(farmId: string, payload: { name?: string; locality?: string | null }): Promise<Farm> {
    const { data } = await api.patch<Farm>(`${BASE}/farms/${farmId}`, payload);
    return data;
  },
  async setFarmArchived(farmId: string, archived: boolean): Promise<void> {
    await api.post(`${BASE}/farms/${farmId}/${archived ? 'archive' : 'restore'}`);
  },

  async listFields(params: { page?: number; page_size?: number; farm_id?: string; include_archived?: boolean } = {}): Promise<PaginatedResponse<Field>> {
    const { data } = await api.get<PaginatedResponse<Field>>(`${BASE}/fields`, { params });
    return data;
  },
  async getField(fieldId: string): Promise<Field> {
    const { data } = await api.get<Field>(`${BASE}/fields/${fieldId}`);
    return data;
  },
  async updateField(fieldId: string, payload: { revision: number; name?: string; farm_id?: string | null; notes?: string | null; geometry?: Field['geometry']; area_hectares?: number | null }): Promise<Field> {
    const { data } = await api.patch<Field>(`${BASE}/fields/${fieldId}`, payload);
    return data;
  },
  async setFieldArchived(fieldId: string, archived: boolean): Promise<void> {
    await api.post(`${BASE}/fields/${fieldId}/${archived ? 'archive' : 'restore'}`);
  },

  async listCropCycles(fieldId: string): Promise<CropCycle[]> {
    const { data } = await api.get<PaginatedResponse<CropCycle>>(`${BASE}/fields/${fieldId}/crop-cycles`, { params: { page_size: 100 } });
    return data.items;
  },
  async createCropCycle(fieldId: string, payload: { crop_name: string; variety_name?: string; season_label?: string; sowing_date?: string; status: 'planned' | 'active' }): Promise<void> {
    await api.post(`${BASE}/fields/${fieldId}/crop-cycles`, payload);
  },
  async updateCropCycle(fieldId: string, cycleId: string, payload: { status: CycleStatus; actual_harvest_date?: string }): Promise<void> {
    await api.patch(`${BASE}/fields/${fieldId}/crop-cycles/${cycleId}`, payload);
  },

  async listSoilObservations(fieldId: string): Promise<SoilObservation[]> {
    const { data } = await api.get<PaginatedResponse<SoilObservation>>(`${BASE}/fields/${fieldId}/soil-observations`, { params: { page_size: 20 } });
    return data.items;
  },
  async createSoilObservation(fieldId: string, payload: { observed_on: string; source: string; ph?: number; measurements: SoilMeasurement[] }): Promise<void> {
    await api.post(`${BASE}/fields/${fieldId}/soil-observations`, payload);
  },

  async listActivities(fieldId: string): Promise<FieldActivity[]> {
    const { data } = await api.get<PaginatedResponse<FieldActivity>>(`${BASE}/fields/${fieldId}/activities`, { params: { page_size: 20 } });
    return data.items;
  },
  async createActivity(fieldId: string, payload: { activity_type: string; occurred_at: string; notes?: string }): Promise<void> {
    await api.post(`${BASE}/fields/${fieldId}/activities`, payload);
  },

  async voidRecord(fieldId: string, kind: 'soil-observations' | 'activities', recordId: string, reason: string): Promise<void> {
    await api.post(`${BASE}/fields/${fieldId}/${kind}/${recordId}/void`, { reason });
  },

  async timeline(fieldId: string, cursor?: string): Promise<{ items: TimelineItem[]; next_cursor: string | null }> {
    const { data } = await api.get<{ items: TimelineItem[]; next_cursor: string | null }>(`${BASE}/fields/${fieldId}/timeline`, { params: { cursor, limit: 15 } });
    return data;
  },

  async listPredictions(params: { field_id?: string; module_id?: string; page?: number; page_size?: number } = {}, signal?: AbortSignal): Promise<PaginatedResponse<PredictionRecord>> {
    const { data } = await api.get<PaginatedResponse<PredictionRecord>>(`${BASE}/predictions`, { params, ...(signal ? { signal } : {}) });
    return data;
  },
};
