import L from 'leaflet';
import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png';
import markerIcon from 'leaflet/dist/images/marker-icon.png';
import markerShadow from 'leaflet/dist/images/marker-shadow.png';
import React, { useEffect } from 'react';
import {
  MapContainer as LeafletMap,
  Marker,
  Popup,
  TileLayer,
  useMap,
  useMapEvents,
} from 'react-leaflet';

import 'leaflet/dist/leaflet.css';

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
}

interface FarmMapContainerProps {
  center: [number, number];
  zoom: number;
  markers: MapMarker[];
  selectedPosition?: [number, number] | null;
  onMapClick?: (lat: number, lng: number) => void;
  fitToMarkers?: boolean;
}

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

export function FitBounds({ markers }: { markers: MapMarker[] }): null {
  const map = useMap();
  useEffect(() => {
    if (markers.length === 0) return;
    const bounds = L.latLngBounds(markers.map((marker) => [marker.lat, marker.lng]));
    map.fitBounds(bounds, { padding: [30, 30] });
  }, [map, markers]);
  return null;
}

export default function FarmMapContainer({
  center,
  zoom,
  markers,
  selectedPosition,
  onMapClick,
  fitToMarkers = false,
}: FarmMapContainerProps): React.ReactElement {
  return (
    <div className="map-container">
      <LeafletMap center={center} zoom={zoom} className="leaflet-map">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <MapClickHandler onMapClick={onMapClick} />
        {fitToMarkers && markers.length > 0 && <FitBounds markers={markers} />}
        {markers.map((marker) => (
          <Marker key={marker.id} position={[marker.lat, marker.lng]}>
            <Popup>{marker.label}</Popup>
          </Marker>
        ))}
        {selectedPosition && (
          <Marker position={selectedPosition}>
            <Popup>New farm location</Popup>
          </Marker>
        )}
      </LeafletMap>
    </div>
  );
}
