import { lazy, Suspense, useState } from 'react';
import { Link } from 'react-router-dom';
import type { Field } from '../../types/field';
import type { GeoJSONFeature } from '../../types/map';
import { formatArea } from '../../utils/format';

const Map = lazy(() => import('../maps/MapContainer'));

export function fieldCenter(field: Field): [number, number] | null {
  const geometry = field.geometry;
  if (!geometry) return null;
  const coordinates = geometry.coordinates;
  let point: unknown = coordinates;
  const levels = geometry.type === 'Point' ? 0 : geometry.type === 'Polygon' ? 2 : geometry.type === 'MultiPolygon' ? 3 : -1;
  if (levels < 0) return null;
  for (let i = 0; i < levels; i++) point = Array.isArray(point) ? point[0] : null;
  if (!Array.isArray(point) || point.length < 2) return null;
  const [lng, lat] = point;
  return typeof lng === 'number' && typeof lat === 'number' && Number.isFinite(lng) && Number.isFinite(lat) && Math.abs(lng) <= 180 && Math.abs(lat) <= 90 ? [lat, lng] : null;
}

export default function FieldOverviewMap({ fields, total, loading, selectedId, onSelect }: { fields: Field[] | null; total: number | null; loading: boolean; selectedId: string; onSelect: (id: string) => void }) {
  const [open, setOpen] = useState(false);
  const current = fields?.find(field => field.id === selectedId) ?? fields?.[0];
  const center = current ? fieldCenter(current) : null;
  const feature: GeoJSONFeature | null = current && center ? { type: 'Feature', geometry: current.geometry, properties: { id: current.id, name: current.name, area_hectares: current.area_hectares, revision: current.revision, created_at: current.updated_at } } : null;
  const markers = current && center && current.geometry.type === 'Point' ? [{ id: current.id, lat: center[0], lng: center[1], label: current.name }] : [];
  // Present the existing formatted values independently; the shared area calculation is unchanged.
  const areaValues = current ? formatArea(current.area_sq_m, current.area_hectares).split(' · ') : [];
  return <section className="terrain-field-overview" aria-label="Field map preview">
    <div className="terrain-field-canvas">{open && center && feature ? <Suspense fallback={<p role="status">Loading field map.</p>}><Map key={feature.properties.id} center={center} zoom={14} markers={markers} farms={[feature]} fitToMarkers interactionMode="none"/></Suspense> : <div className="terrain-field-welcome"><p className="terrain-kicker">Field workspace</p><h2>{loading ? 'Loading your land' : current ? 'Your farm, in perspective.' : fields ? 'Start with your first field.' : 'Field data unavailable.'}</h2><p>{current ? 'Preview the saved geometry or open the field editor to manage boundaries.' : fields ? 'Draw a boundary or save a field location to begin building your farm records.' : 'Refresh the overview to retry your field data.'}</p>{center && <button type="button" className="terrain-action terrain-action--sprout" onClick={()=>setOpen(true)}>Show field map preview</button>}<Link className="terrain-action terrain-action--outline" to="/maps">{current ? 'Open field workspace' : 'Map a field'}</Link></div>}{open && center && <button type="button" className="terrain-map-close secondary-button" onClick={()=>setOpen(false)}>Hide preview</button>}</div>
    <aside className="terrain-field-inspector"><p className="terrain-kicker">Your land{total !== null ? ` · ${total} fields` : ''}</p><h2>{current?.name ?? 'Field context'}</h2>{fields && fields.length > 0 && <label>Saved field<select value={current?.id ?? ''} onChange={event=>onSelect(event.target.value)}>{fields.map(field=><option key={field.id} value={field.id}>{field.name}</option>)}</select></label>}{current && <><p className="terrain-measure">{areaValues.map((value,index)=><span key={value} className={index === 0 && areaValues.length > 1 ? 'terrain-measure-primary' : 'terrain-measure-secondary'}>{value}</span>)}</p><Link to={`/fields/${current.id}`}>View field records</Link></>}<p className="meta-text">Opening a map preview may share the viewed area with the OpenStreetMap tile provider. No preview is loaded automatically.</p><div className="terrain-field-shortcuts"><Link to="/crop-recommendation">Crop advice <span aria-hidden="true">↗</span></Link><Link to="/disease-detection">Plant health <span aria-hidden="true">↗</span></Link><Link to="/irrigation-intelligence">Soil moisture <span aria-hidden="true">↗</span></Link></div></aside>
  </section>;
}
