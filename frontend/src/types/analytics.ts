export interface FarmerAnalytics {
  from_date: string;
  to_date: string;
  listings_created: { date: string; count: number }[];
  current_status_counts: Record<string, number>;
  available_quantity_by_unit: { unit: string; quantity: number }[];
  average_listing_price_by_unit: { unit: string; average_price_per_unit: number; listing_count: number }[];
  farm_count: number;
  farm_area_hectares: number;
  sales_and_orders_available: boolean;
  crop_cycles_by_status?: Record<string, number>;
  predictions_by_module?: Record<string, number>;
  inquiries_by_status?: Record<string, number>;
  soil_observations?: number;
}

export interface BuyerAnalytics {
  inquiries_by_status: Record<string, number>;
  favorite_count: number;
  conversation_count: number;
}
