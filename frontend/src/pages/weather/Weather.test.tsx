import axe from 'axe-core';
import { render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import Weather from './Weather';

const { listFarms, getFarmWeather } = vi.hoisted(() => ({ listFarms: vi.fn(), getFarmWeather: vi.fn() }));
vi.mock('../../services/mapService', () => ({ mapService: { listFarms } }));
vi.mock('../../services/weatherService', () => ({ weatherService: { getFarmWeather } }));

describe('Weather page', () => {
  beforeEach(() => { vi.clearAllMocks(); });

  it('shows the configured farm and provider observations', async () => {
    listFarms.mockResolvedValue({ features: [{ properties: { id: 'farm-1', name: 'North field' } }] });
    getFarmWeather.mockResolvedValue({
      provider: 'Open-Meteo', attribution: 'Weather provider credit', timezone: 'Asia/Kolkata', fetched_at: '2026-11-13T08:00:00Z', is_stale: false,
      current: { temperature_c: 29, feels_like_c: 31, relative_humidity_percent: 60, wind_speed_kmh: 9, precipitation_mm: 0, observed_at: '2026-11-13T13:30:00+05:30' },
      forecast: [{ date: '2026-11-13', min_temperature_c: 20, max_temperature_c: 30, precipitation_mm: 0, precipitation_probability_percent: 10, max_wind_speed_kmh: 12, weather_code: 1 }],
    });
    render(<Weather />);
    expect(await screen.findByText('29°')).toBeInTheDocument();
    expect(screen.getByText('North field')).toBeInTheDocument();
    expect(screen.getByText(/Weather provider credit · Local time: Asia\/Kolkata/)).toBeInTheDocument();
  });

  it('shows an honest unavailable state if no farm forecast is available', async () => {
    listFarms.mockResolvedValue({ features: [{ properties: { id: 'farm-1', name: 'North field' } }] });
    getFarmWeather.mockRejectedValue(new Error('offline'));
    render(<Weather />);
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Weather data is currently unavailable'));
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument();
  });

  it('has no automated axe violations in the unavailable state', async () => {
    listFarms.mockResolvedValue({ features: [] });
    const { container } = render(<Weather />);
    await screen.findByText('Add a farm location');
    const results = await axe.run(container, { rules: { 'color-contrast': { enabled: false } } });
    expect(results.violations).toEqual([]);
  });
});
