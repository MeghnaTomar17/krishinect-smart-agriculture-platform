import React, { useEffect, useMemo, useState } from 'react';
import { ConfirmDialog } from '../../components/common/ConfirmDialog';
import { Link } from 'react-router-dom';
import FarmMapContainer, { type MapMarker } from '../../components/maps/MapContainer';
import { useMap } from '../../hooks/useMap';
import { getErrorMessage } from '../../services/api';
import { mapService } from '../../services/mapService';
import type { GeoJSONFeature } from '../../types/map';
import { formatArea } from '../../utils/format';

const DEFAULT_CENTER: [number, number] = [20.5937, 78.9629];
const DEFAULT_ZOOM = 5;

function pointFromFeature(farm: GeoJSONFeature): [number, number] | null {
  if (farm.geometry.type !== 'Point') return null;
  const [lng, lat] = farm.geometry.coordinates as number[];
  return [lat, lng];
}

function boundaryFromFeature(farm: GeoJSONFeature): [number, number][] {
  if (farm.geometry.type === 'Point') return [];
  const polygons = farm.geometry.coordinates as number[][][] | number[][][][];
  const ring = farm.geometry.type === 'Polygon' ? (polygons as number[][][])[0] : (polygons as number[][][][])[0]?.[0];
  return (ring ?? []).slice(0, -1).map(([lng, lat]) => [lat, lng]);
}

function centerFromFeature(farm: GeoJSONFeature): [number, number] | null {
  const point = pointFromFeature(farm);
  if (point) return point;
  const points = boundaryFromFeature(farm);
  if (!points.length) return null;
  const latitudes = points.map(([lat]) => lat); const longitudes = points.map(([, lng]) => lng);
  return [(Math.min(...latitudes) + Math.max(...latitudes)) / 2, (Math.min(...longitudes) + Math.max(...longitudes)) / 2];
}

export default function FarmMap(): React.ReactElement {
  const { farms, loading, error, page, pages, total, refresh, setPage, createFarm, updateFarm, deleteFarm, importFarms } = useMap();
  const [editingFarmId, setEditingFarmId] = useState<string | null>(null);
  const [editingRevision, setEditingRevision] = useState<number | null>(null);
  const [name, setName] = useState('');
  const [areaHectares, setAreaHectares] = useState('');
  const [selectedPosition, setSelectedPosition] = useState<[number, number] | null>(null);
  const [formError, setFormError] = useState('');
  const [message, setMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [geometryMode, setGeometryMode] = useState<'Point' | 'Polygon'>('Point');
  const [drawingBoundary, setDrawingBoundary] = useState(false);
  const [boundaryPoints, setBoundaryPoints] = useState<[number, number][]>([]);
  const [selectedFarmId, setSelectedFarmId] = useState<string | null>(null);
  const [archivingId, setArchivingId] = useState<string | null>(null);
  const [archiveCandidate, setArchiveCandidate] = useState<{id:string;name:string}|null>(null);
  const [importing, setImporting] = useState(false);
  const [showLocations, setShowLocations] = useState(true);
  const [showBoundaries, setShowBoundaries] = useState(true);
  const [vertexLatitude, setVertexLatitude] = useState('');
  const [vertexLongitude, setVertexLongitude] = useState('');

  // An unsaved boundary is lost on reload, so ask before leaving.
  const hasDraft = drawingBoundary && boundaryPoints.length > 0;
  useEffect(() => {
    if (!hasDraft) return undefined;
    const warn = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = ''; };
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [hasDraft]);

  const moveVertex = (index: number, lat: number, lng: number) => {
    setBoundaryPoints((points) => points.map((point, position) => (position === index ? [lat, lng] : point)));
  };

  const editingFeature = farms.find((farm) => farm.properties.id === editingFarmId);
  // Vertex editing keeps one outer ring; a shape with holes or parts can only be redrawn.
  const canEditVertices = editingFeature?.geometry.type === 'Polygon'
    && (editingFeature.geometry.coordinates as number[][][]).length === 1;

  const markers: MapMarker[] = useMemo(
    () =>
      farms
        .filter((farm) => farm.geometry.type === 'Point' && showLocations)
        .map((farm) => {
          const [lng, lat] = farm.geometry.coordinates as number[];
          return {
            id: farm.properties.id,
            lat,
            lng,
            label: farm.properties.name,
          };
        }),
    [farms, showLocations],
  );

  const mapCenter =
    selectedPosition ??
    (farms.find((farm) => farm.properties.id === selectedFarmId) ? centerFromFeature(farms.find((farm) => farm.properties.id === selectedFarmId)!) : null) ??
    (markers[0] ? ([markers[0].lat, markers[0].lng] as [number, number]) : DEFAULT_CENTER);
  const mapZoom = markers.length > 0 || selectedPosition || selectedFarmId ? 10 : DEFAULT_ZOOM;

  const resetForm = () => {
    setEditingFarmId(null);
    setEditingRevision(null);
    setName('');
    setAreaHectares('');
    setSelectedPosition(null);
    setGeometryMode('Point');
    setBoundaryPoints([]);
    setDrawingBoundary(false);
    setSelectedFarmId(null);
    setVertexLatitude('');
    setVertexLongitude('');
    setFormError('');
  };

  const handleEdit = (farm: GeoJSONFeature) => {
    setEditingFarmId(farm.properties.id);
    setEditingRevision(farm.properties.revision ?? null);
    setSelectedFarmId(farm.properties.id);
    setName(farm.properties.name);
    setGeometryMode(farm.geometry.type === 'Point' ? 'Point' : 'Polygon');
    setBoundaryPoints(boundaryFromFeature(farm));
    setDrawingBoundary(false);
    setAreaHectares(
      farm.properties.area_hectares !== null ? String(farm.properties.area_hectares) : '',
    );
    setSelectedPosition(pointFromFeature(farm));
    setMessage('');
    setFormError('');
  };

  const handleMapClick = (lat: number, lng: number) => {
    if (geometryMode === 'Point') setSelectedPosition([lat, lng]);
    else if (drawingBoundary && boundaryPoints.length < 10_000) setBoundaryPoints((points) => [...points, [lat, lng]]);
  };

  const addBoundaryCoordinate = () => {
    const latitude = Number(vertexLatitude); const longitude = Number(vertexLongitude);
    if (!vertexLatitude || !vertexLongitude || !Number.isFinite(latitude) || !Number.isFinite(longitude) || latitude < -90 || latitude > 90 || longitude < -180 || longitude > 180) {
      setFormError('Enter a valid WGS84 latitude and longitude.');
      return;
    }
    if (geometryMode === 'Polygon' && boundaryPoints.length >= 10_000) { setFormError('A boundary can contain at most 10,000 positions.'); return; }
    if (geometryMode === 'Point') setSelectedPosition([latitude, longitude]);
    else setBoundaryPoints((points) => [...points, [latitude, longitude]]);
    setVertexLatitude(''); setVertexLongitude(''); setFormError('');
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (geometryMode === 'Point' && !selectedPosition) {
      setFormError('Click the map or enter coordinates to choose a field location.');
      return;
    }
    if (geometryMode === 'Polygon' && drawingBoundary && boundaryPoints.length < 3) {
      setFormError('Add at least three boundary points before saving.');
      return;
    }
    if (geometryMode === 'Polygon' && drawingBoundary && boundaryPoints.length > 10_000) {
      setFormError('A boundary can contain at most 10,000 positions.');
      return;
    }
    setSubmitting(true);
    setFormError('');
    setMessage('');
    try {
      const [lat, lng] = selectedPosition ?? [0, 0];
      let geojsonGeometry: GeoJSONFeature['geometry'] | undefined;
      if (geometryMode === 'Point') {
        geojsonGeometry = { type: 'Point', coordinates: [lng, lat] };
      } else if (drawingBoundary) {
        const ring = boundaryPoints.map(([pointLat, pointLng]) => [pointLng, pointLat]);
        ring.push([...ring[0]]);
        geojsonGeometry = { type: 'Polygon', coordinates: [ring] };
      }
      const payload = {
        name,
        area_hectares: geometryMode === 'Point' && areaHectares ? Number(areaHectares) : undefined,
      };
      const geojson = geojsonGeometry ? { type: 'Feature' as const, geometry: geojsonGeometry, properties: {} } : undefined;

      if (editingFarmId) {
        if (editingRevision === null) throw new Error("Field revision is unavailable. Reload and try again.");
        await updateFarm(editingFarmId, { ...payload, revision: editingRevision, ...(geojson ? { geojson } : {}) });
        setMessage('Field updated.');
      } else {
        if (!geojson) throw new Error('Choose a point or draw a field boundary before saving.');
        await createFarm({ ...payload, geojson });
        setMessage('Field saved.');
      }
      resetForm();
    } catch (err) {
      setFormError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const exportGeoJSON = async () => {
    setFormError('');
    try {
      const collection = await mapService.exportFarms();
      const blob = new Blob([JSON.stringify(collection, null, 2)], { type: 'application/geo+json' });
      const url = URL.createObjectURL(blob); const link = document.createElement('a');
      link.href = url; link.download = 'krishinect-fields.geojson'; link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) { setFormError(getErrorMessage(err)); }
  };

  const importGeoJSON = async (file?: File) => {
    if (!file) return;
    setImporting(true); setFormError(''); setMessage('');
    try {
      if (file.size > 10_000_000) throw new Error('GeoJSON files must be 10 MB or smaller.');
      const collection = JSON.parse(await file.text()) as { type?: string; features?: { type?: string; geometry?: { type?: string; coordinates?: unknown }; properties?: Record<string, unknown> }[] };
      if (collection.type !== 'FeatureCollection' || !Array.isArray(collection.features) || collection.features.length < 1 || collection.features.length > 100) throw new Error('Choose a GeoJSON FeatureCollection containing 1 to 100 fields.');
      const features = collection.features.map((feature) => {
        if (feature.type !== 'Feature' || !feature.geometry) throw new Error('Every imported feature must contain a valid geometry.');
        if (typeof feature.properties?.name !== 'string' || !feature.properties.name.trim()) throw new Error('Every imported field needs a nonempty name property.');
        return { type: 'Feature' as const, geometry: feature.geometry as GeoJSONFeature['geometry'], properties: { ...feature.properties, id: '', name: feature.properties.name.trim(), area_hectares: null, created_at: '' } };
      });
      await importFarms(features);
      setMessage(`${features.length} field${features.length === 1 ? '' : 's'} imported.`);
    } catch (err) { setFormError(err instanceof Error ? err.message : getErrorMessage(err)); }
    finally { setImporting(false); }
  };

  const handleDelete = async (farmId: string) => {
    setArchiveCandidate(null);
    setArchivingId(farmId);
    setFormError(''); setMessage('');
    try {
      await deleteFarm(farmId);
      if (editingFarmId === farmId) resetForm();
      setMessage('Field archived.');
    } catch (err) {
      setFormError(getErrorMessage(err));
    } finally { setArchivingId(null); }
  };

  return (
    <div className="page map-page farm-management-page terrain-gis">
      <header className="page-header"><div><p className="eyebrow">YOUR LAND</p><h1>Field map</h1><p className="page-subtitle">Draw and edit field boundaries. Coordinates use WGS84 (EPSG:4326).</p></div><div className="farm-data-actions"><button type="button" className="ui-button ui-button--secondary" onClick={() => void exportGeoJSON()} disabled={!total}>Export GeoJSON</button><label className="ui-button ui-button--secondary import-geojson">{importing ? 'Importing…' : 'Import GeoJSON'}<input type="file" accept=".json,.geojson,application/geo+json,application/json" disabled={importing} onChange={(event) => { void importGeoJSON(event.target.files?.[0]); event.currentTarget.value = ''; }} /></label></div></header>
      {archiveCandidate && <ConfirmDialog title={`Archive ${archiveCandidate.name}?`} description="Its history is kept and you can restore it from Farms and fields." confirmLabel="Archive field" onCancel={() => setArchiveCandidate(null)} onConfirm={() => void handleDelete(archiveCandidate.id)} />}
      {(error || formError) && <div className="form-error" role="alert">{error ?? formError}</div>}
      {message && <div className="form-success" role="status">{message}</div>}

      <div className="map-layout">
        <section className="map-workspace" aria-label="Field mapping workspace">
          <div className="map-workspace-toolbar">
            <div><strong>{editingFarmId ? 'Editing field' : geometryMode === 'Polygon' && drawingBoundary ? 'Draw boundary' : 'Field locations'}</strong><span>{geometryMode === 'Polygon' && drawingBoundary ? `${boundaryPoints.length} corners · minimum 3` : 'Select a saved field or click the map to place a point.'}</span></div>
            <Link className="ui-button ui-button--secondary" to="/farms">Field records</Link>
          </div>
        <FarmMapContainer
          center={mapCenter}
          zoom={mapZoom}
          markers={markers}
          selectedPosition={selectedPosition}
          onMapClick={handleMapClick}
          farms={farms}
          selectedFarmId={selectedFarmId}
          boundaryPoints={boundaryPoints}
          onVertexMove={moveVertex}
          interactionMode={geometryMode === 'Polygon' && drawingBoundary ? 'boundary' : geometryMode === 'Point' ? 'point' : 'none'}
          fitToMarkers={!selectedPosition && !selectedFarmId && farms.length > 0}
          showLocations={showLocations}
          showBoundaries={showBoundaries}
        />
          <div className="map-workspace-controls">
          <fieldset className="map-layer-control"><legend>Map layers</legend><label><input type="checkbox" checked={showLocations} onChange={(event) => setShowLocations(event.target.checked)} /> Field points</label><label><input type="checkbox" checked={showBoundaries} onChange={(event) => setShowBoundaries(event.target.checked)} /> Field boundaries</label></fieldset>
          <div className="map-legend" aria-label="Map legend"><span><i className="legend-point"/>Field point</span><span><i className="legend-boundary"/>Field boundary</span></div>
          </div>
        </section>

        <div className="map-sidebar">
          <form className="profile-form farm-editor" onSubmit={handleSubmit}>
            <h2>{editingFarmId ? 'Edit field' : 'Add a field'}</h2>
            <p className="meta-text">Draw a field boundary, or mark a single point.</p>
            <label>
              Name
              <input type="text" maxLength={255} value={name} onChange={(e) => setName(e.target.value)} required />
            </label>
            <label>Map geometry
              <select value={geometryMode} disabled={!!editingFarmId} onChange={(event) => { setGeometryMode(event.target.value as 'Point' | 'Polygon'); setSelectedPosition(null); setBoundaryPoints([]); setVertexLatitude(''); setVertexLongitude(''); setDrawingBoundary(event.target.value === 'Polygon'); }}><option value="Point">Point location</option><option value="Polygon">Field boundary</option></select>
            </label>
            {geometryMode === 'Point' && <label>
              Area (hectares)
              <input type="number" min="0" step="0.01" value={areaHectares} onChange={(e) => setAreaHectares(e.target.value)} />
            </label>}
            {geometryMode === 'Point' && <div className="boundary-coordinate-entry"><label>Latitude<input type="number" min="-90" max="90" step="any" value={vertexLatitude} onChange={event => setVertexLatitude(event.target.value)} /></label><label>Longitude<input type="number" min="-180" max="180" step="any" value={vertexLongitude} onChange={event => setVertexLongitude(event.target.value)} /></label><button type="button" className="secondary-button" onClick={addBoundaryCoordinate}>Set point coordinates</button></div>}
            {geometryMode === 'Point' && selectedPosition && (
              <p className="meta-text">
                Selected: {selectedPosition[0].toFixed(5)}, {selectedPosition[1].toFixed(5)}
              </p>
            )}
            {geometryMode === 'Polygon' && <div className="boundary-editor"><p className="meta-text">{drawingBoundary ? `Tap or click map, or enter coordinates, to add boundary points (${boundaryPoints.length}/10,000).` : `${boundaryPoints.length} boundary points saved.`}</p>{editingFarmId && !drawingBoundary && canEditVertices && <button type="button" className="secondary-button" onClick={() => setDrawingBoundary(true)}>Edit corner points</button>}{editingFarmId && !drawingBoundary && <button type="button" className="secondary-button" onClick={() => { setBoundaryPoints([]); setDrawingBoundary(true); }}>Draw again</button>}{drawingBoundary && <><div className="boundary-coordinate-entry"><label>Latitude<input type="number" min="-90" max="90" step="any" value={vertexLatitude} onChange={(event) => setVertexLatitude(event.target.value)} /></label><label>Longitude<input type="number" min="-180" max="180" step="any" value={vertexLongitude} onChange={(event) => setVertexLongitude(event.target.value)} /></label><button type="button" className="secondary-button" onClick={addBoundaryCoordinate}>Add coordinate</button></div><div className="action-row"><button type="button" className="secondary-button" onClick={() => setBoundaryPoints((points) => points.slice(0, -1))} disabled={!boundaryPoints.length}>Undo point</button><button type="button" className="secondary-button" onClick={() => setBoundaryPoints([])} disabled={!boundaryPoints.length}>Clear points</button></div></> }{drawingBoundary && boundaryPoints.length > 0 && boundaryPoints.length <= 200 && <><p className="meta-text">Drag a corner on the map to move it, or remove it here.</p><ol className="vertex-list">{boundaryPoints.map(([lat, lng], index) => <li key={index}><span>{lat.toFixed(5)}, {lng.toFixed(5)}</span><button type="button" className="text-button" aria-label={`Remove point ${index + 1}`} onClick={() => setBoundaryPoints((points) => points.filter((_, position) => position !== index))}>Remove</button></li>)}</ol></>}<p className="meta-text">The server checks closed rings, valid WGS84 coordinates and polygon topology before saving. Boundary area is calculated from the parcel.</p></div>}
            <div className="action-row">
              <button type="submit" disabled={submitting}>
                {submitting ? 'Saving...' : editingFarmId ? 'Save field changes' : 'Save field'}
              </button>
              {editingFarmId && (
                <button type="button" className="secondary-button" onClick={resetForm}>
                  Cancel edit
                </button>
              )}
            </div>
          </form>

          <section className="farm-list">
            <div className="farm-list-heading"><div><p className="eyebrow">YOUR LAND</p><h2>Saved fields</h2></div><div className="farm-list-refresh"><span>{total} field{total === 1 ? '' : 's'}</span><button type="button" className="secondary-button" onClick={() => void refresh()} disabled={loading}>Refresh</button></div></div>
            {loading ? (
              <div className="farm-loading" role="status">Loading your fields…</div>
            ) : farms.length === 0 ? (
              <p className="empty-state">No fields yet.</p>
            ) : (
              farms.map((farm) => (
                <article
                  key={farm.properties.id}
                  className={`farm-list-item ${editingFarmId === farm.properties.id ? 'active' : ''}`}
                >
                  <button type="button" className="farm-select" onClick={() => { setSelectedFarmId(farm.properties.id); setSelectedPosition(pointFromFeature(farm)); }} aria-pressed={selectedFarmId === farm.properties.id}>
                    <span><strong>{farm.properties.name}</strong><small>{farm.geometry.type}</small></span><span className="farm-select-arrow" aria-hidden="true">↗</span>
                  </button>
                  <div className="farm-list-detail">
                    {farm.properties.area_hectares !== null && (
                      <p className="meta-text">{formatArea(null, Number(farm.properties.area_hectares))}</p>
                    )}
                    <Link to={`/fields/${farm.properties.id}`} aria-label={`Open ${farm.properties.name} records`}>Open records</Link>
                  </div>
                  <div className="farm-list-actions">
                    <button type="button" className="secondary-button" onClick={() => handleEdit(farm)} aria-label={`Edit ${farm.properties.name}`}>
                      Edit
                    </button>
                    <button
                      type="button"
                      className="danger-button"
                      aria-label={`Archive ${farm.properties.name}`}
                      disabled={archivingId !== null}
                      onClick={() => setArchiveCandidate({id:farm.properties.id,name:farm.properties.name})}
                    >
                      Archive
                    </button>
                  </div>
                </article>
              ))
            )}
          </section>
          {pages > 1 && <nav className="farm-pagination" aria-label="Field pages"><button type="button" className="secondary-button" disabled={page <= 1 || loading} onClick={() => setPage(page - 1)}>Previous</button><span>Page {page} of {pages} · {total} fields</span><button type="button" className="secondary-button" disabled={page >= pages || loading} onClick={() => setPage(page + 1)}>Next</button></nav>}
        </div>
      </div>
    </div>
  );
}
