import { fireEvent, render, screen, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { NearbyMarkets, SourceStatus } from './NearbyMarkets';
import { formatMandiPrice, SourceAttribution } from './MandiPresentation';

const mocks = vi.hoisted(() => ({ getNearby: vi.fn(), getSources: vi.fn() }));
vi.mock('../../services/mandiService', () => ({ mandiService: mocks }));
vi.mock('../../services/api', () => ({ getErrorMessage: () => 'Unavailable' }));

describe('Nearby market presentation', () => {
  beforeEach(() => vi.resetAllMocks());

  it('preserves exact price decimals, unit, distance, date and clickable location provenance', async () => {
    mocks.getNearby.mockResolvedValue([{
      id: 'm1', name: 'Example market', state: 'Haryana', district: 'Jhajjar', distance_km: 2.31,
      location_source: 'OpenStreetMap contributors (ODbL), market-area point via https://mapcarta.com/W123; identity: https://www.hsamb.org.in/hsamb-mandi-s',
      latest_prices: [{ id: 'p1', crop: { name: 'Wheat' }, variety: 'Other', price_modal: '1234567.500', unit: 'quintal', price_date: '2026-12-28', source: 'agmarknet-ogd', import_run_id: 'run1', is_stale: true }],
    }]);
    const { rerender } = render(<NearbyMarkets cropId="wheat" />);
    fireEvent.change(screen.getByLabelText('Latitude'), { target: { value: '28.5' } });
    fireEvent.change(screen.getByLabelText('Longitude'), { target: { value: '76.5' } });
    fireEvent.click(screen.getByRole('button', { name: 'Find markets' }));
    expect(await screen.findByRole('heading', { name: 'Example market' })).toBeInTheDocument();
    expect(mocks.getNearby).toHaveBeenCalledWith({ latitude: '28.5', longitude: '76.5', radius_km: '50', crop_id: 'wheat' });
    expect(screen.getByText('2.31 km')).toBeInTheDocument();
    expect(screen.getByText(/OpenStreetMap contributors \(ODbL\)/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'mapcarta.com' })).toHaveAttribute('href', 'https://mapcarta.com/W123');
    expect(screen.getByRole('link', { name: 'hsamb.org.in' })).toHaveAttribute('href', 'https://www.hsamb.org.in/hsamb-mandi-s');
    const table = within(screen.getByRole('table'));
    expect(table.getByText('Wheat')).toBeInTheDocument();
    expect(table.getByText('₹12,34,567.500')).toBeInTheDocument();
    expect(table.getByText('per quintal')).toBeInTheDocument();
    expect(table.getByText('Import recorded')).toBeInTheDocument();
    expect(table.getByText('Out of date')).toBeInTheDocument();
    expect(table.getByText(/28 Dec 2026/)).toHaveAttribute('datetime', '2026-12-28');
    rerender(<NearbyMarkets cropId="rice" />);
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent('Search again');
  });

  it('shows source, observation date, successful import and freshness without operational diagnostics', async () => {
    mocks.getSources.mockResolvedValue([{ source: 'agmarknet-ogd', licence: 'Government Open Data License - India', reference: 'https://data.gov.in/resource/example', latest_observation: '2026-12-28', last_imported_at: '2026-12-29T10:00:00Z', last_successful_import_at: '2026-12-28T10:00:00Z', rejected_count: 3, is_stale: false, synchronization: { enabled:false, failure_message: 'Provider timeout', schedule: '20:00 Asia/Kolkata' } }]);
    render(<SourceStatus />);
    expect(await screen.findByRole('link', { name: 'data.gov.in' })).toHaveAttribute('href', 'https://data.gov.in/resource/example');
    expect(screen.getByText(/Government Open Data License - India/)).toBeInTheDocument();
    expect(screen.getByText('Latest observation').parentElement).toHaveTextContent('28 Dec 2026');
    expect(screen.getByText('Last successful data update').parentElement).toHaveTextContent(/28 Dec 2026.*IST/);
    expect(screen.getByText('Recent observations')).toBeInTheDocument();
    expect(screen.queryByText(/Rejected rows|Provider timeout|API synchronization|Configured schedule|Last completed import/)).not.toBeInTheDocument();
  });

  it('keeps import diagnostics in the admin view and does not label a failed import as a successful update', async () => {
    mocks.getSources.mockResolvedValue([{source:'agmarknet-ogd', licence:'GODL India', latest_observation:null, last_imported_at:'2026-12-29T10:00:00Z', last_successful_import_at:null, rejected_count:3, is_stale:true}]);
    render(<SourceStatus showDiagnostics />);
    expect(await screen.findByText(/Rejected rows: 3/)).toBeInTheDocument();
    expect(screen.getByText('Last successful data update').parentElement).toHaveTextContent('Not recorded');
    expect(screen.getByText('Freshness').parentElement).toHaveTextContent('No observations');
  });

  it('keeps non-HTTP text non-clickable and preserves high precision', () => {
    render(<SourceAttribution value="javascript:bad()" />);
    expect(screen.getByText('javascript:bad()')).toBeInTheDocument();
    expect(screen.queryByRole('link')).not.toBeInTheDocument();
    expect(formatMandiPrice('123.0000001')).toBe('₹123.0000001');
    expect(formatMandiPrice('1234567890123456789.12345')).toBe('₹12,34,56,78,90,12,34,56,789.12345');
  });
});
