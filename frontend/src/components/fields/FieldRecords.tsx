import React, { FormEvent, useState } from 'react';
import { getErrorMessage } from '../../services/api';
import { fieldService } from '../../services/fieldService';
import type { CropCycle, CycleStatus, FieldActivity, SoilMeasurement, SoilObservation } from '../../types/field';
import { formatDate, formatDateTime, label, today } from '../../utils/format';

interface Props<T> {
  fieldId: string;
  items: T[];
  readOnly: boolean;
  onChanged: () => Promise<void>;
}

/** Run one write, reload the field, and report a failure next to the form. */
function useWrite(onChanged: () => Promise<void>) {
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const write = async (action: () => Promise<void>): Promise<boolean> => {
    setBusy(true);
    setError('');
    try {
      await action();
      await onChanged();
      return true;
    } catch (err) {
      setError(getErrorMessage(err));
      return false;
    } finally {
      setBusy(false);
    }
  };
  return { error, busy, write };
}

const NEXT_STATUS: Record<CycleStatus, CycleStatus[]> = {
  planned: ['active', 'closed'],
  active: ['harvested', 'closed'],
  harvested: ['closed'],
  closed: [],
};

export function CropCycles({ fieldId, items, readOnly, onChanged }: Props<CropCycle>): React.ReactElement {
  const { error, busy, write } = useWrite(onChanged);
  const [crop, setCrop] = useState('');
  const [variety, setVariety] = useState('');
  const [sowing, setSowing] = useState('');
  const [status, setStatus] = useState<'planned' | 'active'>('active');

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const saved = await write(() => fieldService.createCropCycle(fieldId, {
      crop_name: crop.trim(), variety_name: variety.trim() || undefined, sowing_date: sowing || undefined, status,
    }));
    if (saved) { setCrop(''); setVariety(''); setSowing(''); }
  };

  return (
    <section className="panel" aria-labelledby="cycles-heading">
      <h2 id="cycles-heading">Crop cycles</h2>
      {error && <div className="form-error" role="alert">{error}</div>}
      {items.length === 0 ? <p className="meta-text">No crop recorded for this field yet.</p> : (
        <ul className="record-list">
          {items.map((cycle) => (
            <li key={cycle.id}>
              <div>
                <strong>{cycle.crop_name}{cycle.variety_name ? ` · ${cycle.variety_name}` : ''}</strong>
                <span className="meta-text">
                  {label(cycle.status)}{cycle.sowing_date ? ` · sown ${formatDate(cycle.sowing_date)}` : ''}
                  {cycle.actual_harvest_date ? ` · harvested ${formatDate(cycle.actual_harvest_date)}` : ''}
                </span>
              </div>
              {!readOnly && (
                <div className="row-actions">
                  {NEXT_STATUS[cycle.status].map((next) => (
                    <button key={next} type="button" className="secondary-button" disabled={busy}
                      onClick={() => void write(() => fieldService.updateCropCycle(fieldId, cycle.id, {
                        status: next, ...(next === 'harvested' ? { actual_harvest_date: today() } : {}),
                      }))}>
                      Mark {next}
                    </button>
                  ))}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
      {!readOnly && (
        <form className="grid-form" onSubmit={submit}>
          <label>Crop<input value={crop} maxLength={128} required onChange={(event) => setCrop(event.target.value)} /></label>
          <label>Variety (optional)<input value={variety} maxLength={128} onChange={(event) => setVariety(event.target.value)} /></label>
          <label>Sowing date<input type="date" value={sowing} onChange={(event) => setSowing(event.target.value)} /></label>
          <label>Stage
            <select value={status} onChange={(event) => setStatus(event.target.value as 'planned' | 'active')}>
              <option value="active">Growing now</option>
              <option value="planned">Planned</option>
            </select>
          </label>
          <button type="submit" disabled={busy || !crop.trim()}>Add crop cycle</button>
        </form>
      )}
    </section>
  );
}

const SOIL_PARAMETERS: { code: SoilMeasurement['parameter_code']; name: string }[] = [
  { code: 'N', name: 'Nitrogen (N)' },
  { code: 'P', name: 'Phosphorus (P)' },
  { code: 'K', name: 'Potassium (K)' },
];

const UNIT_LABELS: Record<string, string> = { kg_per_ha: 'kg/ha', mg_per_kg: 'mg/kg', percent: '%', ds_per_m: 'dS/m' };

export function SoilReadings({ fieldId, items, readOnly, onChanged }: Props<SoilObservation>): React.ReactElement {
  const { error, busy, write } = useWrite(onChanged);
  const [observedOn, setObservedOn] = useState(today);
  const [source, setSource] = useState('soil_health_card');
  const [ph, setPh] = useState('');
  const [unit, setUnit] = useState<SoilMeasurement['unit_code']>('kg_per_ha');
  const [values, setValues] = useState<Record<string, string>>({});

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const measurements = SOIL_PARAMETERS.filter((item) => values[item.code]?.trim()).map((item) => ({
      parameter_code: item.code, value: Number(values[item.code]), unit_code: unit,
    }));
    const saved = await write(() => fieldService.createSoilObservation(fieldId, {
      observed_on: observedOn, source, ph: ph.trim() ? Number(ph) : undefined, measurements,
    }));
    if (saved) { setPh(''); setValues({}); }
  };

  const voidReading = (id: string) => {
    const reason = window.prompt('Why is this reading wrong? It stays in history, marked as voided.');
    if (reason?.trim()) void write(() => fieldService.voidRecord(fieldId, 'soil-observations', id, reason.trim()));
  };

  const empty = !ph.trim() && !Object.values(values).some((value) => value.trim());

  return (
    <section className="panel" aria-labelledby="soil-heading">
      <h2 id="soil-heading">Soil readings</h2>
      {error && <div className="form-error" role="alert">{error}</div>}
      {items.length === 0 ? <p className="meta-text">No soil readings recorded.</p> : (
        <ul className="record-list">
          {items.map((item) => (
            <li key={item.id} className={item.voided_at ? 'is-voided' : undefined}>
              <div>
                <strong>{formatDate(item.observed_on)} · {label(item.source)}{item.voided_at ? ' · voided' : ''}</strong>
                <span className="meta-text">
                  {[item.ph === null ? null : `pH ${item.ph}`,
                    ...item.measurements.map((m) => `${m.parameter_code} ${m.value} ${UNIT_LABELS[m.unit_code]}`)].filter(Boolean).join(' · ')}
                </span>
              </div>
              {!readOnly && !item.voided_at && (
                <button type="button" className="secondary-button" disabled={busy} onClick={() => voidReading(item.id)}>Void</button>
              )}
            </li>
          ))}
        </ul>
      )}
      {!readOnly && (
        <form className="grid-form" onSubmit={submit}>
          <label>Observed on<input type="date" value={observedOn} max={today()} required onChange={(event) => setObservedOn(event.target.value)} /></label>
          <label>Source
            <select value={source} onChange={(event) => setSource(event.target.value)}>
              <option value="soil_health_card">Soil health card</option>
              <option value="lab_report">Lab report</option>
              <option value="test_kit">Test kit</option>
              <option value="other">Other</option>
            </select>
          </label>
          <label>pH<input type="number" min="0" max="14" step="any" value={ph} onChange={(event) => setPh(event.target.value)} /></label>
          {SOIL_PARAMETERS.map((item) => (
            <label key={item.code}>{item.name}
              <input type="number" min="0" step="any" value={values[item.code] ?? ''} onChange={(event) => setValues((current) => ({ ...current, [item.code]: event.target.value }))} />
            </label>
          ))}
          <label>N, P, K unit
            <select value={unit} onChange={(event) => setUnit(event.target.value as SoilMeasurement['unit_code'])}>
              <option value="kg_per_ha">kg/ha</option>
              <option value="mg_per_kg">mg/kg</option>
            </select>
          </label>
          <button type="submit" disabled={busy || empty}>Add reading</button>
        </form>
      )}
    </section>
  );
}

const ACTIVITY_TYPES = ['sowing', 'irrigation', 'fertilization', 'pest_control', 'weeding', 'harvest', 'other'];

export function Activities({ fieldId, items, readOnly, onChanged }: Props<FieldActivity>): React.ReactElement {
  const { error, busy, write } = useWrite(onChanged);
  const [type, setType] = useState('irrigation');
  const [when, setWhen] = useState('');
  const [notes, setNotes] = useState('');

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const saved = await write(() => fieldService.createActivity(fieldId, {
      activity_type: type, occurred_at: new Date(when).toISOString(), notes: notes.trim() || undefined,
    }));
    if (saved) { setWhen(''); setNotes(''); }
  };

  const voidActivity = (id: string) => {
    const reason = window.prompt('Why is this activity wrong? It stays in history, marked as voided.');
    if (reason?.trim()) void write(() => fieldService.voidRecord(fieldId, 'activities', id, reason.trim()));
  };

  return (
    <section className="panel" aria-labelledby="activity-heading">
      <h2 id="activity-heading">Field work</h2>
      {error && <div className="form-error" role="alert">{error}</div>}
      {items.length === 0 ? <p className="meta-text">No field work recorded.</p> : (
        <ul className="record-list">
          {items.map((item) => (
            <li key={item.id} className={item.voided_at ? 'is-voided' : undefined}>
              <div>
                <strong>{label(item.activity_type)}{item.voided_at ? ' · voided' : ''}</strong>
                <span className="meta-text">{formatDateTime(item.occurred_at)}{item.notes ? ` · ${item.notes}` : ''}</span>
              </div>
              {!readOnly && !item.voided_at && (
                <button type="button" className="secondary-button" disabled={busy} onClick={() => voidActivity(item.id)}>Void</button>
              )}
            </li>
          ))}
        </ul>
      )}
      {!readOnly && (
        <form className="grid-form" onSubmit={submit}>
          <label>Activity
            <select value={type} onChange={(event) => setType(event.target.value)}>
              {ACTIVITY_TYPES.map((item) => <option key={item} value={item}>{label(item)}</option>)}
            </select>
          </label>
          <label>Date and time<input type="datetime-local" value={when} required onChange={(event) => setWhen(event.target.value)} /></label>
          <label>Notes<input value={notes} maxLength={2000} onChange={(event) => setNotes(event.target.value)} /></label>
          <button type="submit" disabled={busy || !when}>Record activity</button>
        </form>
      )}
    </section>
  );
}
