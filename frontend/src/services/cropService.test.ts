import { beforeEach, describe, expect, it, vi } from 'vitest';

const apiMock = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() }));

vi.mock('./api', () => ({ api: apiMock }));

import { cropService, resolveImageUrl } from './cropService';

describe('cropService', () => {
  beforeEach(() => vi.clearAllMocks());

  it('passes real browse filters to the marketplace API and returns its response data', async () => {
    const response = { items: [], total: 0, page: 1, page_size: 9, pages: 0 };
    apiMock.get.mockResolvedValue({ data: response });
    const filters = {
      search: 'wheat',
      category_id: 'category-id',
      min_price: '100',
      max_quantity: '20',
      sort_by: 'price_per_unit' as const,
      sort_order: 'asc' as const,
    };

    await expect(cropService.browseListings(filters)).resolves.toEqual(response);
    expect(apiMock.get).toHaveBeenCalledWith('/api/v1/crops/listings', { params: filters });
  });

  it('uses the owner-scoped endpoint when loading a farmer listing', async () => {
    const response = { items: [], total: 0, page: 1, page_size: 12, pages: 0 };
    apiMock.get.mockResolvedValue({ data: response });

    await cropService.getMyListings({ page: 2, status: 'draft' });

    expect(apiMock.get).toHaveBeenCalledWith('/api/v1/crops/listings/mine', {
      params: { page: 2, status: 'draft' },
    });
  });

  it('resolves only the listing upload path or an explicit HTTP(S) image URL', () => {
    expect(resolveImageUrl('/uploads/listings/photo.webp')).toBe('/uploads/listings/photo.webp');
    expect(resolveImageUrl('https://images.example.test/photo.webp')).toBe('https://images.example.test/photo.webp');
    expect(resolveImageUrl('javascript:alert(1)')).toBeNull();
    expect(resolveImageUrl('/uploads/listings/../secret')).toBeNull();
  });
});
