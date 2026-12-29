import axe from 'axe-core';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import FarmMap from './FarmMap';
import type { GeoJSONFeature } from '../../types/map';

const mocks = vi.hoisted(() => ({
  createFarm: vi.fn(), updateFarm: vi.fn(), deleteFarm: vi.fn(), importFarms: vi.fn(), setPage: vi.fn(),
  refresh: vi.fn(), farms: [] as GeoJSONFeature[],
}));
vi.mock('../../hooks/useMap', () => ({ useMap: () => ({
  farms: mocks.farms, loading: false, error: null, page: 1, pages: 0, total: 0,
  refresh: mocks.refresh, setPage: mocks.setPage, createFarm: mocks.createFarm, updateFarm: mocks.updateFarm,
  deleteFarm: mocks.deleteFarm, importFarms: mocks.importFarms,
}) }));
vi.mock('../../services/mapService', () => ({ mapService: { exportFarms: vi.fn() } }));
vi.mock('../../components/maps/MapContainer', () => ({
  default: ({ onMapClick }: { onMapClick: (lat: number, lng: number) => void }) => (
    <button type="button" aria-label="Map canvas" onClick={() => onMapClick(28, 77)}>Mock map</button>
  ),
}));

describe('FarmMap', () => {
  beforeEach(() => { vi.clearAllMocks(); mocks.farms = []; mocks.createFarm.mockResolvedValue(undefined); });

  it('creates a closed WGS84 polygon from keyboard-entered vertices', async () => {
    const user = userEvent.setup();
    render(<MemoryRouter><FarmMap /></MemoryRouter>);
    await user.type(screen.getByLabelText('Name'), 'South parcel');
    await user.selectOptions(screen.getByLabelText('Map geometry'), 'Polygon');

    for (const [lat, lng] of [['18.5', '73.8'], ['18.6', '73.8'], ['18.6', '73.9']]) {
      await user.type(screen.getByLabelText('Latitude'), lat);
      await user.type(screen.getByLabelText('Longitude'), lng);
      await user.click(screen.getByRole('button', { name: 'Add coordinate' }));
    }
    await user.click(screen.getByRole('button', { name: 'Save field' }));

    expect(mocks.createFarm).toHaveBeenCalledOnce();
    const payload = mocks.createFarm.mock.calls[0][0];
    expect(payload.geojson.geometry.type).toBe('Polygon');
    expect(payload.geojson.geometry.coordinates[0]).toEqual([
      [73.8, 18.5], [73.8, 18.6], [73.9, 18.6], [73.8, 18.5],
    ]);
    expect(await screen.findByRole('status')).toHaveTextContent('Field saved.');
  }, 15_000); // types six coordinates; slow when the whole suite runs in parallel

  it('allows point creation using coordinates without interacting with the map', async () => {
    const user = userEvent.setup();
    render(<MemoryRouter><FarmMap /></MemoryRouter>);
    await user.type(screen.getByLabelText('Name'), 'Keyboard point');
    await user.type(screen.getByLabelText('Latitude'), '28');
    await user.type(screen.getByLabelText('Longitude'), '77');
    await user.click(screen.getByRole('button', { name: 'Set point coordinates' }));
    await user.click(screen.getByRole('button', { name: 'Save field' }));
    expect(mocks.createFarm.mock.calls[0][0].geojson.geometry).toEqual({ type: 'Point', coordinates: [77, 28] });
  });

  it('requires at least three points before creating a boundary', async () => {
    const user = userEvent.setup();
    render(<MemoryRouter><FarmMap /></MemoryRouter>);
    await user.type(screen.getByLabelText('Name'), 'East field');
    await user.selectOptions(screen.getByLabelText('Map geometry'), 'Polygon');
    await user.click(screen.getByRole('button', { name: 'Map canvas' }));
    await user.click(screen.getByRole('button', { name: 'Save field' }));

    expect(mocks.createFarm).not.toHaveBeenCalled();
    expect(screen.getByRole('alert')).toHaveTextContent('Add at least three boundary points');
  });

  it('sends the revision captured when editing began even if the list refreshes', async () => {
    mocks.farms = [{ type: 'Feature', geometry: { type: 'Point', coordinates: [77, 28] },
      properties: { id: 'field-1', name: 'North', revision: 2, area_hectares: 1, created_at: '' } }];
    mocks.updateFarm.mockResolvedValue(undefined);
    const user = userEvent.setup();
    const view = render(<MemoryRouter><FarmMap /></MemoryRouter>);
    await user.click(screen.getByRole('button', { name: 'Edit North' }));
    mocks.farms = [{ ...mocks.farms[0], properties: { ...mocks.farms[0].properties, revision: 3 } }];
    view.rerender(<MemoryRouter><FarmMap /></MemoryRouter>);
    await user.click(screen.getByRole('button', { name: 'Save field changes' }));
    expect(mocks.updateFarm).toHaveBeenCalledWith('field-1', expect.objectContaining({ revision: 2 }));
  });

  it('requires an explicit archive confirmation and preserves cancellation', async () => {
    mocks.farms = [{ type:'Feature', geometry:{type:'Point',coordinates:[77,28]}, properties:{id:'f1',name:'North',area_hectares:1,created_at:''} }];
    mocks.deleteFarm.mockResolvedValue(undefined);
    const user = userEvent.setup();
    render(<MemoryRouter><FarmMap /></MemoryRouter>);
    await user.click(screen.getByRole('button', {name:'Archive North'}));
    expect(screen.getByRole('dialog', {name:'Archive North?'})).toBeInTheDocument();
    await user.click(screen.getByRole('button', {name:'Cancel'}));
    expect(mocks.deleteFarm).not.toHaveBeenCalled();
    await user.click(screen.getByRole('button', {name:'Archive North'}));
    await user.click(screen.getByRole('button', {name:'Archive field'}));
    expect(mocks.deleteFarm).toHaveBeenCalledWith('f1');
  });
  it('has no automated axe violations in the empty field state', async () => {
    const { container } = render(<MemoryRouter><FarmMap /></MemoryRouter>);
    const results = await axe.run(container, { rules: { 'color-contrast': { enabled: false } } });
    expect(results.violations).toEqual([]);
  });
});
