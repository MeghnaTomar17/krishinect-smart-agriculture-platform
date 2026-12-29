import type { ReactNode } from 'react';
import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import L from 'leaflet';
import FarmMapContainer, { ObservationViewport, type MapMarker } from './MapContainer';

const map = vi.hoisted(() => ({ setView: vi.fn(), fitBounds: vi.fn() }));
vi.mock('react-leaflet', () => ({
  useMap: () => map,
  useMapEvents: () => undefined,
  MapContainer: ({ children }: { children: ReactNode }) => <div>{children}</div>,
  Marker: ({ position, icon, children }: { position: [number,number]; icon?: L.Icon; children?: ReactNode }) => (
    <div data-testid="marker" data-position={position.join(',')} data-icon={icon?.options.iconUrl}>{children}</div>
  ),
  Popup: ({ children }: { children: ReactNode }) => <div>{children}</div>,
  TileLayer: ({ attribution }: { attribution: string }) => <div>{attribution}</div>,
  Polygon: () => null,
  Polyline: () => null,
}));

const first: MapMarker = { id:'one', lat:23, lng:77, label:'Apple – scab', details:{confidence:'79.6% (uncalibrated)',observedAt:'28 Dec 2026, 10:00 am'} };
const second: MapMarker = { id:'two', lat:24, lng:75, label:'Wheat – healthy' };

describe('Disease observation viewport and markers', () => {
  beforeEach(()=>vi.clearAllMocks());

  it('re-centers when a saved marker arrives after initial map mounting', () => {
    const {rerender}=render(<ObservationViewport markers={[]} center={[0,0]} zoom={2}/>);
    expect(map.setView).toHaveBeenLastCalledWith([0,0],2,{animate:false});
    rerender(<ObservationViewport markers={[first]} center={[0,0]} zoom={2}/>);
    expect(map.setView).toHaveBeenLastCalledWith([23,77],15,{animate:false});
    expect(map.fitBounds).not.toHaveBeenCalled();
  });

  it('fits all saved points in latitude-longitude order and re-centers after filtering', () => {
    const {rerender}=render(<ObservationViewport markers={[first,second]} center={[18,73]} zoom={12}/>);
    const [bounds, options]=map.fitBounds.mock.calls[0] as [L.LatLngBounds, L.FitBoundsOptions];
    expect(bounds.getSouthWest().lat).toBe(23);
    expect(bounds.getSouthWest().lng).toBe(75);
    expect(bounds.getNorthEast().lat).toBe(24);
    expect(bounds.getNorthEast().lng).toBe(77);
    expect(options).toEqual({padding:[30,30],maxZoom:15,animate:false});
    rerender(<ObservationViewport markers={[second]} center={[18,73]} zoom={12}/>);
    expect(map.setView).toHaveBeenLastCalledWith([24,75],15,{animate:false});
  });

  it('renders saved marker with explicit icon, popup details and attribution; saved observations win over the selected field', () => {
    render(<FarmMapContainer center={[18,73]} zoom={12} markers={[first]} selectedFarmId="farm" observationViewport/>);
    expect(screen.getByTestId('marker')).toHaveAttribute('data-position','23,77');
    expect(screen.getByTestId('marker').getAttribute('data-icon')).toBeTruthy();
    expect(screen.getByText(/Apple – scab/)).toHaveTextContent('Model confidence: 79.6% (uncalibrated)');
    expect(screen.getByText(/Apple – scab/)).toHaveTextContent('Observation saved: 28 Dec 2026, 10:00 am');
    expect(screen.getByText(/OpenStreetMap/)).toBeInTheDocument();
    expect(map.setView).toHaveBeenCalledTimes(1);
    expect(map.setView).toHaveBeenLastCalledWith([23,77],15,{animate:false});
  });
});
