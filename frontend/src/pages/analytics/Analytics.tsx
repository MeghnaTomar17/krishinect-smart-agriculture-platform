import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { analyticsService } from '../../services/analyticsService';
import { mandiService } from '../../services/mandiService';
import type { BuyerAnalytics, FarmerAnalytics } from '../../types/analytics';
import type { MandiDashboardCard } from '../../types/mandi';
import { label } from '../../utils/format';
import { formatMandiPrice } from '../../components/mandi/MandiPresentation';

function dateRange(days: number): [string, string] {
  const end = new Date(); const start = new Date(); start.setDate(end.getDate() - (days - 1));
  const localDate = (value: Date) => new Date(value.getTime() - value.getTimezoneOffset() * 60_000).toISOString().slice(0, 10);
  return [localDate(start), localDate(end)];
}

function ActivityChart({ points }: { points: FarmerAnalytics['listings_created'] }): React.ReactElement {
  const max = Math.max(1, ...points.map((point) => point.count));
  const pointsString = points.map((point, index) => `${points.length < 2 ? 50 : index * (100 / (points.length - 1))},${90 - point.count / max * 76}`).join(' ');
  const firstNonzero = points.findIndex((point) => point.count > 0);
  const firstY = firstNonzero < 0 ? 90 : 90 - points[firstNonzero].count / max * 76;
  const firstX = points.length < 2 ? 50 : firstNonzero * (100 / (points.length - 1));
  return <><p className="meta-text">Listings per day · scale 0–{max}</p><svg className="activity-chart" viewBox="0 0 100 100" role="img" aria-label={`Listing activity: ${points.reduce((sum, point) => sum + point.count, 0)} listings across ${points.length} dates.`} preserveAspectRatio="none"><line x1="0" y1="90" x2="100" y2="90"/><polyline points={pointsString} fill="none" stroke="currentColor" strokeWidth="2.5" vectorEffect="non-scaling-stroke"/>{points.length === 1 && <circle cx={firstX} cy={firstY} r="2" fill="currentColor"/>}</svg><details className="analytics-data"><summary>View daily listing counts</summary><div className="table-wrap"><table><thead><tr><th scope="col">Date</th><th scope="col">Listings created</th></tr></thead><tbody>{points.map(point => <tr key={point.date}><td>{point.date}</td><td>{point.count}</td></tr>)}</tbody></table></div></details></>;
}

export default function Analytics(): React.ReactElement {
  const { user } = useAuth(); const role = user?.role; const farmer = role === 'farmer';
  const [range, setRange] = useState(30); const [data, setData] = useState<FarmerAnalytics | null>(null);
  const [market, setMarket] = useState<MandiDashboardCard[]>([]); const [loading, setLoading] = useState(true);
  const [error, setError] = useState(''); const [marketError, setMarketError] = useState('');
  const [buyer, setBuyer] = useState<BuyerAnalytics | null>(null);
  const requestGeneration = useRef(0);
  const invalidate = useCallback(() => { requestGeneration.current++; }, []);
  const load = useCallback(async () => {
    const request = ++requestGeneration.current;
    setLoading(true); setError(''); setMarketError('');
    try {
      if (farmer) {
        const [from, to] = dateRange(range);
        const next = await analyticsService.getFarmer(from, to);
        if (requestGeneration.current === request) setData(next);
      } else if (role === 'buyer') {
        const next = await analyticsService.getBuyer();
        if (requestGeneration.current === request) setBuyer(next);
      }
    } catch { if (requestGeneration.current === request) setError('Analytics could not be loaded. Try refreshing in a moment.'); }
    if (requestGeneration.current !== request) return;
    try { const next = await mandiService.getDashboard(undefined, 8); if (requestGeneration.current === request) setMarket(next); }
    catch { if (requestGeneration.current === request) { setMarket([]); setMarketError('Mandi price summary is unavailable.'); } }
    finally { if (requestGeneration.current === request) setLoading(false); }
  }, [farmer, range, role]);
  useEffect(() => { void load(); return invalidate; }, [load, invalidate]);
  const createdTotal = data?.listings_created.reduce((sum, point) => sum + point.count, 0) ?? 0;

  return <section className="insights-page">
    <header className="page-header"><div><h1>Analytics</h1><p className="page-subtitle">A clear view of {farmer ? 'your fields, listings and market prices' : 'your inquiries and market prices'}.</p></div><button type="button" className="ui-button ui-button--secondary" onClick={() => void load()} disabled={loading}>Refresh</button></header>
    {farmer && <div className="analytics-toolbar aligned-filter-toolbar"><div className="filter-field"><label htmlFor="analytics-range">Listing activity period</label><select id="analytics-range" value={range} onChange={(event) => setRange(Number(event.target.value))}><option value={7}>Last 7 days</option><option value={30}>Last 30 days</option><option value={90}>Last 90 days</option><option value={365}>Last 365 days</option></select></div></div>}
    {loading && <div className="analytics-skeleton" aria-label="Loading analytics"><span/><span/><span/></div>}
    {!loading && error && <div className="state-card ui-card" role="alert"><h2>Analytics unavailable</h2><p>{error}</p><button className="ui-button ui-button--secondary" onClick={() => void load()} type="button">Try again</button></div>}
    {!loading && !error && farmer && data && <>
      <div className="analytics-stat-grid"><article className="analytics-stat ui-card"><span>Listings created</span><strong>{createdTotal}</strong><small>{data.from_date} to {data.to_date}</small></article><article className="analytics-stat ui-card"><span>Active listings</span><strong>{data.current_status_counts.active ?? 0}</strong><small>Currently available</small></article><article className="analytics-stat ui-card"><span>Active fields</span><strong>{data.farm_count}</strong><small>{data.farm_area_hectares.toLocaleString()} ha recorded</small></article></div>
      <div className="analytics-content-grid"><section className="analytics-panel ui-card"><div className="section-heading"><div><p className="eyebrow">LISTING ACTIVITY</p><h2>Created by day</h2></div><span>{createdTotal} total</span></div>{createdTotal ? <><ActivityChart points={data.listings_created}/><div className="chart-period"><span>{data.from_date}</span><span>{data.to_date}</span></div></> : <div className="inline-empty">No listings were created in this period.</div>}</section>
      <section className="analytics-panel ui-card"><p className="eyebrow">AVAILABLE QUANTITY</p><h2>By unit</h2>{data.available_quantity_by_unit.length ? <ul className="metric-list">{data.available_quantity_by_unit.map((item) => <li key={item.unit}><span>{item.unit}</span><strong>{Number(item.quantity).toLocaleString()}</strong></li>)}</ul> : <div className="inline-empty">No active listing quantity to summarize.</div>}</section></div>
      <div className="two-column">
        <CountPanel title="Crop cycles by stage" counts={data.crop_cycles_by_status ?? {}} empty="No crop cycles recorded on active fields." />
        <CountPanel title="Predictions in this period" counts={data.predictions_by_module ?? {}} empty="No predictions saved in this period." names={{ M01: 'Crop recommendation', M02: 'Fertilizer recommendation', M03: 'Disease detection', M04: 'Regional yield', M05: 'Soil moisture' }} />
        <CountPanel title="Inquiries received in this period" counts={data.inquiries_by_status ?? {}} empty="No inquiries in this period." />
        <CountPanel title="Soil readings on active fields" counts={data.soil_observations ? { recorded: data.soil_observations } : {}} empty="No soil readings recorded." />
      </div>
      <MarketSummary cards={market} error={marketError}/><p className="analytics-note">Quantities are shown by recorded unit. Sales and order totals are unavailable because this workspace has no completed order workflow.</p>
    </>}
    {!loading && !error && !farmer && buyer && (
      <div className="two-column">
        <CountPanel title="Your inquiries" counts={buyer.inquiries_by_status} empty="You have not sent an inquiry yet." />
        <CountPanel title="Activity" counts={{ saved_listings: buyer.favorite_count, conversations: buyer.conversation_count }} empty="No activity yet." />
      </div>
    )}
    {!loading && !error && !farmer && <MarketSummary cards={market} error={marketError}/>}
  </section>;
}

function CountPanel({ title, counts, empty, names = {} }: { title: string; counts: Record<string, number>; empty: string; names?: Record<string, string> }): React.ReactElement {
  const rows = Object.values(counts).some(value => value > 0) ? Object.entries(counts) : [];
  return (
    <section className="analytics-panel ui-card">
      <h2>{title}</h2>
      {rows.length === 0 ? <div className="inline-empty">{empty}</div> : (
        <ul className="metric-list">{rows.map(([key, value]) => <li key={key}><span>{names[key] ?? label(key)}</span><strong>{value}</strong></li>)}</ul>
      )}
    </section>
  );
}

function MarketSummary({ cards, error }: { cards: MandiDashboardCard[]; error: string }): React.ReactElement {
  return <section className="analytics-panel ui-card"><div className="section-heading"><div><p className="eyebrow">MARKET CONTEXT</p><h2>Latest mandi prices</h2></div><Link to="/mandi">Explore prices</Link></div>{error ? <p role="status">{error}</p> : cards.length ? <ul className="market-summary">{cards.map((item) => <li key={`${item.crop_slug}-${item.state}-${item.district ?? ''}-${item.mandi_name}-${item.variety}-${item.unit}-${item.source}`}><span><strong>{item.crop_name}</strong><small>{item.district ? `${item.district}, ` : ''}{item.state}</small></span><strong>{formatMandiPrice(item.latest_modal)}{item.unit && <small> / {item.unit}</small>}</strong></li>)}</ul> : <div className="inline-empty">No mandi prices are available for this market.</div>}</section>;
}
