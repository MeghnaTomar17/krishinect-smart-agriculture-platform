import React, { FormEvent, useState } from 'react';
import axios from 'axios';
import { useSearchParams } from 'react-router-dom';
import { FieldContextSelect, SavedNotice } from '../../components/fields/FieldContextSelect';
import { recommendationService } from '../../services/recommendationService';
import type { CropRecommendationRequest, CropRecommendationResponse } from '../../types/recommendation';

type FormValues = Record<keyof CropRecommendationRequest, string>;

const initialValues: FormValues = {
  N: '',
  P: '',
  K: '',
  temperature: '',
  humidity: '',
  ph: '',
  rainfall: '',
};

const fields: Array<{ key: keyof CropRecommendationRequest; label: string; unit?: string; hint?: string }> = [
  { key: 'N', label: 'Nitrogen (N)' },
  { key: 'P', label: 'Phosphorus (P)' },
  { key: 'K', label: 'Potassium (K)' },
  { key: 'temperature', label: 'Temperature', unit: '°C' },
  { key: 'humidity', label: 'Humidity', unit: '%' },
  { key: 'ph', label: 'Soil pH', unit: 'pH' },
  { key: 'rainfall', label: 'Rainfall', unit: 'mm' },
];

function titleCase(value: string): string {
  return value.replace(/\b\w/g, (character) => character.toUpperCase());
}

function formatPercent(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}

function getUserMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    if (error.response?.status === 422) return 'Please enter valid values for all required fields.';
    if (error.response?.status === 502 || error.response?.status === 503) {
      return 'Crop recommendation is temporarily unavailable. Please try again shortly.';
    }
  }
  return 'We could not complete your recommendation. Please try again.';
}

export default function CropRecommendation(): React.ReactElement {
  const [values, setValues] = useState<FormValues>(initialValues);
  const [result, setResult] = useState<(CropRecommendationResponse & { record_id?: string; history_status?: string }) | null>(null);
  const [searchParams] = useSearchParams();
  const [fieldId, setFieldId] = useState(searchParams.get('field_id') ?? '');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleChange = (key: keyof CropRecommendationRequest, value: string) => {
    setValues((current) => ({ ...current, [key]: value }));
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const numericValues = {} as CropRecommendationRequest;
    for (const field of fields) {
      const raw = values[field.key].trim();
      const numeric = Number(raw);
      if (!raw || !Number.isFinite(numeric)) {
        setError('Please enter valid values for all required fields.');
        setResult(null);
        return;
      }
      numericValues[field.key] = numeric;
    }

    setLoading(true);
    setError('');
    try {
      setResult(await recommendationService.recommendCrop(numericValues, fieldId || undefined));
    } catch (requestError) {
      setResult(null);
      setError(getUserMessage(requestError));
    } finally {
      setLoading(false);
    }
  };

  const reset = () => {
    setValues(initialValues);
    setResult(null);
    setError('');
  };

  return (
    <section className="page recommendation-page terrain-crop" aria-labelledby="recommendation-title">
      <div className="page-header recommendation-header">
        <div>
          <p className="eyebrow">Field planning</p>
          <h1 id="recommendation-title">Crop Recommendation</h1>
          <p className="page-subtitle">Enter your field conditions to get a model-based crop prediction.</p>
        </div>
      </div>

      <div className="recommendation-layout">
        <form className="recommendation-form" onSubmit={handleSubmit} noValidate>
          <div>
            <h2>Enter your field conditions</h2>
            <p className="meta-text">Use the same measurements used for the crop recommendation model.</p>
          </div>
          {error && <div className="form-error" role="alert">{error}</div>}
          <FieldContextSelect value={fieldId} onChange={(value) => { setFieldId(value); setResult(null); }} disabled={loading} />
          <div className="recommendation-input-grid">
            {fields.map((field) => (
              <label key={field.key} htmlFor={`recommendation-${field.key}`}>
                <span>{field.label}{field.unit ? ` (${field.unit})` : ''}</span>
                <input
                  id={`recommendation-${field.key}`}
                  name={field.key}
                  type="number"
                  inputMode="decimal"
                  step="any"
                  value={values[field.key]}
                  onChange={(event) => handleChange(field.key, event.target.value)}
                  disabled={loading}
                  required
                  aria-describedby={field.hint ? `${field.key}-hint` : undefined}
                />
              </label>
            ))}
          </div>
          <div className="recommendation-actions">
            <button type="submit" disabled={loading} aria-busy={loading}>
              {loading ? 'Analyzing field conditions...' : 'Recommend Crop'}
            </button>
            <button type="button" className="secondary-button" onClick={reset} disabled={loading}>
              Reset
            </button>
          </div>
          {loading && <p className="meta-text" role="status">Analyzing field conditions...</p>}
        </form>

        {result ? (
          <div className="recommendation-result" aria-live="polite">
            <SavedNotice fieldId={fieldId} recordId={result.record_id} historyStatus={result.history_status} />
            <article className="recommendation-hero">
              <span className="recommendation-icon" aria-hidden="true">🌾</span>
              <p className="eyebrow">Recommended crop</p>
              <h2>{titleCase(result.crop)}</h2>
              <p className="confidence-label">Model confidence</p>
              <strong className="confidence-value">{formatPercent(result.confidence)}</strong>
              <p className="meta-text">Based on the conditions you provided. This is a model prediction, not a guarantee of field performance.</p>
            </article>

            <article className="recommendation-card">
              <h2>Top predictions</h2>
              <ol className="prediction-list">
                {result.top_predictions.map((prediction, index) => (
                  <li key={`${prediction.crop}-${index}`}>
                    <span>{titleCase(prediction.crop)}{index === 0 ? ' · Recommended' : ''}</span>
                    <strong>{formatPercent(prediction.probability)}</strong>
                  </li>
                ))}
              </ol>
              <p className="meta-text">Model version {result.model_version}</p>
            </article>

            <article className="recommendation-card">
              <h2>Your conditions</h2>
              <dl className="conditions-list">
                {fields.map((field) => (
                  <React.Fragment key={field.key}>
                    <dt>{field.label}</dt>
                    <dd>{values[field.key]}{field.unit ? ` ${field.unit}` : ''}</dd>
                  </React.Fragment>
                ))}
              </dl>
              <button type="button" className="text-button" onClick={reset}>Try another recommendation</button>
            </article>
          </div>
        ) : (
          <aside className="recommendation-empty" aria-live="polite">
            <span aria-hidden="true">🌱</span>
            <h2>Your result will appear here</h2>
            <p>Complete the seven field measurements to view a recommended crop and alternatives.</p>
          </aside>
        )}
      </div>
    </section>
  );
}
