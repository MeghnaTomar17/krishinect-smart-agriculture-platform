import { render, screen } from '@testing-library/react';
import axe from 'axe-core';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { CropListing } from '../../types/marketplace';

const authMock = vi.hoisted(() => vi.fn());
vi.mock('../../context/AuthContext', () => ({ useAuth: authMock }));

import ListingCard from './ListingCard';

const listing: CropListing = {
  id: 'listing-123',
  farmer_id: 'farmer-123',
  category_id: 'category-123',
  title: 'Test listing',
  description: 'Component fixture only',
  price_per_unit: '123.45',
  quantity: '5',
  unit: 'quintal',
  status: 'active',
  image_url: null,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
  category: { id: 'category-123', name: 'Test crop', slug: 'test-crop', parent_id: null },
  farmer: {
    id: 'farmer-123',
    user_id: 'user-123',
    display_name: 'Test farmer',
    state: 'Test state',
    district: 'Test district',
  },
};

describe('ListingCard', () => {
  beforeEach(() => vi.clearAllMocks());

  it('shows backend-provided listing details and buyer contact entry point', () => {
    authMock.mockReturnValue({ user: { id: 'buyer-123', role: 'buyer' } });
    render(<MemoryRouter><ListingCard listing={listing} /></MemoryRouter>);

    expect(screen.getByRole('heading', { name: 'Test listing' })).toBeInTheDocument();
    expect(screen.getByText(/₹\s*123\.45\/quintal/)).toBeInTheDocument();
    expect(screen.getByText(/Qty: 5 quintal/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Contact farmer' })).toHaveAttribute(
      'href',
      '/messages?with=user-123&listing=listing-123',
    );
  });

  it('shows farmer management controls without a buyer contact link', () => {
    authMock.mockReturnValue({ user: { id: 'farmer-user', role: 'farmer' } });
    render(
      <MemoryRouter>
        <ListingCard listing={listing} manageMode showStatus onStatusChange={vi.fn()} />
      </MemoryRouter>,
    );

    expect(screen.getByRole('button', { name: 'Mark sold' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Archive' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Edit' })).toHaveAttribute('href', '/marketplace/listing-123/edit');
    expect(screen.queryByRole('link', { name: 'Contact farmer' })).not.toBeInTheDocument();
  });

  it('does not offer editing for a sold listing', () => {
    authMock.mockReturnValue({ user: { id: 'farmer-user', role: 'farmer' } });
    render(
      <MemoryRouter>
        <ListingCard listing={{ ...listing, status: 'sold' }} manageMode showStatus onStatusChange={vi.fn()} />
      </MemoryRouter>,
    );
    expect(screen.queryByRole('link', { name: 'Edit' })).not.toBeInTheDocument();
    expect(screen.getByText(/archived instead of deleted/i)).toBeInTheDocument();
  });

  it('has no basic axe accessibility violations', async () => {
    authMock.mockReturnValue({ user: { id: 'buyer-123', role: 'buyer' } });
    const { container } = render(<MemoryRouter><ListingCard listing={listing} /></MemoryRouter>);

    const results = await axe.run(container, {
      rules: { 'color-contrast': { enabled: false } },
    });
    expect(results.violations).toEqual([]);
  });
});
