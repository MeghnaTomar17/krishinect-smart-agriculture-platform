import React, { useCallback, useEffect, useState } from 'react';
import { NearbyMarkets, SourceStatus } from '../../components/mandi/NearbyMarkets';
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
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [filterData, cardData, priceData] = await Promise.all([
        filters ? Promise.resolve(filters) : mandiService.getFilters(),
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
      if (!filters) setFilters(filterData);
      setCards(cardData);
      setPrices(priceData.items);
      setPages(priceData.pages);

      if (cropId && state) {
        const trendData = await mandiService.getHistory({
          crop_id: cropId,
          state,
          district: district || undefined,
          days: 30,
        });
        setTrend(trendData);
      } else {
        setTrend(null);
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [filters, state, district, cropId, page, detail]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  return (
    <div className="page mandi-page">
      <h1>Mandi Prices</h1>
      <p className="page-subtitle">Dated mandi price records with state, district, and crop filters</p>
      <SourceStatus />

      <div className="filters-panel">
        <select
          aria-label="State"
          value={state}
          onChange={(e) => {
            setPage(1);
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
        <select
          aria-label="Crop"
          value={cropId}
          onChange={(e) => {
            setPage(1);
            setCropId(e.target.value);
          }}
        >
          <option value="">All crops</option>
          {filters?.crops.map((crop) => (
            <option key={crop.id} value={crop.id}>
              {crop.name}
            </option>
          ))}
        </select>
      </div>

      <form
        className="panel grid-form"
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

      {error && <div className="form-error">{error}</div>}

      {cards.length > 0 && (
        <section className="dashboard-cards">
          <h2>Market snapshot</h2>
          <div className="stats-grid">
            {cards.map((card) => (
              <div key={`${card.crop_slug}-${card.state}-${card.district}-${card.market_id ?? card.mandi_name}-${card.variety}-${card.unit}-${card.source}`} className="stat-card mandi-card">
                <span className="stat-label">
                  {card.crop_name} · {card.state}
                  {card.district ? ` · ${card.district}` : ''}
                </span>
                <strong>₹{card.latest_modal}{card.unit ? ` / ${card.unit}` : ''}</strong>
                <span className="meta-text">{[card.mandi_name, card.price_date].filter(Boolean).join(' · ')}</span>
                <span className="meta-text">{card.variety || "Variety not stated"} · {card.source || "Unverified source"} · {card.import_run_id ? "Import recorded" : "No import record"}{card.is_stale ? " · Out of date" : ""}</span>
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

      {loading ? (
        <div className="page-loading">Loading mandi prices...</div>
      ) : (
        <section>
          <h2>Daily price records</h2>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Crop</th>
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
                    <td>{price.price_date}</td>
                    <td>{price.crop?.name ?? '-'}</td>
                    <td>{price.state}</td>
                    <td>{price.district ?? '-'}</td>
                    <td>{price.mandi_name ?? '-'}</td>
                    <td>₹{price.price_min}</td>
                    <td>₹{price.price_modal}</td>
                    <td>₹{price.price_max}</td>
                    <td>{price.unit ?? 'Not stated'}</td>
                    <td>{price.variety || 'Not stated'}</td>
                    <td>{price.source || 'Unverified source'} · {price.import_run_id ? 'Import recorded' : 'No import record'}{price.is_stale ? ' · Out of date' : ''}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {trend && trend.points.length > 0 && (
        <section className="trend-section">
          <h2>30-day trend</h2>
          {trend.series && (
            <p className="meta-text">
              One series: {[trend.series.mandi_name, trend.series.variety, trend.series.unit ? `per ${trend.series.unit}` : null, trend.series.source].filter(Boolean).join(' · ')}
              {(trend.series_count ?? 0) > 1 ? `. ${trend.series_count} series match these filters; they are not mixed.` : ''}
            </p>
          )}
          <div className="trend-list">
            {trend.points.map((point) => (
              <div key={point.price_date} className="trend-item">
                <span>{point.price_date}</span>
                <strong>₹{point.price_modal}</strong>
                <span className="meta-text">
                  ₹{point.price_min} - ₹{point.price_max}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}

      <NearbyMarkets cropId={cropId} />

      {pages > 1 && (
        <div className="pagination">
          <button type="button" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
            Previous
          </button>
          <span>
            Page {page} of {pages}
          </span>
          <button type="button" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>
            Next
          </button>
        </div>
      )}
    </div>
  );
}
