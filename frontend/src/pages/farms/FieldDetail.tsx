import React, { FormEvent, useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ErrorNotice, Loading } from '../../components/common/States';
import { Activities, CropCycles, SoilReadings } from '../../components/fields/FieldRecords';
import { PredictionList } from '../../components/fields/PredictionList';
import { getErrorMessage } from '../../services/api';
import { fieldService } from '../../services/fieldService';
import type { CropCycle, Farm, Field, FieldActivity, PredictionRecord, SoilObservation, TimelineItem } from '../../types/field';
import { formatArea, formatDate, formatDateTime, label } from '../../utils/format';

interface Records {
  farms: Farm[];
  cycles: CropCycle[];
  soil: SoilObservation[];
  activities: FieldActivity[];
  predictions: PredictionRecord[];
  timeline: TimelineItem[];
  cursor: string | null;
}

function timelineSummary(item: TimelineItem): string {
  const data = item.data;
  const value = data.crop_name ?? data.activity_type ?? data.prediction_type ?? data.source ?? item.kind;
  return label(String(value));
}

const intelligenceActions = [
  { path: '/crop-recommendation', title: 'Crop advice', icon: 'M12 21V11m0 5C5 16 3 12 3 7c5 0 9 3 9 9Zm0-5c0-5 4-8 9-8 0 5-3 8-9 8Z' },
  { path: '/fertilizer-recommendation', title: 'Fertilizer advice', icon: 'M8 3h8m-6 0v6l-5 8a3 3 0 0 0 3 4h8a3 3 0 0 0 3-4l-5-8V3M8 15h8' },
  { path: '/disease-detection', title: 'Disease observations', icon: 'M20 4c0 10-5 15-11 15a6 6 0 0 1-6-6C3 7 10 4 20 4ZM4 20l9-9m2-1 1 1' },
  { path: '/yield-prediction', title: 'Historical yield reference', icon: 'M4 4v16h16M8 15v-3m4 3V8m4 7V5' },
  { path: '/irrigation-intelligence', title: 'Soil moisture reference', icon: 'M12 3C9 8 5 11 5 15a7 7 0 0 0 14 0c0-4-4-7-7-12Zm-3 13a3 3 0 0 0 3 3' },
  { path: '/weather', title: 'Field weather', icon: 'M4 17h14a4 4 0 0 0 0-8 6 6 0 0 0-11-1 4.5 4.5 0 0 0-3 9Z' },
] as const;

function FieldIcon({ path }: { path: string }) {
  return <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d={path} /></svg>;
}

export default function FieldDetail(): React.ReactElement {
  const { fieldId = '' } = useParams();
  const [field, setField] = useState<Field | null>(null);
  const [records, setRecords] = useState<Records | null>(null);
  const [error, setError] = useState('');
  const [name, setName] = useState('');
  const [notes, setNotes] = useState('');
  const [farmId, setFarmId] = useState('');
  const [saved, setSaved] = useState('');

  const load = useCallback(async () => {
    setError('');
    try {
      const current = await fieldService.getField(fieldId);
      const [farms, cycles, soil, activities, predictions, timeline] = await Promise.all([
        fieldService.listFarms(),
        fieldService.listCropCycles(fieldId),
        fieldService.listSoilObservations(fieldId),
        fieldService.listActivities(fieldId),
        fieldService.listPredictions({ field_id: fieldId, page_size: 20 }),
        fieldService.timeline(fieldId),
      ]);
      setField(current);
      setName(current.name);
      setNotes(current.notes ?? '');
      setFarmId(current.farm_id ?? '');
      setRecords({ farms: farms.items, cycles, soil, activities, predictions: predictions.items, timeline: timeline.items, cursor: timeline.next_cursor });
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, [fieldId]);

  useEffect(() => { setField(null); setRecords(null); void load(); }, [load]);

  if (!field || !records) {
    return (
      <section className="page platform-page">
        {error ? <ErrorNotice message={error} onRetry={() => void load()} /> : <Loading what="field" />}
        <Link to="/farms">Back to farms and fields</Link>
      </section>
    );
  }

  const archived = field.archived_at !== null;

  const saveDetails = async (event: FormEvent) => {
    event.preventDefault();
    setError('');
    setSaved('');
    try {
      await fieldService.updateField(field.id, {
        revision: field.revision, name: name.trim(), notes: notes.trim() || null, farm_id: farmId || null,
      });
      await load();
      setSaved('Field details saved.');
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const toggleArchive = async () => {
    if (!archived && !window.confirm(`Archive ${field.name}? Its history is kept and you can restore it.`)) return;
    try {
      await fieldService.setFieldArchived(field.id, !archived);
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const loadMore = async () => {
    if (!records.cursor) return;
    try {
      const page = await fieldService.timeline(field.id, records.cursor);
      setRecords({ ...records, timeline: [...records.timeline, ...page.items], cursor: page.next_cursor });
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const shared = { fieldId: field.id, readOnly: archived, onChanged: load };

  return (
    <section className="page platform-page terrain-field-detail">
      <header className="page-header field-detail-header">
        <div className="field-detail-heading">
          <nav className="field-breadcrumb" aria-label="Breadcrumb"><Link to="/farms">Farms and fields</Link><span aria-hidden="true">/</span><span aria-current="page">Field records</span></nav>
          <h1>{field.name}</h1>
          <div className="field-area">
            <span className="field-area-value">{formatArea(field.area_sq_m, field.area_hectares)}</span>
            {field.area_source && <span className="field-area-source">{field.area_source === 'boundary' ? 'From boundary' : 'Entered by you'}</span>}
          </div>
        </div>
        <div className="field-header-actions">
          {!archived && <Link className="button-link field-map-action" to="/maps"><FieldIcon path="M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2ZM9 3v16m6-14v16" />Edit on map</Link>}
          <details className="field-management-menu">
            <summary>Manage field <FieldIcon path="m7 10 5 5 5-5" /></summary>
            <div className="field-management-options">
              <button type="button" className="secondary-button" onClick={(event) => { event.currentTarget.closest('details')?.removeAttribute('open'); void toggleArchive(); }}>{archived ? 'Restore field' : 'Archive field'}</button>
            </div>
          </details>
        </div>
      </header>

      {archived && <p className="notice" role="status">This field is archived. Its history is read-only until you restore it.</p>}
      {error && <ErrorNotice message={error} />}
      {saved && <p className="form-success" role="status">{saved}</p>}

      {!archived && <section className="panel field-intelligence" aria-labelledby="field-intelligence-heading">
        <h2 id="field-intelligence-heading">Field Intelligence</h2>
        <div className="field-intelligence-grid">
          {intelligenceActions.map((action) => <Link key={action.path} className="field-intelligence-action" to={`${action.path}?field_id=${field.id}`}><span className="field-intelligence-icon"><FieldIcon path={action.icon} /></span><span>{action.title}</span><FieldIcon path="M5 12h14m-5-5 5 5-5 5" /></Link>)}
        </div>
      </section>}

      <div className="two-column field-record-grid">
        <CropCycles {...shared} items={records.cycles} />
        <SoilReadings {...shared} items={records.soil} />
        <Activities {...shared} items={records.activities} />
        <section className="panel" aria-labelledby="predictions-heading">
          <h2 id="predictions-heading">Saved predictions</h2>
          <PredictionList items={records.predictions} />
        </section>
        <section className="panel" aria-labelledby="timeline-heading">
          <h2 id="timeline-heading">Timeline</h2>
          {records.timeline.length === 0 ? <p className="meta-text">Nothing has been recorded yet.</p> : (
            <ol className="timeline">
              {records.timeline.map((item) => (
                <li key={`${item.kind}-${item.id}`} className={item.voided ? 'is-voided' : undefined}>
                  <strong>{timelineSummary(item)}</strong>
                  <span className="meta-text">{label(item.kind)} · {item.precision === 'date' ? formatDate(item.occurred_at.slice(0, 10)) : formatDateTime(item.occurred_at)}{item.voided ? ' · voided' : ''}</span>
                </li>
              ))}
            </ol>
          )}
          {records.cursor && <button type="button" className="secondary-button" onClick={() => void loadMore()}>Load earlier records</button>}
        </section>
        {!archived && (
          <section className="panel" aria-labelledby="details-heading">
            <h2 id="details-heading">Field details</h2>
            <form className="stack-form" onSubmit={saveDetails}>
              <label>Field name<input value={name} maxLength={255} required onChange={(event) => setName(event.target.value)} /></label>
              <label>Farm
                <select value={farmId} onChange={(event) => setFarmId(event.target.value)}>
                  <option value="">Not assigned</option>
                  {records.farms.map((farm) => <option key={farm.id} value={farm.id}>{farm.name}</option>)}
                </select>
              </label>
              <label>Notes<textarea value={notes} maxLength={2000} rows={3} onChange={(event) => setNotes(event.target.value)} /></label>
              <button type="submit" disabled={!name.trim()}>Save details</button>
            </form>
            <p className="meta-text">To change the boundary, edit this field on the <Link to="/maps">field map</Link>.</p>
          </section>
        )}
      </div>
    </section>
  );
}
