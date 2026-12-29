import React, { FormEvent, useState } from 'react';
import axios from 'axios';
import { useSearchParams } from 'react-router-dom';
import { FieldContextSelect, SavedNotice } from '../../components/fields/FieldContextSelect';
import { fertilizerRecommendationService } from '../../services/fertilizerRecommendationService';
import type { FertilizerRecommendationRequest, FertilizerRecommendationResponse } from '../../types/fertilizerRecommendation';

type FormValues = Record<keyof FertilizerRecommendationRequest, string>;
type NumericField = 'Nitrogen' | 'Phosphorus' | 'Potassium' | 'pH' | 'Rainfall' | 'Temperature';

const DISTRICTS = ['Kolhapur', 'Pune', 'Sangli', 'Satara', 'Solapur'];
const SOIL_COLORS = ['Black', 'Dark Brown', 'Light Brown', 'Medium Brown', 'Red', 'Reddish Brown'];
const CROPS = ['Sugarcane', 'Wheat', 'Cotton', 'Jowar', 'Maize', 'Rice', 'Groundnut', 'Tur', 'Grapes', 'Ginger', 'Urad', 'Moong', 'Gram', 'Turmeric', 'Soybean', 'Masoor'];

const initialValues: FormValues = {
  District_Name: '',
  Soil_color: '',
  Crop: '',
  Nitrogen: '',
  Phosphorus: '',
  Potassium: '',
  pH: '',
  Rainfall: '',
  Temperature: '',
};

const numericFields: Array<{ key: NumericField; label: string; unit?: string }> = [
  { key: 'Nitrogen', label: 'Nitrogen' },
  { key: 'Phosphorus', label: 'Phosphorus' },
  { key: 'Potassium', label: 'Potassium' },
  { key: 'pH', label: 'Soil pH', unit: 'pH' },
  { key: 'Rainfall', label: 'Rainfall', unit: 'mm' },
  { key: 'Temperature', label: 'Temperature', unit: '°C' },
];

function formatPercent(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}

function getUserMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    if (error.response?.status === 422) {
      const detail = error.response.data?.detail;
      if (typeof detail === 'string') return detail;
      return 'Please check all required values and selections.';
    }
    if (error.response?.status === 502 || error.response?.status === 503) {
      return 'Fertilizer recommendation is temporarily unavailable. Please try again shortly.';
    }
  }
  return 'We could not complete your fertilizer recommendation. Please try again.';
}

export default function FertilizerRecommendation(): React.ReactElement {
  const [values, setValues] = useState<FormValues>(initialValues);
  const [result, setResult] = useState<(FertilizerRecommendationResponse & { record_id?: string; history_status?: string }) | null>(null);
  const [searchParams] = useSearchParams();
  const [fieldId, setFieldId] = useState(searchParams.get('field_id') ?? '');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleChange = (key: keyof FertilizerRecommendationRequest, value: string) => {
    setValues((current) => ({ ...current, [key]: value }));
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const categoricalKeys: Array<keyof FertilizerRecommendationRequest> = ['District_Name', 'Soil_color', 'Crop'];
    if (categoricalKeys.some((key) => !values[key])) {
      setError('Please select a district, soil color, and crop.');
      setResult(null);
      return;
    }

    const request = {
      District_Name: values.District_Name,
      Soil_color: values.Soil_color,
      Crop: values.Crop,
    } as FertilizerRecommendationRequest;
    for (const field of numericFields) {
      const raw = values[field.key].trim();
      const numeric = Number(raw);
      if (!raw || !Number.isFinite(numeric)) {
        setError('Please enter a finite numeric value for every soil and weather measurement.');
        setResult(null);
        return;
      }
      request[field.key] = numeric;
    }

    setLoading(true);
    setError('');
    try {
      setResult(await fertilizerRecommendationService.recommendFertilizer(request, fieldId || undefined));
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

  const renderSelect = (key: 'District_Name' | 'Soil_color' | 'Crop', label: string, options: string[]) => (
    <label htmlFor={`fertilizer-${key}`}>
      <span>{label}</span>
      <select
        id={`fertilizer-${key}`}
        name={key}
        value={values[key]}
        onChange={(event) => handleChange(key, event.target.value)}
        disabled={loading}
        required
      >
        <option value="">Select {label.toLowerCase()}</option>
        {options.map((option) => <option key={option} value={option}>{option}</option>)}
      </select>
    </label>
  );

  return (
    <section className="page recommendation-page terrain-nutrition" aria-labelledby="fertilizer-recommendation-title">
      <div className="page-header recommendation-header">
        <div>
          <p className="eyebrow">Field planning</p>
          <h1 id="fertilizer-recommendation-title">Fertilizer Recommendation</h1>
          <p className="page-subtitle">Enter your field conditions to receive a model-based fertilizer category recommendation.</p>
        </div>
      </div>

      <div className="recommendation-layout">
        <form className="recommendation-form" onSubmit={handleSubmit} noValidate>
          <div>
            <h2>Enter your field conditions</h2>
            <p className="meta-text">Select values supported by the fertilizer recommendation model and enter the required measurements.</p>
          </div>
          {error && <div className="form-error" role="alert">{error}</div>}
          <FieldContextSelect value={fieldId} onChange={(value) => { setFieldId(value); setResult(null); }} disabled={loading} />
          <div className="recommendation-input-grid">
            {renderSelect('District_Name', 'District', DISTRICTS)}
            {renderSelect('Soil_color', 'Soil color', SOIL_COLORS)}
            {renderSelect('Crop', 'Crop', CROPS)}
            {numericFields.map((field) => (
              <label key={field.key} htmlFor={`fertilizer-${field.key}`}>
                <span>{field.label}{field.unit ? ` (${field.unit})` : ''}</span>
                <input
                  id={`fertilizer-${field.key}`}
                  name={field.key}
                  type="number"
                  inputMode="decimal"
                  step="any"
                  value={values[field.key]}
                  onChange={(event) => handleChange(field.key, event.target.value)}
                  disabled={loading}
                  required
                />
              </label>
            ))}
          </div>
          <div className="recommendation-actions">
            <button type="submit" disabled={loading} aria-busy={loading}>
              {loading ? 'Preparing fertilizer recommendation...' : 'Recommend Fertilizer'}
            </button>
            <button type="button" className="secondary-button" onClick={reset} disabled={loading}>Reset</button>
          </div>
          {loading && <p className="meta-text" role="status">Preparing your fertilizer recommendation...</p>}
        </form>

        {result ? (
          <div className="recommendation-result" aria-live="polite">
            <SavedNotice fieldId={fieldId} recordId={result.record_id} historyStatus={result.history_status} />
            <article className="recommendation-hero">
              <span className="recommendation-icon" aria-hidden="true">🌱</span>
              <p className="eyebrow">Recommended fertilizer</p>
              <h2>{result.predicted_fertilizer}</h2>
              <p className="confidence-label">Model confidence</p>
              <strong className="confidence-value">{formatPercent(result.confidence)}</strong>
              <p className="meta-text">Model confidence score; not a calibrated real-world probability.</p>
            </article>
            <article className="recommendation-card">
              <h2>Recommendation details</h2>
              <dl className="conditions-list">
                <dt>Model version</dt>
                <dd>{result.model_version}</dd>
              </dl>
              <button type="button" className="text-button" onClick={reset}>Try another recommendation</button>
            </article>
          </div>
        ) : (
          <aside className="recommendation-empty" aria-live="polite">
            <span aria-hidden="true">🌾</span>
            <h2>Your result will appear here</h2>
            <p>Complete the nine field inputs to view a fertilizer category recommendation.</p>
          </aside>
        )}
      </div>
    </section>
  );
}
