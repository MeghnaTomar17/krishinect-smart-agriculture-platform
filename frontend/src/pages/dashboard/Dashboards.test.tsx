import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const services = vi.hoisted(() => ({
  weather: { getFarmWeather: vi.fn() },
  auth: { getFarmerProfile: vi.fn(), getBuyerProfile: vi.fn() },
  crop: { getAnalytics: vi.fn(), getMyListings: vi.fn(), browseListings: vi.fn() },
  fields: { listFields: vi.fn(), listPredictions: vi.fn() },
  analytics: { getFarmer: vi.fn(), getBuyer: vi.fn() },
  inquiries: { list: vi.fn() },
  mandi: { getPrices: vi.fn() },
  messages: { getThreads: vi.fn() },
  notifications: { list: vi.fn(), getUnreadCount: vi.fn() },
}));

vi.mock('../../services/weatherService', () => ({ weatherService: services.weather }));
vi.mock('../../services/authService', () => ({ authService: services.auth }));
vi.mock('../../services/cropService', () => ({ cropService: services.crop }));
vi.mock('../../services/fieldService', () => ({ fieldService: services.fields }));
vi.mock('../../services/analyticsService', () => ({ analyticsService: services.analytics }));
vi.mock('../../services/inquiryService', () => ({ inquiryService: services.inquiries }));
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
    services.fields.listFields.mockResolvedValue({ items: [], total: 0 });
    services.fields.listPredictions.mockResolvedValue({ items: [], total: 0 });
    services.analytics.getFarmer.mockResolvedValue({ farm_area_hectares: 1.5, crop_cycles_by_status: { active: 1 } });
    services.analytics.getBuyer.mockResolvedValue({ inquiries_by_status: { pending: 2 }, favorite_count: 1, conversation_count: 0 });
    services.inquiries.list.mockResolvedValue({ items: [], total: 3 });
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
    expect(screen.getByText('Open buyer inquiries').parentElement).toHaveTextContent('3');
    expect(screen.getByText('Mapped area').parentElement).toHaveTextContent('1.5 ha');
    expect(screen.getByText('No fields yet.')).toBeInTheDocument();
  });

  it('shows provider weather only for a real saved field', async () => {
    services.fields.listFields.mockResolvedValue({ items: [{ id: 'field-1', name: 'North parcel', area_hectares: 1, area_sq_m: 10000 }], total: 1 });
    services.weather.getFarmWeather.mockResolvedValue({ provider: 'Provider', is_stale: true, current: { temperature_c: 23, feels_like_c: 24, relative_humidity_percent: 64, wind_speed_kmh: 8, precipitation_mm: 0, observed_at: '2026-12-27T06:00:00Z' } });
    render(<MemoryRouter><FarmerDashboard /></MemoryRouter>);
    expect(await screen.findByText('23°C')).toBeInTheDocument();
    expect(services.weather.getFarmWeather).toHaveBeenCalledWith('field-1');
    expect(screen.getByText(/Cached weather/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Full outlook/ })).toHaveAttribute('href', '/weather?field_id=field-1');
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
