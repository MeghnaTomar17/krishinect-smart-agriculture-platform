import L from 'leaflet';
import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png';
import markerIcon from 'leaflet/dist/images/marker-icon.png';
import markerShadow from 'leaflet/dist/images/marker-shadow.png';
import React, { useEffect } from 'react';
import {
  MapContainer as LeafletMap,
  Marker,
  Polygon,
  Polyline,
  Popup,
  TileLayer,
  useMap,
  useMapEvents,
} from 'react-leaflet';

import 'leaflet/dist/leaflet.css';
import type { GeoJSONFeature } from '../../types/map';

L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
});

export interface MapMarker {
  id: string;
  lat: number;
  lng: number;
  label: string;
  details?: { confidence: string; observedAt: string };
}

interface FarmMapContainerProps {
  center: [number, number];
  zoom: number;
  markers: MapMarker[];
  selectedPosition?: [number, number] | null;
  onMapClick?: (lat: number, lng: number) => void;
  fitToMarkers?: boolean;
  /** Fit saved observations instead of the general farm boundary viewport. */
  observationViewport?: boolean;
  farms?: GeoJSONFeature[];
  selectedFarmId?: string | null;
  boundaryPoints?: [number, number][];
  onVertexMove?: (index: number, lat: number, lng: number) => void;
  interactionMode?: 'point' | 'boundary' | 'none';
  showLocations?: boolean;
  showBoundaries?: boolean;
}

const vertexIcon = L.divIcon({ className: 'vertex-handle', iconSize: [18, 18], iconAnchor: [9, 9] });
// Explicit asset URLs avoid Leaflet Default's automatic imagePath prefixing
// of Vite-generated (including inlined) URLs.
const observationIcon = L.icon({ iconUrl: markerIcon, iconRetinaUrl: markerIcon2x, shadowUrl: markerShadow,
  iconSize: [25, 41], iconAnchor: [12, 41], popupAnchor: [1, -34], shadowSize: [41, 41] });

function MapClickHandler({
  onMapClick,
}: {
  onMapClick?: (lat: number, lng: number) => void;
}): null {
  useMapEvents({
    click(event) {
      onMapClick?.(event.latlng.lat, event.latlng.lng);
    },
  });
  return null;
}

export function ObservationViewport({ markers, center, zoom }: { markers: MapMarker[]; center: [number, number]; zoom: number }): null {
  const map = useMap();
  const [latitude, longitude] = center;
  useEffect(() => {
    if (markers.length === 0) {
      map.setView([latitude, longitude], zoom, { animate: false });
    } else if (markers.length === 1) {
      map.setView([markers[0].lat, markers[0].lng], 15, { animate: false });
    } else {
      const bounds = L.latLngBounds(markers.map((marker) => [marker.lat, marker.lng]));
      map.fitBounds(bounds, { padding: [30, 30], maxZoom: 15, animate: false });
    }
  }, [map, markers, latitude, longitude, zoom]);
  return null;
}

function coordinatePositions(value: unknown): [number, number][] {
  if (!Array.isArray(value)) return [];
  if (value.length === 2 && typeof value[0] === 'number' && typeof value[1] === 'number') return [[value[1], value[0]]];
  return value.flatMap(coordinatePositions);
}

function FitFarmBounds({ farms, active }: { farms: GeoJSONFeature[]; active: boolean }): null {
  const map = useMap();
  useEffect(() => {
    if (!active || !farms.length) return;
    const positions = farms.flatMap((farm) => coordinatePositions(farm.geometry.coordinates));
    if (positions.length) map.fitBounds(L.latLngBounds(positions), { padding: [28, 28], maxZoom: 12 });
  }, [active, farms, map]);
  return null;
}

function MapViewController({ center, zoom, active }: { center: [number, number]; zoom: number; active: boolean }): null {
  const map = useMap();
  useEffect(() => {
    if (active) map.setView(center, zoom, { animate: false });
  }, [active, center, map, zoom]);
  return null;
}

export default function FarmMapContainer({
  center,
  zoom,
  markers,
  selectedPosition,
  onMapClick,
  fitToMarkers = false,
  observationViewport = false,
  farms = [],
  selectedFarmId = null,
  boundaryPoints = [],
  onVertexMove,
  interactionMode = 'point',
  showLocations = true,
  showBoundaries = true,
}: FarmMapContainerProps): React.ReactElement {
  return (
    <div className="map-container">
      <LeafletMap center={center} zoom={zoom} className="leaflet-map">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <MapClickHandler onMapClick={onMapClick} />
        <FitFarmBounds farms={farms} active={!observationViewport && fitToMarkers && !selectedFarmId && !selectedPosition} />
        <MapViewController center={center} zoom={zoom} active={!observationViewport && (!!selectedFarmId || !!selectedPosition)} />
        {observationViewport && <ObservationViewport markers={markers} center={center} zoom={zoom} />}
        {showLocations && markers.map((marker) => (
          <Marker key={marker.id} position={[marker.lat, marker.lng]} {...(observationViewport ? { icon: observationIcon, title: marker.label } : {})}>
            <Popup>{marker.label}{marker.details && <><br />Model confidence: {marker.details.confidence}<br />Observation saved: {marker.details.observedAt}</>}</Popup>
          </Marker>
        ))}
        {showLocations && selectedPosition && (
          <Marker position={selectedPosition} {...(observationViewport ? { icon: observationIcon, title: 'Selected observation location (form)' } : {})}>
            <Popup>{observationViewport ? 'Selected observation location (form)' : selectedFarmId ? 'Selected farm location' : 'New farm location'}</Popup>
          </Marker>
        )}
        {showBoundaries && farms.filter((farm) => farm.geometry.type !== 'Point').map((farm) => {
          const coordinates = farm.geometry.coordinates as number[][][] | number[][][][];
          const positions = farm.geometry.type === 'Polygon'
            ? (coordinates as number[][][]).map((ring) => ring.map(([lng, lat]) => [lat, lng] as [number, number]))
            : (coordinates as number[][][][]).map((polygon) => polygon.map((ring) => ring.map(([lng, lat]) => [lat, lng] as [number, number])));
          return <Polygon key={farm.properties.id} positions={positions as never} pathOptions={{ color: farm.properties.id === selectedFarmId ? '#d88c36' : '#3e7750', fillColor: farm.properties.id === selectedFarmId ? '#edb15c' : '#78a86f', fillOpacity: farm.properties.id === selectedFarmId ? 0.28 : 0.18, weight: farm.properties.id === selectedFarmId ? 3 : 2 }}><Popup>{farm.properties.name}</Popup></Polygon>;
        })}
        {interactionMode === 'boundary' && boundaryPoints.length > 0 && boundaryPoints.length < 3 && <Polyline positions={boundaryPoints} pathOptions={{ color: '#cf812b', dashArray: '6 5' }} />}
        {interactionMode === 'boundary' && boundaryPoints.length >= 3 && <Polygon positions={boundaryPoints} pathOptions={{ color: '#cf812b', dashArray: '6 5', fillOpacity: 0.15 }} />}
        {interactionMode === 'boundary' && onVertexMove && boundaryPoints.length <= 200 && boundaryPoints.map((position, index) => (
          <Marker
            key={index}
            position={position}
            icon={vertexIcon}
            draggable
            title={`Boundary point ${index + 1}`}
            eventHandlers={{ dragend: (event) => { const next = (event.target as L.Marker).getLatLng(); onVertexMove(index, next.lat, next.lng); } }}
          />
        ))}
      </LeafletMap>
    </div>
  );
}
