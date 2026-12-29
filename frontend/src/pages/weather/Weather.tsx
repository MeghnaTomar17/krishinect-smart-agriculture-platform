import React, { useCallback, useEffect, useRef, useState } from 'react';
import { mapService } from '../../services/mapService';
import { weatherService } from '../../services/weatherService';
import type { GeoJSONFeature } from '../../types/map';
import type { WeatherRead } from '../../types/weather';
import { formatDate } from '../../utils/format';

const OPEN_METEO_ATTRIBUTION = 'Weather data by Open-Meteo (https://open-meteo.com/), CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)';

function WeatherAttribution({ attribution }: { attribution: string }): React.ReactElement {
  // Link only the known provider credit; keep any other provider text unchanged.
  if (!attribution.startsWith(OPEN_METEO_ATTRIBUTION)) return <>{attribution}</>;
  return <>Weather data by <a href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">Open-Meteo</a>, <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">CC BY 4.0</a>{attribution.slice(OPEN_METEO_ATTRIBUTION.length)}</>;
}

export default function Weather(): React.ReactElement {
  const [farms, setFarms] = useState<GeoJSONFeature[]>([]);
  const [farmId, setFarmId] = useState('');
  const [weather, setWeather] = useState<WeatherRead | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [farmError, setFarmError] = useState('');

  const requestSequence = useRef(0);
  const invalidateRequests = useCallback(() => { requestSequence.current++; }, []);
  const refresh = useCallback(async (id: string) => {
    if (!id) return;
    const sequence = ++requestSequence.current;
    setLoading(true);
    setWeather(null);
    setError('');
    try { const data = await weatherService.getFarmWeather(id); if (requestSequence.current === sequence) setWeather(data); }
    catch { if (requestSequence.current === sequence) { setWeather(null); setError('Weather data is currently unavailable. Check provider setup and try again.'); } }
    finally { if (requestSequence.current === sequence) setLoading(false); }
  }, []);

  useEffect(() => {
    let active = true;
    void mapService.listFarms().then(async (result) => {
      if (!active) return;
      const available = result.features;
      setFarms(available);
      const wanted = new URLSearchParams(window.location.search).get('field_id');
      let chosen = wanted ? available.find((farm) => farm.properties.id === wanted) : available[0];
      if (wanted && !chosen) {
        try {
          chosen = await mapService.getFarm(wanted);
          if (!active) return;
          setFarms([...available, chosen]);
        } catch {
          if (active) { setFarmError('The requested field is unavailable. Choose an owned field to continue.'); setLoading(false); }
          return; // Never substitute another field's weather for an explicit request.
        }
      }
      if (chosen) {
        setFarmId(chosen.properties.id);
        void refresh(chosen.properties.id);
      } else setLoading(false);
    }).catch(() => { if (active) { setFarmError('Your fields could not be loaded.'); setLoading(false); } });
    return () => { active = false; invalidateRequests(); };
  }, [refresh, invalidateRequests]);

  return <section className="insights-page terrain-weather">
    <header className="page-header"><div><p className="eyebrow">FIELD CONDITIONS</p><h1>Weather</h1><p className="page-subtitle">Current conditions and a seven-day outlook for your field.</p></div>
      <div className="weather-actions aligned-filter-toolbar"><div className="filter-field"><label htmlFor="weather-farm">Field</label><select id="weather-farm" value={farmId} disabled={!farms.length} onChange={(event) => { setFarmError(''); setFarmId(event.target.value); void refresh(event.target.value); }}>{!farmId && <option value="" disabled>Select an owned field</option>}{farms.map((farm) => <option key={farm.properties.id} value={farm.properties.id}>{farm.properties.name}</option>)}</select></div><button type="button" className="ui-button ui-button--secondary" disabled={!farmId || loading} onClick={() => void refresh(farmId)}>Refresh</button></div>
    </header>
    {farmError && <p className="state-banner error" role="alert">{farmError}</p>}
    {!loading && !farmError && farms.length === 0 && <div className="state-card ui-card"><h2>Add a field</h2><p>Weather is shown for a saved field. Draw one on the field map to continue.</p><a className="button-link" href="/maps">Open field map</a></div>}
    {loading && <div className="weather-grid" aria-label="Loading weather"><div className="weather-skeleton"/><div className="weather-skeleton"/></div>}
    {!loading && error && <div className="state-card ui-card" role="alert"><h2>Weather unavailable</h2><p>{error}</p><button type="button" className="ui-button ui-button--secondary" onClick={() => void refresh(farmId)}>Try again</button></div>}
    {!loading && weather && <>
      <div className="weather-current ui-card"><div><p className="eyebrow">{weather.is_stale ? 'LAST KNOWN CONDITIONS (STALE)' : 'CURRENT CONDITIONS'} · {farms.find((farm) => farm.properties.id === farmId)?.properties.name}</p><strong className="weather-temperature">{Math.round(weather.current.temperature_c)}°C</strong><p>Feels like {Math.round(weather.current.feels_like_c)}°C</p></div><dl className="weather-facts"><div><dt>Humidity</dt><dd>{weather.current.relative_humidity_percent}%</dd></div><div><dt>Wind</dt><dd>{weather.current.wind_speed_kmh} km/h</dd></div><div><dt>Precipitation</dt><dd>{weather.current.precipitation_mm} mm</dd></div></dl></div>
      <section className="weather-outlook"><div className="section-heading"><div><p className="eyebrow">PLANNING WINDOW</p><h2>7-day forecast</h2></div><span>{weather.is_stale ? 'Cached · may be out of date' : `Updated ${new Date(weather.fetched_at).toLocaleString()}`}</span></div><div className="forecast-grid">{weather.forecast.map((day) => <article className="forecast-card ui-card" key={day.date}><h3>{new Date(`${day.date}T12:00:00`).toLocaleDateString(undefined, { weekday: 'short' })}</h3><p>{new Date(`${day.date}T12:00:00`).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}</p><strong>{Math.round(day.max_temperature_c)}°C <span>/ {Math.round(day.min_temperature_c)}°C</span></strong><div><span>{day.precipitation_mm} mm rain</span>{day.precipitation_probability_percent !== null && <span>{day.precipitation_probability_percent}% chance</span>}</div></article>)}</div></section>
      <section className="panel" aria-labelledby="advisory-heading">
        <h2 id="advisory-heading">Planning notes</h2>
        {weather.advisories?.length ? (
          <ul className="record-list">
            {weather.advisories.map((note) => (
              <li key={`${note.date}-${note.code}`}>
                <div><strong>{formatDate(note.date)}: {note.message}</strong><span className="meta-text">Why: {note.basis}</span></div>
              </li>
            ))}
          </ul>
        ) : <p className="meta-text">No rain, heat or wind threshold is crossed in this forecast.</p>}
        <p className="meta-text">Fixed rules applied to the provider forecast. They are not crop or irrigation prescriptions.</p>
      </section>
      <p className="weather-attribution"><WeatherAttribution attribution={weather.attribution} /> · Local time: {weather.timezone} · Observed {new Date(weather.current.observed_at).toLocaleString(undefined, { timeZone: weather.timezone })} · Retrieved {new Date(weather.fetched_at).toLocaleString(undefined, { timeZone: weather.timezone })}</p>
    </>}
  </section>;
}
