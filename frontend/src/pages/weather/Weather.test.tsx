import axe from 'axe-core';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import Weather from './Weather';

const { listFarms, getFarmWeather, getFarm } = vi.hoisted(() => ({ listFarms: vi.fn(), getFarmWeather: vi.fn(), getFarm: vi.fn() }));
vi.mock('../../services/mapService', () => ({ mapService: { listFarms, getFarm } }));
vi.mock('../../services/weatherService', () => ({ weatherService: { getFarmWeather } }));

describe('Weather page', () => {
  beforeEach(() => { vi.clearAllMocks(); window.history.replaceState({}, '', '/'); });

  it('shows the configured farm and provider observations', async () => {
    listFarms.mockResolvedValue({ features: [{ properties: { id: 'farm-1', name: 'North field' } }] });
    getFarmWeather.mockResolvedValue({
      provider: 'Open-Meteo', attribution: 'Weather provider credit', timezone: 'Asia/Kolkata', fetched_at: '2026-11-13T08:00:00Z', is_stale: false,
      current: { temperature_c: 29, feels_like_c: 31, relative_humidity_percent: 60, wind_speed_kmh: 9, precipitation_mm: 0, observed_at: '2026-11-13T13:30:00+05:30' },
      forecast: [{ date: '2026-11-13', min_temperature_c: 20, max_temperature_c: 30, precipitation_mm: 0, precipitation_probability_percent: 10, max_wind_speed_kmh: 12, weather_code: 1 }],
    });
    render(<Weather />);
    expect(await screen.findByText('29°C')).toBeInTheDocument();
    expect(screen.getByText('Feels like 31°C')).toBeInTheDocument();
    expect(screen.getByText('30°C')).toBeInTheDocument();
    expect(screen.getByText('/ 20°C')).toBeInTheDocument();
    expect(screen.getByText('North field')).toBeInTheDocument();
    expect(screen.getByText(/Weather provider credit · Local time: Asia\/Kolkata/)).toBeInTheDocument();
  });

  it('renders clean provider and licence links without dropping the transformation or time provenance', async () => {
    listFarms.mockResolvedValue({ features: [{ properties: { id: 'farm-1', name: 'North field' } }] });
    getFarmWeather.mockResolvedValue({
      provider: 'Open-Meteo', attribution: 'Weather data by Open-Meteo (https://open-meteo.com/), CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/); converted and summarised by KrishiNect',
      timezone: 'Asia/Kolkata', fetched_at: '2026-11-13T08:00:00Z', is_stale: false,
      current: { temperature_c: 29, feels_like_c: 31, relative_humidity_percent: 60, wind_speed_kmh: 9, precipitation_mm: 0, observed_at: '2026-11-13T13:30:00+05:30' },
      forecast: [],
    });
    render(<Weather />);
    expect(await screen.findByRole('link', { name: 'Open-Meteo' })).toHaveAttribute('href', 'https://open-meteo.com/');
    expect(screen.getByRole('link', { name: 'CC BY 4.0' })).toHaveAttribute('href', 'https://creativecommons.org/licenses/by/4.0/');
    expect(screen.getByText(/converted and summarised by KrishiNect.*Local time: Asia\/Kolkata.*Observed.*Retrieved/)).toBeInTheDocument();
    expect(screen.queryByText(/https:\/\//)).not.toBeInTheDocument();
  });

  it('does not display a late weather response for a previously selected field', async () => {
    listFarms.mockResolvedValue({ features: [{ properties: { id: 'a', name: 'North' } }, { properties: { id: 'b', name: 'South' } }] });
    let resolveFirst!: (value: unknown) => void;
    getFarmWeather.mockImplementation((id: string) => id === 'a' ? new Promise(resolve => { resolveFirst = resolve; }) : Promise.resolve({
      provider: 'Provider', attribution: 'Provider credit', timezone: 'Asia/Kolkata', fetched_at: '2026-12-27T06:00:00Z',
      current: { temperature_c: 22, feels_like_c: 23, relative_humidity_percent: 60, wind_speed_kmh: 8, precipitation_mm: 0, observed_at: '2026-12-27T06:00:00Z' }, forecast: [],
    }));
    render(<Weather />);
    await screen.findByRole('option', { name: 'South' });
    fireEvent.change(screen.getByLabelText('Field'), { target: { value: 'b' } });
    expect(await screen.findByText('22°C')).toBeInTheDocument();
    await act(async () => resolveFirst({ current: { temperature_c: 99 }, forecast: [] }));
    expect(screen.getByText('22°C')).toBeInTheDocument();
    expect(screen.queryByText('99°C')).not.toBeInTheDocument();
  });

  it('shows an honest unavailable state if no farm forecast is available', async () => {
    listFarms.mockResolvedValue({ features: [{ properties: { id: 'farm-1', name: 'North field' } }] });
    getFarmWeather.mockRejectedValue(new Error('offline'));
    render(<Weather />);
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Weather data is currently unavailable'));
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument();
  });

  it('does not silently substitute another field when the explicit field is unavailable', async () => {
    window.history.replaceState({}, '', '/?field_id=missing');
    listFarms.mockResolvedValue({features:[{properties:{id:'farm-1',name:'North field'}}]});
    getFarm.mockRejectedValue(new Error('not owned'));
    render(<Weather/>);
    expect(await screen.findByRole('alert')).toHaveTextContent('The requested field is unavailable');
    expect(getFarmWeather).not.toHaveBeenCalled();
    window.history.replaceState({}, '', '/');
  });

  it('has no automated axe violations in the unavailable state', async () => {
    listFarms.mockResolvedValue({ features: [] });
    const { container } = render(<Weather />);
    await screen.findByText('Add a field');
    const results = await axe.run(container, { rules: { 'color-contrast': { enabled: false } } });
    expect(results.violations).toEqual([]);
  });
});
