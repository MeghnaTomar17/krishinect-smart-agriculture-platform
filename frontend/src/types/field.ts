import type { GeoJSONGeometry } from './map';

export interface Farm {
  id: string;
  name: string;
  locality: string | null;
  field_count: number;
  archived_at: string | null;
}

export interface Field {
  id: string;
  farm_id: string | null;
  name: string;
  notes: string | null;
  geometry: GeoJSONGeometry;
  area_sq_m: number | null;
  area_hectares: number | null;
  area_source: 'boundary' | 'manual' | null;
  revision: number;
  updated_at: string;
  archived_at: string | null;
}

export type CycleStatus = 'planned' | 'active' | 'harvested' | 'closed';

export interface CropCycle {
  id: string;
  crop_name: string;
  variety_name: string | null;
  season_label: string | null;
  sowing_date: string | null;
  expected_harvest_date: string | null;
  actual_harvest_date: string | null;
  status: CycleStatus;
}

export interface SoilMeasurement {
  parameter_code: 'N' | 'P' | 'K' | 'OC' | 'EC';
  value: number;
  unit_code: 'kg_per_ha' | 'mg_per_kg' | 'percent' | 'ds_per_m';
}

export interface SoilObservation {
  id: string;
  observed_on: string;
  source: string;
  ph: number | null;
  measurements: SoilMeasurement[];
  voided_at: string | null;
}

export interface FieldActivity {
  id: string;
  activity_type: string;
  occurred_at: string;
  notes: string | null;
  voided_at: string | null;
}

export interface TimelineItem {
  id: string;
  kind: string;
  occurred_at: string;
  precision: 'date' | 'time';
  voided: boolean;
  data: Record<string, unknown>;
}

export interface PredictionRecord {
  id: string;
  field_id: string | null;
  module_id: string;
  prediction_type: string;
  model_version: string;
  input_snapshot: Record<string, unknown>;
  result: Record<string, unknown>;
  confidence: number | null;
  limitation: string;
  created_at: string;
}
