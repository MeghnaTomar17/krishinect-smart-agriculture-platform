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
}
