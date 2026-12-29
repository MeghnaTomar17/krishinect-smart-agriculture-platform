import axe from 'axe-core';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { BuyerActions } from '../../components/marketplace/BuyerActions';
import { homePathFor } from '../../routes/homePath';
import type { CropListing } from '../../types/marketplace';
import Inquiries from './Inquiries';

const mocks = vi.hoisted(() => ({
  role: 'farmer',
  inquiries: { create: vi.fn(), list: vi.fn(), respond: vi.fn(), withdraw: vi.fn(), close: vi.fn(), listFavorites: vi.fn(), setFavorite: vi.fn(), reportListing: vi.fn() },
}));
vi.mock('../../context/AuthContext', () => ({ useAuth: () => ({ user: { id: 'u1', role: mocks.role } }) }));
vi.mock('../../services/inquiryService', () => ({ inquiryService: mocks.inquiries }));
vi.mock('../../services/api', () => ({ getErrorMessage: () => 'Service unavailable' }));

const inquiry = {
  id: 'i1', listing_id: 'l1', listing_title: 'Fresh wheat', quantity: '10.00', unit: 'quintal', proposed_price: null,
  asking_price: '2200.00', note: null, pickup_timeframe: null, status: 'pending', farmer_response: null,
  created_at: '2026-12-27T08:00:00Z', counterpart_user_id: 'u2', counterpart_name: 'Test Buyer',
};
const page = (items: unknown[]) => ({ items, total: items.length, page: 1, page_size: 20, pages: items.length ? 1 : 0 });
const renderPage = () => render(<MemoryRouter><Inquiries /></MemoryRouter>);

describe('Inquiries', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.role = 'farmer';
    mocks.inquiries.list.mockResolvedValue(page([inquiry]));
    mocks.inquiries.listFavorites.mockResolvedValue(page([]));
    mocks.inquiries.respond.mockResolvedValue(undefined);
  });

  it('lets a farmer reply to a pending inquiry and offers no buyer actions', async () => {
    const user = userEvent.setup();
    renderPage();
    await user.type(await screen.findByLabelText('Your reply'), 'Available on Friday');
    await user.click(screen.getByRole('button', { name: 'Send reply' }));
    expect(mocks.inquiries.respond).toHaveBeenCalledWith('i1', 'Available on Friday', false);
    expect(screen.queryByRole('button', { name: 'Withdraw' })).not.toBeInTheDocument();
    expect(mocks.inquiries.listFavorites).not.toHaveBeenCalled();
  });

  it('shows the buyer a withdraw action and no reply form', async () => {
    mocks.role = 'buyer';
    renderPage();
    expect(await screen.findByRole('button', { name: 'Withdraw' })).toBeInTheDocument();
    expect(screen.queryByLabelText('Your reply')).not.toBeInTheDocument();
  });

  it('paginates saved listings independently from inquiries', async () => {
    mocks.role = 'buyer';
    mocks.inquiries.listFavorites.mockImplementation((number: number) => Promise.resolve({items: [{id:`l${number}`,title:`Saved crop ${number}`,price_per_unit:'10',quantity:'2',unit:'kg'}],total:21,page:number,pages:2,page_size:20}));
    const user = userEvent.setup(); renderPage();
    await screen.findByText('Saved crop 1');
    await user.click(screen.getByRole('button', {name:'Next'}));
    expect(await screen.findByText('Saved crop 2')).toBeInTheDocument();
    expect(mocks.inquiries.listFavorites).toHaveBeenCalledWith(2);
    expect(mocks.inquiries.list).toHaveBeenCalledTimes(1);
  });

  it('has no automated axe violations with an inquiry listed', async () => {
    const { container } = renderPage();
    await screen.findByText('Fresh wheat');
    const results = await axe.run(container, { rules: { 'color-contrast': { enabled: false } } });
    expect(results.violations).toEqual([]);
  });

  it('reuses one idempotency key when the same inquiry is retried', async () => {
    const user = userEvent.setup();
    mocks.inquiries.create.mockRejectedValueOnce(new Error('timeout')).mockResolvedValueOnce(inquiry);
    const listing = { id: 'l1', quantity: '50', unit: 'quintal' } as CropListing;
    render(<MemoryRouter><BuyerActions listing={listing} /></MemoryRouter>);
    await user.type(screen.getByLabelText('Quantity needed (quintal)'), '10');
    await user.click(screen.getByRole('button', { name: 'Send inquiry' }));
    await screen.findByRole('alert');
    await user.click(screen.getByRole('button', { name: 'Send inquiry' }));
    const [first, second] = mocks.inquiries.create.mock.calls;
    expect(first[1]).toBe(second[1]);
    expect(await screen.findByRole('status')).toHaveTextContent('Inquiry sent');
  });

  it('sends each role to its own home', () => {
    expect([homePathFor('farmer'), homePathFor('buyer'), homePathFor('admin')]).toEqual(['/farmer', '/buyer', '/admin']);
  });
});
