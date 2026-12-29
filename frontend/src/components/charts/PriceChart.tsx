import React from 'react';

export interface PricePoint { date: string; price: number; detail?: string }

/** Observed prices only. Missing intervals are not interpolated. */
export function PriceChart({ points, unit, intervalDays, label }: {
  points: PricePoint[]; unit: string; intervalDays: number; label: string;
}): React.ReactElement {
  const ordered = [...points].filter(p => Number.isFinite(p.price) && Number.isFinite(Date.parse(p.date))).sort((a,b) => Date.parse(a.date)-Date.parse(b.date));
  if (!ordered.length) return <p className="meta-text">No observed prices are available.</p>;
  const lo = Math.min(...ordered.map(p=>p.price)), hi = Math.max(...ordered.map(p=>p.price));
  const start = Date.parse(ordered[0].date), end = Date.parse(ordered[ordered.length-1].date);
  const padding = Math.max((hi-lo)*.08, Math.abs(hi)*.015, 1);
  const min = Math.max(0,lo-padding), max = hi+padding;
  const x = (p: PricePoint) => start===end ? 240 : 70+390*(Date.parse(p.date)-start)/(end-start);
  const y = (price: number) => 150-120*(price-min)/(max-min);
  const ticks = [min, (min+max)/2, max];
  const formatter = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 });
  return <div className="price-series-chart">
    <svg viewBox="0 0 480 182" role="img" aria-label={label}>
      <text x="70" y="14" className="chart-tick">{unit}</text>
      {ticks.map((tick,i)=><g key={i}><line className="chart-grid" x1="70" x2="460" y1={y(tick)} y2={y(tick)}/><text x="64" y={y(tick)+4} textAnchor="end" className="chart-tick">{formatter.format(tick)}</text></g>)}
      {ordered.map((p,i)=><g key={p.date}>{i>0&&Date.parse(p.date)-Date.parse(ordered[i-1].date)===intervalDays*86400000&&<line x1={x(ordered[i-1])} y1={y(ordered[i-1].price)} x2={x(p)} y2={y(p.price)} stroke="currentColor" strokeWidth="2"/>}<circle cx={x(p)} cy={y(p.price)} r="3" fill="currentColor"><title>{p.date}: {formatter.format(p.price)} {unit}{p.detail ? ' · '+p.detail : ''}</title></circle></g>)}
      <text x="70" y="173" className="chart-tick">{ordered[0].date}</text>
      {start!==end&&<text x="460" y="173" textAnchor="end" className="chart-tick">{ordered[ordered.length-1].date}</text>}
    </svg>
    <p className="meta-text">Observed range: {formatter.format(lo)}–{formatter.format(hi)} {unit}. Missing intervals are left blank.</p>
  </div>;
}
