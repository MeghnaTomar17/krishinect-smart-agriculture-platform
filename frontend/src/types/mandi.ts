import type { CropCategory } from './marketplace';

export interface MandiPrice {
  id: string;
  crop_id: string;
  state: string;
  district: string | null;
  mandi_name: string | null;
  price_min: string;
  price_max: string;
  price_modal: string;
  price_date: string;
  variety?: string | null;
  unit?: string | null;
  source?: string | null;
  market_id?: string | null;
  import_run_id?: string | null;
  is_stale?: boolean;
  crop?: CropCategory | null;
}

export interface MandiFilterOptions {
  states: string[];
  districts: string[];
  crops: CropCategory[];
}

export interface MandiTrendPoint {
  price_date: string;
  price_modal: string;
  price_min: string;
  price_max: string;
}

export interface MandiTrend {
  crop_id: string;
  state: string;
  district: string | null;
  points: MandiTrendPoint[];
  series?: { market_id?: string | null; mandi_name: string | null; variety: string | null; unit: string | null; source: string | null } | null;
  series_count?: number;
}

export interface MandiDashboardCard {
  crop_name: string;
  crop_slug: string;
  state: string;
  district: string | null;
  latest_modal: string;
  previous_modal: string | null;
  change_percent: number | null;
  price_date: string;
  mandi_name?: string | null;
  variety?: string | null;
  unit?: string | null;
  source?: string | null;
  market_id?: string | null;
  import_run_id?: string | null;
  is_stale?: boolean;
}

export interface MandiFilters {
  page?: number;
  page_size?: number;
  state?: string;
  district?: string;
  crop_id?: string;
  crop_slug?: string;
  from_date?: string;
  to_date?: string;
  market?: string;
  variety?: string;
  unit?: string;
}

export interface MandiNearbyMarket {
  id: string;
  name: string;
  state: string;
  district: string | null;
  location_source: string | null;
  distance_km: number;
  latest_prices: MandiPrice[];
}

export interface MandiSourceStatus {
  source: string;
  licence: string;
  reference?: string | null;
  last_imported_at: string;
  last_successful_import_at?: string | null;
  rejected_count: number;
  latest_observation: string | null;
  is_stale: boolean;
  synchronization?: MandiSyncStatus | null;
}

export interface MandiSyncStatus {
  provider?: 'ogd' | 'india_api';
  enabled: boolean;
  can_attempt: boolean;
  status: string;
  last_attempt_at: string | null;
  last_success_at: string | null;
  failure_message: string | null;
  next_attempt_at: string | null;
  schedule: string;
}
