/**
 * KrishiNect - types/crop.ts
 *
 * Purpose: Domain types
 * Responsibilities: TypeScript interfaces
 * Future Dependencies: services
 * TODO: Sync with OpenAPI
 */

export interface CropListing {
  id: string;
  title: string;
  pricePerUnit: number;
  quantity: number;
  unit: string;
}
