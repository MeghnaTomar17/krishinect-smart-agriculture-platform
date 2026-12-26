/**
 * KrishiNect - types/user.ts
 *
 * Purpose: Domain types
 * Responsibilities: TypeScript interfaces
 * Future Dependencies: services
 * TODO: Sync with OpenAPI
 */

export type UserRole = 'farmer' | 'buyer' | 'admin';

export interface User {
  id: string;
  email: string;
  role: UserRole;
  is_active?: boolean;
  email_verified_at?: string | null;
}
