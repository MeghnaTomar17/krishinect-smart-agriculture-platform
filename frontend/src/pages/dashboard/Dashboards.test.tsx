import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const services = vi.hoisted(() => ({
  auth: { getFarmerProfile: vi.fn(), getBuyerProfile: vi.fn() },
  crop: { getAnalytics: vi.fn(), getMyListings: vi.fn(), browseListings: vi.fn() },
  map: { listFarms: vi.fn() },
  mandi: { getPrices: vi.fn() },
  messages: { getThreads: vi.fn() },
  notifications: { list: vi.fn(), getUnreadCount: vi.fn() },
}));

vi.mock('../../services/authService', () => ({ authService: services.auth }));
vi.mock('../../services/cropService', () => ({ cropService: services.crop }));
vi.mock('../../services/mapService', () => ({ mapService: services.map }));
vi.mock('../../services/mandiService', () => ({ mandiService: services.mandi }));
vi.mock('../../services/messageService', () => ({ messageService: services.messages }));
vi.mock('../../services/notificationService', () => ({ notificationService: services.notifications }));
vi.mock('../../services/api', () => ({ getErrorMessage: () => 'Service unavailable' }));

import FarmerDashboard from './FarmerDashboard';
import BuyerDashboard from './BuyerDashboard';

describe('role dashboards', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    services.auth.getFarmerProfile.mockResolvedValue({ display_name: 'Farmer', state: 'Maharashtra', district: 'Pune' });
    services.auth.getBuyerProfile.mockResolvedValue({ display_name: 'Buyer', organization: null });
    services.crop.getAnalytics.mockResolvedValue({ active_listings: 2, total_listings: 4 });
    services.crop.getMyListings.mockResolvedValue({ items: [], total: 4, page: 1, page_size: 4, pages: 1 });
    services.crop.browseListings.mockResolvedValue({ items: [], total: 37, page: 1, page_size: 5, pages: 8 });
    services.map.listFarms.mockResolvedValue({ features: [] });
    services.mandi.getPrices.mockResolvedValue({ items: [] });
    services.messages.getThreads.mockResolvedValue([]);
    services.notifications.list.mockResolvedValue([]);
    services.notifications.getUnreadCount.mockResolvedValue(23);
  });

  it('shows accurate farmer metrics from the analytics and unread-count APIs', async () => {
    render(<MemoryRouter><FarmerDashboard /></MemoryRouter>);
    expect(await screen.findByRole('heading', { name: 'Good day, Farmer' })).toBeInTheDocument();
    expect(screen.getByText('Active listings').parentElement).toHaveTextContent('2');
    expect(screen.getByText('All listings').parentElement).toHaveTextContent('4');
    expect(screen.getByText('Unread updates').parentElement).toHaveTextContent('23');
  });

  it('uses the complete active listing total instead of the five-item preview length', async () => {
    services.crop.browseListings.mockResolvedValue({
      items: [{ id: '1', title: 'Preview crop', price_per_unit: '10', unit: 'kg', farmer: null }],
      total: 37,
      page: 1,
      page_size: 5,
      pages: 8,
    });
    render(<MemoryRouter><BuyerDashboard /></MemoryRouter>);
    expect(await screen.findByRole('heading', { name: 'Welcome, Buyer' })).toBeInTheDocument();
    expect(screen.getByText('Active marketplace listings').parentElement).toHaveTextContent('37');
  });

  it('names a partial failure and retries the overview', async () => {
    services.mandi.getPrices.mockRejectedValueOnce(new Error('temporary failure'));
    render(<MemoryRouter><BuyerDashboard /></MemoryRouter>);
    expect(await screen.findByRole('status')).toHaveTextContent('mandi records');
    await userEvent.setup().click(screen.getByRole('button', { name: 'Refresh overview' }));
    expect(services.mandi.getPrices).toHaveBeenCalledTimes(2);
  });
});
