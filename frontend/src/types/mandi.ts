/**
 * KrishiNect - types/mandi.ts
 *
 * Purpose: Domain types
 * Responsibilities: TypeScript interfaces
 * Future Dependencies: services
 * TODO: Sync with OpenAPI
 */

export interface MandiPrice {
  crop: string;
  state: string;
  priceModal?: number;
  priceDate: string;
}
