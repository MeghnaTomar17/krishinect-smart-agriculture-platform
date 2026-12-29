import React, { FormEvent, useEffect, useState } from 'react';
import { LocationFields } from '../marketplace/LocationFields';
import { getErrorMessage } from '../../services/api';
import { mandiService } from '../../services/mandiService';
import type { MandiNearbyMarket, MandiSourceStatus } from '../../types/mandi';
import { formatDate } from '../../utils/format';
import { formatMandiPrice, SourceAttribution, marketTimestamp } from './MandiPresentation';

export function NearbyMarkets({ cropId }: { cropId: string }): React.ReactElement {
  const [origin, setOrigin] = useState({ latitude: '', longitude: '' });
  const [radius, setRadius] = useState('50');
  const [result, setResult] = useState<{markets: MandiNearbyMarket[]; radius: string; cropId: string; latitude: string; longitude: string} | null>(null);
  const markets = result && result.cropId === cropId && result.radius === radius && result.latitude === origin.latitude && result.longitude === origin.longitude ? result.markets : null;
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const ready = origin.latitude !== '' && origin.longitude !== '';

  const search = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(''); setResult(null);
    try {
      const found = await mandiService.getNearby({ ...origin, radius_km: radius, crop_id: cropId || undefined });
      setResult({ markets: found, radius, cropId, ...origin });
    } catch (err) {
      setResult(null);
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="panel nearby-markets" aria-labelledby="nearby-heading">
      <h2 id="nearby-heading">Markets near you</h2>
      <p className="meta-text">Limited verified location coverage. Only markets with a sourced location are listed; distance is straight-line, not road distance.</p>
      <form className="grid-form nearby-market-search" onSubmit={search}>
        <LocationFields value={origin} onChange={setOrigin} />
        <label>Radius (km)<input type="number" min="1" max="200" value={radius} required onChange={(event) => setRadius(event.target.value)} /></label>
        <button type="submit" disabled={busy || !ready}>{busy ? 'Finding markets…' : 'Find markets'}</button>
      </form>
      {busy && <p role="status" className="meta-text">Searching markets with known locations…</p>}
      {result && !markets && !busy && <p className="meta-text" role="status">Search again to apply the changed location or filters.</p>}
      {error && <div className="form-error" role="alert">{error}</div>}
      {markets?.length === 0 && <p className="meta-text" role="status">No markets with a known location are within {radius} km.</p>}
      {markets && markets.length > 0 && (
        <ul className="nearby-market-list">
          {markets.map((market) => (
            <li key={market.id} className="nearby-market-card">
              <div className="nearby-market-heading">
                <div><h3>{market.name}</h3><p className="meta-text">{[market.district, market.state].filter(Boolean).join(', ')}</p></div>
                <span className="nearby-market-distance">{market.distance_km} km</span>
              </div>
              <p className="meta-text nearby-location-source">Location: <SourceAttribution value={market.location_source} fallback="Source not stated" /></p>
              {market.latest_prices.length === 0 ? <p className="meta-text">No dated price observations available.</p> : (
                // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- keyboard users must be able to scroll the table region.
                <div className="table-wrap" role="region" tabIndex={0} aria-label={`Latest dated prices at ${market.name}`}>
                  <table className="data-table nearby-price-table">
                    <thead><tr><th scope="col">Commodity</th><th scope="col">Modal price</th><th scope="col">Observed on</th><th scope="col">Price source</th></tr></thead>
                    <tbody>{market.latest_prices.map((price) => (
                      <tr key={price.id}>
                        <td><strong>{price.crop?.name ?? 'Crop'}</strong><span className="meta-text">{price.variety || 'Variety not stated'}</span></td>
                        <td className="mandi-price-value"><strong>{formatMandiPrice(price.price_modal)}</strong><span className="meta-text">{price.unit ? `per ${price.unit}` : 'Unit not stated'}</span></td>
                        <td><time dateTime={price.price_date}>{formatDate(price.price_date)}</time></td>
                        <td><SourceAttribution value={price.source}/><span className="meta-text">{price.import_run_id ? 'Import recorded' : 'No import record'}</span>{price.is_stale && <span className="meta-text">Out of date</span>}</td>
                      </tr>
                    ))}</tbody>
                  </table>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function SourceStatus({ refreshKey = 0, showDiagnostics = false }: { refreshKey?: number; showDiagnostics?: boolean } = {}): React.ReactElement {
  const [sources, setSources] = useState<MandiSourceStatus[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    let active = true;
    mandiService.getSources()
      .then((data) => { if (active) { setSources(data); setFailed(false); } })
      .catch(() => { if (active) { setSources(null); setFailed(true); } });
    return () => { active = false; };
  }, [retry, refreshKey]);

  if (failed && !sources) return <p className="meta-text" role="alert">Market source status unavailable. Price records are dated observations, not live rates. <button type="button" className="text-button" onClick={() => { setFailed(false); setRetry(n => n + 1); }}>Retry source status</button></p>;
  if (!sources) return <p className="meta-text" role="status">Checking market source status. Price records are dated observations, not live rates.</p>;
  if (sources.length === 0) {
    return <p className="notice">No approved market data source has been imported. Any rows shown are not verified market data.</p>;
  }
  return (
    <ul className="mandi-source-list" aria-label="Market data sources">
      {sources.map((source) => (
        <li key={source.source} className="mandi-source-entry">
          <div className="mandi-source-heading">
            <strong>{source.source === 'agmarknet-ogd' ? 'AGMARKNET' : <SourceAttribution value={source.source}/>}</strong>
            <span className="meta-text">{source.licence}{source.reference && <> · <SourceAttribution value={source.reference}/></>}</span>
          </div>
          <dl className="mandi-status-facts mandi-freshness">
            <div><dt>Latest observation</dt><dd>{source.latest_observation ? formatDate(source.latest_observation) : 'No observations'}</dd></div>
            <div><dt>Last successful data update</dt><dd>{marketTimestamp(source.last_successful_import_at)}</dd></div>
            <div><dt>Freshness</dt><dd><span className={`mandi-freshness-label ${!source.latest_observation || source.is_stale ? 'is-stale' : 'is-recent'}`}>{!source.latest_observation ? 'No observations' : source.is_stale ? 'Out of date' : 'Recent observations'}</span></dd></div>
          </dl>
          {showDiagnostics && <p className="meta-text">Last completed import: {marketTimestamp(source.last_imported_at)} · Rejected rows: {source.rejected_count}</p>}
        </li>
      ))}
    </ul>
  );
}
