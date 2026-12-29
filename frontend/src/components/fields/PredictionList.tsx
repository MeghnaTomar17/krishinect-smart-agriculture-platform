import React from 'react';
import type { PredictionRecord } from '../../types/field';
import { formatDateTime, label } from '../../utils/format';

function headline(record: PredictionRecord): string {
  if (record.module_id === 'M04' && typeof record.result.estimated_yield_t_ha === 'number') return `${record.result.estimated_yield_t_ha.toFixed(3)} tonnes/hectare (historical regional estimate)`;
  if (record.module_id === 'M05' && typeof record.result.estimated_next_day_vwc_50cm_percent === 'number') return `${record.result.estimated_next_day_vwc_50cm_percent.toFixed(2)}% VWC (next-day persistence)`;
  if (record.module_id === 'M03') {
    const prediction = record.result.prediction as { crop?: string; disease?: string } | undefined;
    if (prediction?.crop && prediction.disease) return `${prediction.crop.replace(/_/g, ' ')} – ${prediction.disease.replace(/_/g, ' ')}`;
  }
  const value = record.result.crop ?? record.result.predicted_fertilizer;
  return typeof value === 'string' ? value : label(record.prediction_type);
}

/** Saved model results, shown exactly as they were returned at the time. */
export function PredictionList({ items, emptyText = 'No predictions saved for this field yet.' }: { items: PredictionRecord[]; emptyText?: string }): React.ReactElement {
  if (items.length === 0) return <p className="meta-text">{emptyText}</p>;
  return (
    <ul className="record-list">
      {items.map((record) => (
        <li key={record.id}>
          <div>
            <strong>{headline(record)}</strong>
            <span className="meta-text">
              {label(record.prediction_type)} · {formatDateTime(record.created_at)}
              {record.confidence === null ? '' : ` · model confidence ${(record.confidence * 100).toFixed(1)}%`}
              {` · version ${record.model_version}`}
            </span>
            <span className="meta-text">{record.limitation}</span>
            {record.module_id === 'M03' && typeof record.input_snapshot.latitude === 'number' && typeof record.input_snapshot.longitude === 'number' && <span className="meta-text">Observation: {record.input_snapshot.latitude.toFixed(5)}, {record.input_snapshot.longitude.toFixed(5)}</span>}
          </div>
        </li>
      ))}
    </ul>
  );
}
