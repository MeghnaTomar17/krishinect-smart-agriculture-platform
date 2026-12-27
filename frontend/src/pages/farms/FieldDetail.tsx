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
    <section className="page platform-page">
      <header className="page-header">
        <div>
          <p className="eyebrow"><Link to="/farms">Farms and fields</Link></p>
          <h1>{field.name}</h1>
          <p className="page-subtitle">
            {formatArea(field.area_sq_m, field.area_hectares)}
            {field.area_source === 'boundary' ? ' (from boundary)' : field.area_source === 'manual' ? ' (entered by you)' : ''}
          </p>
        </div>
        <div className="action-row">
          {!archived && <Link className="button-link" to={`/crop-recommendation?field_id=${field.id}`}>Crop advice</Link>}
          {!archived && <Link className="button-link" to={`/fertilizer-recommendation?field_id=${field.id}`}>Fertilizer advice</Link>}
          {!archived && <Link to={`/weather?field_id=${field.id}`}>Weather here</Link>}
          {!archived && <Link to="/maps">Edit on map</Link>}
          <button type="button" className="secondary-button" onClick={() => void toggleArchive()}>{archived ? 'Restore field' : 'Archive field'}</button>
        </div>
      </header>

      {archived && <p className="notice" role="status">This field is archived. Its history is read-only until you restore it.</p>}
      {error && <ErrorNotice message={error} />}
      {saved && <p className="form-success" role="status">{saved}</p>}

      <div className="two-column">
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
