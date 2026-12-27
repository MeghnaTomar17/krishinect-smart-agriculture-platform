export type ListingStatus = 'draft' | 'active' | 'sold' | 'archived';

export type ListingSortField = 'created_at' | 'price_per_unit' | 'title' | 'distance';
export type SortOrder = 'asc' | 'desc';

export interface CropCategory {
  id: string;
  name: string;
  slug: string;
  parent_id: string | null;
}

export interface FarmerSummary {
  id: string;
  user_id: string;
  display_name: string;
  state: string | null;
  district: string | null;
}

export interface CropListing {
  id: string;
  farmer_id: string;
  category_id: string;
  title: string;
  description: string | null;
  price_per_unit: string;
  quantity: string;
  unit: string;
  status: ListingStatus;
  image_url: string | null;
  created_at: string;
  updated_at: string;
  category?: CropCategory | null;
  farmer?: FarmerSummary | null;
  public_latitude?: number | null;
  public_longitude?: number | null;
  public_locality?: string | null;
  hidden_reason?: string | null;
  distance_km?: number | null;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface ListingAnalytics {
  total_listings: number;
  active_listings: number;
  draft_listings: number;
  sold_listings: number;
  total_quantity_listed: string | null;
  by_unit: { unit: string; total_quantity: string; average_price: string }[];
  average_price: string | null;
}

export interface ListingFilters {
  page?: number;
  page_size?: number;
  search?: string;
  category_id?: string;
  status?: ListingStatus;
  state?: string;
  district?: string;
  unit?: string;
  min_price?: string;
  max_price?: string;
  min_quantity?: string;
  max_quantity?: string;
  sort_by?: ListingSortField;
  sort_order?: SortOrder;
  latitude?: string;
  longitude?: string;
  radius_km?: string;
}

export interface CreateListingPayload {
  category_id: string;
  title: string;
  description?: string;
  price_per_unit: string;
  quantity: string;
  unit: string;
  status: ListingStatus;
  image_url?: string | null;
  public_latitude?: number | null;
  public_longitude?: number | null;
  public_locality?: string | null;
}
