import type { UserRole } from '../types/user';

export function homePathFor(role: UserRole | undefined): string {
  if (role === 'admin') return '/admin';
  return role === 'farmer' ? '/farmer' : '/buyer';
}
