import React, { FormEvent, useEffect, useState } from 'react';
import { LocationFields } from '../marketplace/LocationFields';
import { getErrorMessage } from '../../services/api';
import { mandiService } from '../../services/mandiService';
import type { MandiNearbyMarket, MandiSourceStatus } from '../../types/mandi';
import { formatDate } from '../../utils/format';

export function NearbyMarkets({ cropId }: { cropId: string }): React.ReactElement {
  const [origin, setOrigin] = useState({ latitude: '', longitude: '' });
  const [radius, setRadius] = useState('50');
  const [markets, setMarkets] = useState<MandiNearbyMarket[] | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const ready = origin.latitude !== '' && origin.longitude !== '';

  const search = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      setMarkets(await mandiService.getNearby({ ...origin, radius_km: radius, crop_id: cropId || undefined }));
    } catch (err) {
      setMarkets(null);
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="panel" aria-labelledby="nearby-heading">
      <h2 id="nearby-heading">Markets near you</h2>
      <p className="meta-text">Straight-line distance, not road distance. Only markets with a sourced location are listed.</p>
      <form className="grid-form" onSubmit={search}>
        <LocationFields value={origin} onChange={setOrigin} />
        <label>Radius (km)<input type="number" min="1" max="200" value={radius} required onChange={(event) => setRadius(event.target.value)} /></label>
        <button type="submit" disabled={busy || !ready}>Find markets</button>
      </form>
      {error && <div className="form-error" role="alert">{error}</div>}
      {markets?.length === 0 && <p className="meta-text" role="status">No markets with a known location are within {radius} km.</p>}
      {markets && markets.length > 0 && (
        <ul className="record-list">
          {markets.map((market) => (
            <li key={market.id}>
              <div>
                <strong>{market.name} · {market.distance_km} km</strong>
                <span className="meta-text">{[market.district, market.state].filter(Boolean).join(', ')} · location: {market.location_source}</span>
                {market.latest_prices.map((price) => (
                  <span key={price.id}>
                    {price.crop?.name ?? 'Crop'}{price.variety ? ` (${price.variety})` : ''}: ₹{price.price_modal}{price.unit ? ` per ${price.unit}` : ''} on {formatDate(price.price_date)} · {price.source || "Unverified source"} · {price.import_run_id ? "Import recorded" : "No import record"}{price.is_stale ? " · Out of date" : ""}
                  </span>
                ))}
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function SourceStatus(): React.ReactElement {
  const [sources, setSources] = useState<MandiSourceStatus[] | null>(null);

  useEffect(() => {
    let active = true;
    mandiService.getSources()
      .then((data) => { if (active) setSources(data); })
      .catch(() => { if (active) setSources(null); });
    return () => { active = false; };
  }, []);

  if (!sources) return <p className="meta-text">Price records are dated observations, not live rates.</p>;
  if (sources.length === 0) {
    return <p className="notice">No approved market data source has been imported. Any rows shown are not verified market data.</p>;
  }
  return (
    <ul className="meta-text">
      {sources.map((source) => (
        <li key={source.source}>
          {source.source} ({source.licence}): latest observation {source.latest_observation ? formatDate(source.latest_observation) : 'none'}
          {source.is_stale ? ' · out of date' : ''}
        </li>
      ))}
    </ul>
  );
}
