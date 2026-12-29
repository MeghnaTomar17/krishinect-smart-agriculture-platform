import { PriceChart } from '../../components/charts/PriceChart';
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { NearbyMarkets, SourceStatus } from '../../components/mandi/NearbyMarkets';
import { formatMandiPrice, SourceAttribution } from '../../components/mandi/MandiPresentation';
import { getErrorMessage } from '../../services/api';
import { mandiService } from '../../services/mandiService';
import type { MandiDashboardCard, MandiFilterOptions, MandiPrice, MandiTrend } from '../../types/mandi';

export default function MandiPrices(): React.ReactElement {
  const [filters, setFilters] = useState<MandiFilterOptions | null>(null);
  const [cards, setCards] = useState<MandiDashboardCard[]>([]);
  const [prices, setPrices] = useState<MandiPrice[]>([]);
  const [trend, setTrend] = useState<MandiTrend | null>(null);
  const [state, setState] = useState('');
  const [district, setDistrict] = useState('');
  const [cropId, setCropId] = useState('');
  const [page, setPage] = useState(1);
  const [detail, setDetail] = useState({ market: '', variety: '', unit: '', from_date: '', to_date: '' });
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState<number | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [filterError, setFilterError] = useState('');
  const [trendError, setTrendError] = useState('');
  const [retry, setRetry] = useState(0);
  const generation = useRef(0);
  const invalidate = useCallback(() => { generation.current++; }, []);
  useEffect(() => {
    let active = true;
    setFilterError('');
    mandiService.getFilters().then(data => { if (active) setFilters(data); }).catch(() => { if (active) setFilterError('Filter choices could not be loaded.'); });
    return () => { active = false; };
  }, [retry]);

  const loadData = useCallback(async () => {
    const request = ++generation.current;
    setLoading(true);
    setError(''); setTrendError(''); setCards([]); setPrices([]); setTrend(null); setPages(1); setTotal(null);
    try {
      const [cardData, priceData] = await Promise.all([
        mandiService.getDashboard(state || undefined),
        mandiService.getPrices({
          page,
          page_size: 10,
          state: state || undefined,
          district: district || undefined,
          crop_id: cropId || undefined,
          market: detail.market || undefined,
          variety: detail.variety || undefined,
          unit: detail.unit || undefined,
          from_date: detail.from_date || undefined,
          to_date: detail.to_date || undefined,
        }),
      ]);
      if (generation.current !== request) return;
      setCards(cardData);
      setPrices(priceData.items);
      setPages(priceData.pages);
      setTotal(Number.isFinite(priceData.total) ? priceData.total : null);

      if (cropId && state) {
        try { const trendData = await mandiService.getHistory({
          crop_id: cropId,
          state,
          district: district || undefined,
          days: 30,
          unit: detail.unit || undefined,
        });
        if (generation.current === request) setTrend(trendData);
        } catch (err) { if (generation.current === request) setTrendError(getErrorMessage(err)); }
      } else {
        setTrend(null);
      }
    } catch (err) {
      if (generation.current === request) setError(getErrorMessage(err));
    } finally {
      if (generation.current === request) setLoading(false);
    }
  }, [state, district, cropId, page, detail]);

  useEffect(() => {
    void loadData();
    return invalidate;
  }, [loadData, invalidate, retry]);

  return (
    <div className="page mandi-page">
      <header className="page-header"><div><h1>Mandi Prices</h1><p className="page-subtitle">Dated mandi price records with state, district, and commodity filters. Not live trading rates.</p></div><button type="button" className="secondary-button" disabled={loading} onClick={() => setRetry(n => n + 1)}>Refresh records</button></header>
      <section className="panel mandi-source-panel" aria-label="Source and coverage"><h2>Source and freshness</h2><SourceStatus refreshKey={retry} />
        {filters && !filterError && <dl className="mandi-status-facts mandi-coverage"><div><dt>States / UTs</dt><dd>{filters.states.length}</dd></div><div><dt>Available commodities</dt><dd>{filters.crops.length}</dd></div><div><dt>Matching observations</dt><dd>{total === null ? 'Not available' : total.toLocaleString('en-IN')}</dd></div></dl>}
      </section>

      {filterError && <p className="form-error" role="alert">{filterError} <button type="button" className="text-button" onClick={() => setRetry(n=>n+1)}>Retry filter choices</button></p>}
      <section className="panel mandi-filter-panel" aria-label="Price filters">
      <div className="aligned-filter-grid mandi-location-filters">
        <label>
          State
        <select
          aria-label="State"
          value={state}
          onChange={(e) => {
            setPage(1);
            setDistrict('');
            setState(e.target.value);
          }}
        >
          <option value="">All states</option>
          {filters?.states.map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
        </label>
        <label>
          District
        <select
          aria-label="District"
          value={district}
          onChange={(e) => {
            setPage(1);
            setDistrict(e.target.value);
          }}
        >
          <option value="">All districts</option>
          {filters?.districts.map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
        </label>
        <label>
          Commodity
        <select
          aria-label="Commodity"
          value={cropId}
          onChange={(e) => {
            setPage(1);
            setCropId(e.target.value);
          }}
        >
          <option value="">All commodities</option>
          {filters?.crops.map((crop) => (
            <option key={crop.id} value={crop.id}>
              {crop.name}
            </option>
          ))}
        </select>
        </label>
      </div>

      <form
        className="grid-form aligned-filter-grid mandi-detail-filters"
        aria-label="Filter price records"
        onSubmit={(event) => {
          event.preventDefault();
          const data = new FormData(event.currentTarget);
          const read = (name: string) => String(data.get(name) ?? '').trim();
          setPage(1);
          setDetail({ market: read('market'), variety: read('variety'), unit: read('unit'), from_date: read('from_date'), to_date: read('to_date') });
        }}
      >
        <label>Market<input name="market" maxLength={255} /></label>
        <label>Variety<input name="variety" maxLength={128} /></label>
        <label>Unit<select name="unit" defaultValue=""><option value="">Any unit</option><option value="kg">kg</option><option value="quintal">quintal</option><option value="tonne">tonne</option></select></label>
        <label>From date<input name="from_date" type="date" /></label>
        <label>To date<input name="to_date" type="date" /></label>
        <button type="submit">Apply to records</button>
      </form>
      </section>

      {error && <div className="form-error" role="alert">{error} <button type="button" className="text-button" onClick={() => setRetry(n=>n+1)}>Try again</button></div>}

      {loading ? (
        <div className="page-loading" role="status">Loading mandi prices...</div>
      ) : !error && (
        <section className="mandi-records">
          <h2>Daily price records</h2>
          {prices.length === 0 ? <p className="empty-panel">No price records match these filters.</p> : (
          // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- keyboard users must be able to scroll the table region.
          <div className="table-wrap mandi-daily-table-wrap" tabIndex={0} role="region" aria-label="Daily mandi price table">
            <table className="data-table mandi-daily-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Commodity</th>
                  <th>State</th>
                  <th>District</th>
                  <th>Mandi</th>
                  <th>Min</th>
                  <th>Modal</th>
                  <th>Max</th>
                  <th>Unit</th>
                  <th>Variety</th>
                  <th>Provenance</th>
                </tr>
              </thead>
              <tbody>
                {prices.map((price) => (
                  <tr key={price.id}>
                    <td><time dateTime={price.price_date}>{price.price_date}</time></td>
                    <td>{price.crop?.name ?? '-'}</td>
                    <td>{price.state}</td>
                    <td>{price.district ?? '-'}</td>
                    <td>{price.mandi_name ?? '-'}</td>
                    <td className="mandi-price-value">{formatMandiPrice(price.price_min)}</td>
                    <td className="mandi-price-value">{formatMandiPrice(price.price_modal)}</td>
                    <td className="mandi-price-value">{formatMandiPrice(price.price_max)}</td>
                    <td>{price.unit ?? 'Not stated'}</td>
                    <td>{price.variety || 'Not stated'}</td>
                    <td><SourceAttribution value={price.source}/> · {price.import_run_id ? 'Import recorded' : 'No import record'}{price.is_stale ? ' · Out of date' : ''}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>)}
        </section>
      )}

      {pages > 1 && (
        <div className="pagination mandi-record-pagination" aria-label="Daily price pages">
          <button type="button" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
          <span>Page {page} of {pages}</span>
          <button type="button" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>Next</button>
        </div>
      )}

      {cards.length > 0 && (
        <section className="dashboard-cards">
          <h2>Market snapshot{state ? ` · ${state}` : ''}</h2><p className="meta-text">Latest dated records by market and crop; the detailed table applies the selected filters.</p>
          <div className="stats-grid">
            {cards.map((card) => (
              <div key={`${card.crop_slug}-${card.state}-${card.district}-${card.market_id ?? card.mandi_name}-${card.variety}-${card.unit}-${card.source}`} className="stat-card mandi-card">
                <span className="stat-label">
                  {card.crop_name} · {card.state}
                  {card.district ? ` · ${card.district}` : ''}
                </span>
                <strong>{formatMandiPrice(card.latest_modal)}{card.unit ? ` / ${card.unit}` : ''}</strong>
                <span className="meta-text">{[card.mandi_name, card.price_date].filter(Boolean).join(' · ')}</span>
                <span className="meta-text">{card.variety || "Variety not stated"} · <SourceAttribution value={card.source}/> · {card.import_run_id ? "Import recorded" : "No import record"}{card.is_stale ? " · Out of date" : ""}</span>
                <span className="meta-text">
                  {card.change_percent !== null
                    ? `${card.change_percent >= 0.05 ? '+' : ''}${(Math.abs(card.change_percent) < 0.05 ? 0 : card.change_percent).toFixed(1)}% vs previous`
                    : 'No prior record'}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}

      {trendError && <p className="form-error" role="alert">Price trend could not be loaded: {trendError}</p>}
      {trend && trend.points.length > 0 && (
        <section className="trend-section">
          <h2>30-day observed trend</h2>
          <p className="meta-text">Based on commodity, state, district and selected unit; market, variety and date text filters apply to the table only.</p>
          {trend.series && (
            <p className="meta-text">
              One series: {[trend.series.mandi_name, trend.series.variety, trend.series.unit ? `per ${trend.series.unit}` : null].filter(Boolean).join(' · ')}{trend.series.source && <> · <SourceAttribution value={trend.series.source}/></>}
              {(trend.series_count ?? 0) > 1 ? `. ${trend.series_count} series match these filters; they are not mixed.` : ''}
            </p>
          )}
          <div className="panel">
            <PriceChart points={trend.points.map(point=>({date:point.price_date,price:Number(point.price_modal)}))} unit={trend.series?.unit ? `INR/${trend.series.unit}` : 'INR (unit not stated)'} intervalDays={1} label="Observed daily modal prices for the selected series"/>
            <details><summary>Daily observations ({trend.points.length})</summary>
          <div className="trend-list">
            {trend.points.map((point) => (
              <div key={point.price_date} className="trend-item">
                <span>{point.price_date}</span>
                <strong>{formatMandiPrice(point.price_modal)}</strong>
                <span className="meta-text">
                  {formatMandiPrice(point.price_min)} - {formatMandiPrice(point.price_max)}
                </span>
              </div>
            ))}
          </div></details></div>
        </section>
      )}

      <NearbyMarkets cropId={cropId} />
    </div>
  );
}
