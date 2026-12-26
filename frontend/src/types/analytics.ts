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
}
