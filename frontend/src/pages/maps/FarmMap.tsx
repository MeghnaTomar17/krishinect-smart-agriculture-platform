import React, { useMemo, useState } from 'react';
import FarmMapContainer, { type MapMarker } from '../../components/maps/MapContainer';
import { useMap } from '../../hooks/useMap';
import { getErrorMessage } from '../../services/api';
import type { GeoJSONFeature } from '../../types/map';

const DEFAULT_CENTER: [number, number] = [20.5937, 78.9629];
const DEFAULT_ZOOM = 5;

function pointFromFeature(farm: GeoJSONFeature): [number, number] | null {
  if (farm.geometry.type !== 'Point') return null;
  const [lng, lat] = farm.geometry.coordinates as number[];
  return [lat, lng];
}

export default function FarmMap(): React.ReactElement {
  const { farms, loading, error, createFarm, updateFarm, deleteFarm } = useMap();
  const [editingFarmId, setEditingFarmId] = useState<string | null>(null);
  const [name, setName] = useState('');
  const [areaHectares, setAreaHectares] = useState('');
  const [selectedPosition, setSelectedPosition] = useState<[number, number] | null>(null);
  const [formError, setFormError] = useState('');
  const [message, setMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const markers: MapMarker[] = useMemo(
    () =>
      farms
        .filter((farm) => farm.geometry.type === 'Point')
        .map((farm) => {
          const [lng, lat] = farm.geometry.coordinates as number[];
          return {
            id: farm.properties.id,
            lat,
            lng,
            label: farm.properties.name,
          };
        }),
    [farms],
  );

  const mapCenter =
    selectedPosition ??
    (markers[0] ? ([markers[0].lat, markers[0].lng] as [number, number]) : DEFAULT_CENTER);
  const mapZoom = markers.length > 0 || selectedPosition ? 10 : DEFAULT_ZOOM;

  const resetForm = () => {
    setEditingFarmId(null);
    setName('');
    setAreaHectares('');
    setSelectedPosition(null);
    setFormError('');
  };

  const handleEdit = (farm: GeoJSONFeature) => {
    setEditingFarmId(farm.properties.id);
    setName(farm.properties.name);
    setAreaHectares(
      farm.properties.area_hectares !== null ? String(farm.properties.area_hectares) : '',
    );
    setSelectedPosition(pointFromFeature(farm));
    setMessage('');
    setFormError('');
  };

  const handleMapClick = (lat: number, lng: number) => {
    setSelectedPosition([lat, lng]);
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!selectedPosition) {
      setFormError('Click the map to choose a farm location.');
      return;
    }
    setSubmitting(true);
    setFormError('');
    setMessage('');
    try {
      const [lat, lng] = selectedPosition;
      const payload = {
        name,
        area_hectares: areaHectares ? Number(areaHectares) : undefined,
        geojson: {
          type: 'Feature' as const,
          geometry: { type: 'Point' as const, coordinates: [lng, lat] },
          properties: {},
        },
      };

      if (editingFarmId) {
        await updateFarm(editingFarmId, payload);
        setMessage('Farm location updated.');
      } else {
        await createFarm(payload);
        setMessage('Farm location saved.');
      }
      resetForm();
    } catch (err) {
      setFormError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (farmId: string) => {
    if (!window.confirm('Delete this farm location?')) return;
    try {
      await deleteFarm(farmId);
      if (editingFarmId === farmId) resetForm();
      setMessage('Farm location deleted.');
    } catch (err) {
      setFormError(getErrorMessage(err));
    }
  };

  return (
    <div className="page map-page">
      <h1>Farm Map</h1>
      <p className="page-subtitle">Save and manage your farm locations (PostGIS + Leaflet)</p>
      {(error || formError) && <div className="form-error">{error ?? formError}</div>}
      {message && <div className="form-success">{message}</div>}

      <div className="map-layout">
        <FarmMapContainer
          center={mapCenter}
          zoom={mapZoom}
          markers={markers}
          selectedPosition={selectedPosition}
          onMapClick={handleMapClick}
          fitToMarkers={!selectedPosition && markers.length > 0}
        />

        <div className="map-sidebar">
          <form className="profile-form" onSubmit={handleSubmit}>
            <h2>{editingFarmId ? 'Edit farm location' : 'Add farm location'}</h2>
            <p className="meta-text">Click the map to drop a pin, then save.</p>
            <label>
              Name
              <input type="text" value={name} onChange={(e) => setName(e.target.value)} required />
            </label>
            <label>
              Area (hectares)
              <input
                type="number"
                min="0"
                step="0.01"
                value={areaHectares}
                onChange={(e) => setAreaHectares(e.target.value)}
              />
            </label>
            {selectedPosition && (
              <p className="meta-text">
                Selected: {selectedPosition[0].toFixed(5)}, {selectedPosition[1].toFixed(5)}
              </p>
            )}
            <div className="action-row">
              <button type="submit" disabled={submitting}>
                {submitting ? 'Saving...' : editingFarmId ? 'Update location' : 'Save location'}
              </button>
              {editingFarmId && (
                <button type="button" className="secondary-button" onClick={resetForm}>
                  Cancel edit
                </button>
              )}
            </div>
          </form>

          <section className="farm-list">
            <h2>Saved farms</h2>
            {loading ? (
              <p className="meta-text">Loading farms...</p>
            ) : farms.length === 0 ? (
              <p className="empty-state">No farm locations saved yet.</p>
            ) : (
              farms.map((farm) => (
                <div
                  key={farm.properties.id}
                  className={`farm-list-item ${editingFarmId === farm.properties.id ? 'active' : ''}`}
                >
                  <div>
                    <strong>{farm.properties.name}</strong>
                    {farm.properties.area_hectares !== null && (
                      <p className="meta-text">{farm.properties.area_hectares} hectares</p>
                    )}
                  </div>
                  <div className="farm-list-actions">
                    <button type="button" className="secondary-button" onClick={() => handleEdit(farm)}>
                      Edit
                    </button>
                    <button
                      type="button"
                      className="danger-button"
                      onClick={() => void handleDelete(farm.properties.id)}
                    >
                      Delete
                    </button>
                  </div>
                </div>
              ))
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
