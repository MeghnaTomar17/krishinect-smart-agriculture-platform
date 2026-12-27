import React from 'react';
import type { PredictionRecord } from '../../types/field';
import { formatDateTime, label } from '../../utils/format';

function headline(record: PredictionRecord): string {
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
          </div>
        </li>
      ))}
    </ul>
  );
}
