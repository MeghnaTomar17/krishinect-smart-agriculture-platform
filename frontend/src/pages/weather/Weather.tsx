import React, { useCallback, useEffect, useState } from 'react';
import { mapService } from '../../services/mapService';
import { weatherService } from '../../services/weatherService';
import type { GeoJSONFeature } from '../../types/map';
import type { WeatherRead } from '../../types/weather';
import { formatDate } from '../../utils/format';

export default function Weather(): React.ReactElement {
  const [farms, setFarms] = useState<GeoJSONFeature[]>([]);
  const [farmId, setFarmId] = useState('');
  const [weather, setWeather] = useState<WeatherRead | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [farmError, setFarmError] = useState('');

  const refresh = useCallback(async (id: string) => {
    if (!id) return;
    setLoading(true);
    setError('');
    try { setWeather(await weatherService.getFarmWeather(id)); }
    catch { setWeather(null); setError('Weather data is currently unavailable. Check provider setup and try again.'); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => {
    let active = true;
    void mapService.listFarms().then((result) => {
      if (!active) return;
      const available = result.features;
      setFarms(available);
      if (available.length) {
        const wanted = new URLSearchParams(window.location.search).get('field_id');
        const chosen = available.find((farm) => farm.properties.id === wanted) ?? available[0];
        setFarmId(chosen.properties.id);
        void refresh(chosen.properties.id);
      } else setLoading(false);
    }).catch(() => { if (active) { setFarmError('Your fields could not be loaded.'); setLoading(false); } });
    return () => { active = false; };
  }, [refresh]);

  return <section className="insights-page">
    <header className="page-header"><div><p className="eyebrow">FIELD CONDITIONS</p><h1>Weather</h1><p className="page-subtitle">Current conditions and a seven-day outlook for your field.</p></div>
      <div className="weather-actions"><label htmlFor="weather-farm">Field</label><select id="weather-farm" value={farmId} disabled={!farms.length} onChange={(event) => { setFarmId(event.target.value); void refresh(event.target.value); }}>{farms.map((farm) => <option key={farm.properties.id} value={farm.properties.id}>{farm.properties.name}</option>)}</select><button type="button" className="ui-button ui-button--secondary" disabled={!farmId || loading} onClick={() => void refresh(farmId)}>Refresh</button></div>
    </header>
    {farmError && <p className="state-banner error" role="alert">{farmError}</p>}
    {!farmError && farms.length === 0 && <div className="state-card ui-card"><h2>Add a field</h2><p>Weather is shown for a saved field. Draw one on the field map to continue.</p></div>}
    {loading && <div className="weather-grid" aria-label="Loading weather"><div className="weather-skeleton"/><div className="weather-skeleton"/></div>}
    {!loading && error && <div className="state-card ui-card" role="alert"><h2>Weather unavailable</h2><p>{error}</p><button type="button" className="ui-button ui-button--secondary" onClick={() => void refresh(farmId)}>Try again</button></div>}
    {!loading && weather && <>
      <div className="weather-current ui-card"><div><p className="eyebrow">CURRENT CONDITIONS · {farms.find((farm) => farm.properties.id === farmId)?.properties.name}</p><strong className="weather-temperature">{Math.round(weather.current.temperature_c)}°</strong><p>Feels like {Math.round(weather.current.feels_like_c)}°C</p></div><dl className="weather-facts"><div><dt>Humidity</dt><dd>{weather.current.relative_humidity_percent}%</dd></div><div><dt>Wind</dt><dd>{weather.current.wind_speed_kmh} km/h</dd></div><div><dt>Precipitation</dt><dd>{weather.current.precipitation_mm} mm</dd></div></dl></div>
      <section className="weather-outlook"><div className="section-heading"><div><p className="eyebrow">PLANNING WINDOW</p><h2>7-day forecast</h2></div><span>{weather.is_stale ? 'Cached · may be out of date' : `Updated ${new Date(weather.fetched_at).toLocaleString()}`}</span></div><div className="forecast-grid">{weather.forecast.map((day) => <article className="forecast-card ui-card" key={day.date}><h3>{new Date(`${day.date}T12:00:00`).toLocaleDateString(undefined, { weekday: 'short' })}</h3><p>{new Date(`${day.date}T12:00:00`).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}</p><strong>{Math.round(day.max_temperature_c)}° <span>/ {Math.round(day.min_temperature_c)}°</span></strong><div><span>{day.precipitation_mm} mm rain</span>{day.precipitation_probability_percent !== null && <span>{day.precipitation_probability_percent}% chance</span>}</div></article>)}</div></section>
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
      <p className="weather-attribution">{weather.attribution} · Local time: {weather.timezone} · Observed {new Date(weather.current.observed_at).toLocaleString()}</p>
    </>}
  </section>;
}
