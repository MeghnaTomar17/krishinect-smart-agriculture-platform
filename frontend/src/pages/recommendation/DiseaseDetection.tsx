import React, { FormEvent, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { FieldContextSelect, SavedNotice } from '../../components/fields/FieldContextSelect';
import { PredictionList } from '../../components/fields/PredictionList';
import { ErrorNotice, Loading } from '../../components/common/States';
import FarmMapContainer, { type MapMarker } from '../../components/maps/MapContainer';
import { diseaseService, type DiseaseResult } from '../../services/diseaseService';
import { fieldService } from '../../services/fieldService';
import { mapService } from '../../services/mapService';
import { knowledgeService } from '../../services/adminService';
import { getErrorMessage } from '../../services/api';
import type { PredictionRecord, Field } from '../../types/field';
import type { KnowledgeSearchResult } from '../../types/platform';
import { formatDateTime } from '../../utils/format';

const MAX_BYTES = 5 * 1024 * 1024;
const readable = (value: string) => value.replace(/_/g, ' ');
export function diseaseMarkers(items: PredictionRecord[], fieldId = ''): MapMarker[] {
  return items.flatMap(record => {
    const { latitude, longitude } = record.input_snapshot;
    const prediction = record.result.prediction as { crop?: string; disease?: string; confidence?: number } | undefined;
    if (record.module_id !== 'M03' || (fieldId && record.field_id !== fieldId) ||
        typeof latitude !== 'number' || typeof longitude !== 'number' || !Number.isFinite(latitude) || !Number.isFinite(longitude) ||
        Math.abs(latitude) > 90 || Math.abs(longitude) > 180) return [];
    const confidence = record.confidence ?? prediction?.confidence;
    return [{ id: record.id, lat: latitude, lng: longitude,
      label: `${readable(prediction?.crop ?? 'Unknown crop')} – ${readable(prediction?.disease ?? 'Unknown disease')}`,
      details: {
        confidence: typeof confidence === 'number' && Number.isFinite(confidence) && confidence >= 0 && confidence <= 1 ? `${(confidence * 100).toFixed(1)}% (uncalibrated)` : 'Not recorded',
        observedAt: Number.isFinite(Date.parse(record.created_at)) ? formatDateTime(record.created_at) : 'Not recorded',
      } }];
  });
}

export default function DiseaseDetection(): React.ReactElement {
  const [params] = useSearchParams();
  const [fieldId, setFieldId] = useState(params.get('field_id') ?? '');
  const [field, setField] = useState<Field | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState('');
  const [lat, setLat] = useState(''); const [lng, setLng] = useState('');
  const [geo, setGeo] = useState(false); const [showMap, setShowMap] = useState(false);
  const [gradcam, setGradcam] = useState(true);
  const [busy, setBusy] = useState(false); const [progress, setProgress] = useState(0);
  const [error, setError] = useState('');
  const [result, setResult] = useState<DiseaseResult | null>(null);
  const [save, setSave] = useState<{fieldId: string; recordId?: string; historyStatus?: string; observationLocation: [number,number] | null} | null>(null);
  const [history, setHistory] = useState<PredictionRecord[]>([]); const [historyError, setHistoryError] = useState('');
  const [loadingHistory, setLoadingHistory] = useState(true); const [page, setPage] = useState(1); const [pages, setPages] = useState(1);
  const [knowledge, setKnowledge] = useState<KnowledgeSearchResult | null>(null); const [knowledgeError, setKnowledgeError] = useState(''); const [knowledgeBusy, setKnowledgeBusy] = useState(false);
  const [historyRevision, setHistoryRevision] = useState(0);
  const [expandedMap, setExpandedMap] = useState(false);
  const [mapPage, setMapPage] = useState(1);
  const [mapData, setMapData] = useState<{ fieldId: string; page: number; items: PredictionRecord[]; pages: number; total: number } | null>(null);
  const [mapError, setMapError] = useState('');
  const lifetimeRef = useRef<AbortController | null>(null);
  const knowledgeRequest = useRef(0);
  useEffect(() => {
    const lifetime = new AbortController();
    lifetimeRef.current = lifetime;
    return () => lifetime.abort();
  }, []);
  useEffect(() => {
    // Every field/page/retry/refresh has its own lifetime, including StrictMode replay.
    const controller = new AbortController();
    setLoadingHistory(true); setHistoryError(''); setHistory([]);
    async function load() {
      try {
        const data = await fieldService.listPredictions({ module_id:'M03', field_id:fieldId || undefined, page, page_size:20 }, controller.signal);
        if (!controller.signal.aborted) { setHistory(data.items); setPages(data.pages); }
      } catch (err) {
        if (!controller.signal.aborted) setHistoryError(getErrorMessage(err));
      } finally {
        if (!controller.signal.aborted) setLoadingHistory(false);
      }
    }
    void load();
    return () => controller.abort();
  }, [fieldId, page, historyRevision]);
  function refreshHistory() { setHistoryRevision(revision => revision + 1); }
  useEffect(() => {
    if (!expandedMap || !showMap) return;
    const controller = new AbortController();
    setMapData(null); setMapError('');
    mapService.diseaseObservations(fieldId, mapPage, controller.signal).then(data => {
      if (!controller.signal.aborted) setMapData({ fieldId, page: mapPage, items: data.items, pages: data.pages, total: data.total });
    }).catch(err => { if (!controller.signal.aborted) setMapError(getErrorMessage(err)); });
    return () => controller.abort();
  }, [expandedMap, showMap, fieldId, mapPage, historyRevision]);
  useEffect(() => { let active=true; setField(null); if (fieldId) fieldService.getField(fieldId).then(value => { if (active) setField(value); }).catch(() => {}); return () => { active=false; }; }, [fieldId]);
  useEffect(() => { if (!file) { setPreview(''); return; } const url=URL.createObjectURL(file); setPreview(url); return () => URL.revokeObjectURL(url); }, [file]);
  function choose(value: File | null) {
    knowledgeRequest.current++; setKnowledgeBusy(false); setKnowledgeError(''); setError(''); setResult(null); setSave(null); setKnowledge(null);
    if (value && (value.size > MAX_BYTES || value.size === 0 || (value.type && !['image/jpeg','image/png','image/webp'].includes(value.type)))) { setFile(null); setError('Choose a nonempty JPEG, PNG or WebP image no larger than 5 MiB.'); return; }
    setFile(value);
  }
  const location: [number,number] | null = geo && lat.trim() && lng.trim() && Number.isFinite(Number(lat)) && Number.isFinite(Number(lng)) && Math.abs(Number(lat))<=90 && Math.abs(Number(lng))<=180 ? [Number(lat),Number(lng)] : null;
  async function submit(event: FormEvent) {
    event.preventDefault(); if (!file || busy) return;
    if (geo && !location) { setError('Enter valid latitude and longitude, or turn off location.'); return; }
    const lifetime = lifetimeRef.current;
    if (!lifetime || lifetime.signal.aborted) return;
    knowledgeRequest.current++; setKnowledgeBusy(false); setBusy(true); setProgress(0); setError(''); setResult(null); setSave(null); setKnowledge(null); setKnowledgeError('');
    try {
      const response = await diseaseService.predict(file,fieldId,location,gradcam,value => { if (!lifetime.signal.aborted) setProgress(value); });
      if (lifetime.signal.aborted) return;
      setResult(response.result); setSave({ fieldId, recordId: response.recordId, historyStatus:response.historyStatus, observationLocation: location });
      // Refresh the first page using the current render's field/page, not the
      // history loader captured when inference started.
      setPage(1); refreshHistory();
    } catch (err) { if (!lifetime.signal.aborted) setError(getErrorMessage(err)); }
    finally { if (!lifetime.signal.aborted) setBusy(false); }
  }
  async function searchKnowledge() {
    if (!result) return;
    const lifetime = lifetimeRef.current;
    if (!lifetime || lifetime.signal.aborted) return;
    const generation = ++knowledgeRequest.current;
    setKnowledgeBusy(true); setKnowledgeError(''); setKnowledge(null);
    try {
      const found = await knowledgeService.search(`${readable(result.prediction.crop)} ${readable(result.prediction.disease)}`);
      if (!lifetime.signal.aborted && generation === knowledgeRequest.current) setKnowledge(found);
    } catch(err) { if (!lifetime.signal.aborted && generation === knowledgeRequest.current) setKnowledgeError(getErrorMessage(err)); }
    finally { if (!lifetime.signal.aborted && generation === knowledgeRequest.current) setKnowledgeBusy(false); }
  }
  const mapRecords = expandedMap ? (mapData?.fieldId === fieldId && mapData.page === mapPage ? mapData.items : null) : history;
  const markers=useMemo(()=>diseaseMarkers(mapRecords ?? [], fieldId), [mapRecords, fieldId]);
  const visibleField = field?.id === fieldId ? field : null;
  let coords: unknown=visibleField?.geometry.coordinates;
  while (Array.isArray(coords) && Array.isArray(coords[0])) coords=coords[0];
  const fieldCenter: [number, number] | null = Array.isArray(coords) && typeof coords[0]==='number' && typeof coords[1]==='number' ? [coords[1],coords[0]] : null;
  const mapFarms=visibleField ? [{type:'Feature' as const, geometry:visibleField.geometry, properties:{id:visibleField.id,name:visibleField.name,area_hectares:visibleField.area_hectares,created_at:visibleField.updated_at}}] : [];
  // The neutral world viewport is only used for deliberate point picking. It is
  // never saved, drawn as a marker, or substituted for a missing observation.
  const mapCenter: [number,number] = markers.length ? [markers[0].lat,markers[0].lng] : location ?? fieldCenter ?? [0,0];
  const mapZoom = markers.length || location || fieldCenter ? 15 : 2;
  const draftPosition = location && !markers.some(marker=>marker.lat===location[0] && marker.lng===location[1]) ? location : null;
  return <section className="page platform-page terrain-lab">
    <header className="page-header"><div><p className="eyebrow">Plant health</p><h1>Disease detection</h1><p className="page-subtitle">Classify a leaf photograph using the qualified research model. Results are not a field diagnosis.</p></div></header>
    <div className="two-column"><form className="panel stack-form" onSubmit={submit}>
      <h2>Leaf photograph</h2><label>Choose or replace leaf image<input type="file" accept="image/jpeg,image/png,image/webp" disabled={busy} onChange={e => {choose(e.target.files?.[0] ?? null); e.target.value='';}} /></label>
      {file && <><p>{file.name} ({(file.size/1024).toFixed(0)} KiB)</p><img src={preview} alt="Selected leaf preview" style={{maxWidth:'100%',maxHeight:260,objectFit:'contain'}}/><button type="button" className="secondary-button" disabled={busy} onClick={()=>choose(null)}>Remove image</button></>}
      <p className="meta-text">JPEG, PNG or WebP, up to 5 MiB. Upload bytes are not retained; successful predictions save classification and optional location only.</p>
      <FieldContextSelect value={fieldId} onChange={id=>{setFieldId(id);setPage(1);setMapPage(1);setLat('');setLng('');}} disabled={busy}/>
      <label><input type="checkbox" checked={geo} disabled={busy} onChange={e=>{setGeo(e.target.checked); if (!e.target.checked) {setLat('');setLng('');}}}/> Save an observation location (optional)</label>
      {geo && <><p className="meta-text">Choose a point inside the linked polygon. For a point-only field, omit location or leave field unassigned. Coordinates remain owner-only.</p><label>Latitude<input type="number" min="-90" max="90" step="any" value={lat} disabled={busy} onChange={e=>setLat(e.target.value)} required/></label><label>Longitude<input type="number" min="-180" max="180" step="any" value={lng} disabled={busy} onChange={e=>setLng(e.target.value)} required/></label></>}
      <label><input type="checkbox" checked={gradcam} disabled={busy} onChange={e=>setGradcam(e.target.checked)}/> Show model attention (Grad-CAM)</label>
      {error && <ErrorNotice message={error}/>}
      <button type="submit" disabled={busy || !file}>{busy?'Analyzing leaf…':'Analyze leaf'}</button>
      {busy && <div role="status">{progress>=100?'Upload complete. Running classification…':'Uploading image…'} <progress max={100} value={progress}/></div>}
    </form><section className="panel intelligence-result" aria-label="Disease result" aria-live="polite"><h2>Classification result</h2>
      {!result && <p className="meta-text">Choose a clear leaf photo and analyze it to see the result.</p>}
      {result && <><h3>{readable(result.prediction.crop)} – {readable(result.prediction.disease)}</h3><p>Model confidence: {(result.prediction.confidence*100).toFixed(1)}% (uncalibrated softmax score)</p><p className="meta-text">Version {result.model_version}</p><ul>{result.top_k.map(p=><li key={p.class_index}>{readable(p.crop)} – {readable(p.disease)}: {(p.confidence*100).toFixed(1)}%</li>)}</ul>
      {result.gradcam && <figure><img width={128} height={128} src={`data:image/png;base64,${result.gradcam.data}`} alt={result.gradcam.description}/><figcaption>{result.gradcam.description}</figcaption></figure>}
      <ul>{result.limitations.map(item=><li key={item}>{item}</li>)}</ul><p>Confirm suspected disease with a local agricultural expert. Do not apply a treatment solely from this result.</p>{save && <><SavedNotice {...save}/>{save.historyStatus==='saved' && save.recordId && <p className="meta-text">{save.observationLocation ? `Observation location saved: ${save.observationLocation[0].toFixed(5)}, ${save.observationLocation[1].toFixed(5)}.` : 'No observation location was included; this result will not appear on the map.'}</p>}</>}
      <button className="secondary-button" type="button" disabled={knowledgeBusy} onClick={()=>void searchKnowledge()}>Find approved crop and disease information</button>{knowledgeBusy && <Loading what="approved sources"/>}{knowledgeError && <ErrorNotice message={knowledgeError}/>}{knowledge && (!knowledge.sufficient_evidence ? <p>No sufficient approved evidence for this search.</p> : knowledge.passages.map((p,i)=><article key={i}><h4>{p.document_title}</h4><blockquote>{p.excerpt}</blockquote><p className="meta-text">{p.publisher} · {p.licence}</p><Link to="/knowledge">Open approved knowledge library</Link></article>))}</>}
    </section></div>
    <section className="panel"><h2>Observation map</h2><p className="meta-text">Map tiles are provided by the existing map provider; opening the map may share the viewed area with that provider. Your saved points remain private to your account.</p><p className="meta-text">{fieldId?'Selected field':'All your fields and unassigned predictions'} · {expandedMap ? `saved observation page ${mapPage}` : `history page ${page} of ${pages}`}.</p>
      {!expandedMap && !loadingHistory && !historyError && markers.length===0 && <p>No geotagged disease observations on this history page. {pages>1?'Check other history pages. ':''}To add a marker, enable Save an observation location and submit explicit coordinates with a leaf prediction.</p>}
      {historyError && <p className="meta-text">Observation history could not be loaded. Retry in the history section.</p>}
      <button type="button" className="secondary-button" onClick={()=>setShowMap(x=>!x)}>{showMap?'Hide map':'Open observation map'}</button>
      {showMap && <><button type="button" className="secondary-button" onClick={() => { setMapPage(1); setExpandedMap(value => !value); }}>{expandedMap ? 'Show current history page' : 'Browse all saved geotags'}</button>{expandedMap && (mapError ? <ErrorNotice message={mapError} onRetry={refreshHistory}/> : !mapRecords ? <Loading what="saved geotags"/> : <div className="action-row"><span>{mapData?.total ?? 0} saved geotags · up to 100 per page</span><button type="button" className="secondary-button" disabled={mapPage <= 1} onClick={() => setMapPage(value=>value-1)}>Previous map page</button><button type="button" className="secondary-button" disabled={mapPage >= (mapData?.pages ?? 0)} onClick={() => setMapPage(value=>value+1)}>Next map page</button></div>)}</>}
      {showMap && (markers.length>0 || fieldCenter || geo) && <><FarmMapContainer center={mapCenter} zoom={mapZoom} selectedFarmId={visibleField?.id} markers={markers} selectedPosition={draftPosition} farms={mapFarms} observationViewport interactionMode={geo && !busy?'point':'none'} onMapClick={geo && !busy?(a,b)=>{setLat(a.toFixed(6));setLng(b.toFixed(6));}:undefined}/>{geo && !markers.length && !location && !fieldCenter && <p className="meta-text">General map view for choosing a location; no saved observation is shown.</p>}</>}
    </section>
    <section className="panel"><h2>{fieldId?'Field disease history':'Your disease history'}</h2>{historyError ? <ErrorNotice message={historyError} onRetry={()=>void refreshHistory()}/> : loadingHistory ? <Loading what="disease history"/> : <PredictionList items={history} emptyText="No disease observations saved yet."/>}<div className="action-row"><button className="secondary-button" disabled={page<=1 || loadingHistory} onClick={()=>setPage(p=>p-1)}>Previous</button><button className="secondary-button" disabled={page>=pages || loadingHistory} onClick={()=>setPage(p=>p+1)}>Next</button></div></section>
  </section>;
}
