import {useEffect, useState, type FormEvent} from 'react';
import {api, getErrorMessage} from '../../services/api';
import {PriceChart} from '../../components/charts/PriceChart';
import {ErrorNotice, Loading} from '../../components/common/States';

type Horizon = 7 | 14 | 28;
type Series = {series_id:string; state:string; district:string; market:string; commodity:string; commodity_code:string; variety:string; grade:string};
type Metadata = {forecast_status:'unavailable'|'qualified_private_historical_snapshot'; history_available:boolean; history_cutoff:string|null; forecast_cutoff:string|null; limitations:string; provenance:string; model_version:string|null};
type Support = {series:Series[]; forecast_support:Record<string,Horizon[]>};
type Point = {week:string; price:number; reporting_days:number};
type History = {series_id:string; unit:string; source_cutoff:string; points:Point[]};
type Forecast = {series_id:string; horizon_days:Horizon; forecast_price:number; origin:string; target_week:string; last_observation_week:string; candidate:string; unit:string; model_version:string; limitations:string};
const base='/api/v1/price-forecasting';

function ObservedPrices({points, unit}:{points:Point[];unit:string}) {
  return <><PriceChart points={points.map(p=>({date:p.week,price:p.price,detail:`${p.reporting_days} reporting days`}))} unit={unit} intervalDays={7} label="Observed weekly modal-price medians, with missing weeks left blank"/>
    <details className="price-series-chart"><summary>Observed price records ({points.length})</summary>
    {/* eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- keyboard users must be able to scroll the table region. */}
    <div className="table-wrap" tabIndex={0} role="region" aria-label="Observed price table"><table className="data-table"><thead><tr><th>Week ending</th><th>{unit}</th><th>Reporting days</th></tr></thead><tbody>{points.map(p=><tr key={p.week}><td>{p.week}</td><td>{p.price.toFixed(2)}</td><td>{p.reporting_days}</td></tr>)}</tbody></table></div></details></>;
}
export default function PriceForecasting(){
  const [metadata,setMetadata]=useState<Metadata|null>(null), [support,setSupport]=useState<Support|null>(null);
  const [loading,setLoading]=useState(true), [error,setError]=useState(''), [retry,setRetry]=useState(0);
  const [commodity,setCommodity]=useState(''), [series,setSeries]=useState(''), [horizon,setHorizon]=useState<Horizon>(7);
  const [history,setHistory]=useState<History|null>(null), [historyError,setHistoryError]=useState(''), [historyLoading,setHistoryLoading]=useState(false);
  const [request,setRequest]=useState<{series_id:string;horizon_days:Horizon}|null>(null);
  const [result,setResult]=useState<Forecast|null>(null), [forecastError,setForecastError]=useState(''), [busy,setBusy]=useState(false);
  useEffect(()=>{
    const controller=new AbortController();
    setLoading(true);setError('');
    Promise.all([api.get<Metadata>(base+'/metadata',{signal:controller.signal}),api.get<Support>(base+'/support',{signal:controller.signal})])
      .then(([m,s])=>{if(!controller.signal.aborted){setMetadata(m.data);setSupport(s.data);}})
      .catch(e=>{if(!controller.signal.aborted){setMetadata(null);setSupport(null);setError(getErrorMessage(e));}})
      .finally(()=>{if(!controller.signal.aborted)setLoading(false);});
    return ()=>controller.abort();
  },[retry]);
  useEffect(()=>{
    const controller=new AbortController();
    setHistory(null);setHistoryError('');setHistoryLoading(Boolean(series));
    if(series)api.get<History>(base+'/history',{params:{series_id:series},signal:controller.signal})
      .then(r=>{if(!controller.signal.aborted)setHistory(r.data);})
      .catch(e=>{if(!controller.signal.aborted)setHistoryError(getErrorMessage(e));})
      .finally(()=>{if(!controller.signal.aborted)setHistoryLoading(false);});
    return ()=>controller.abort();
  },[series]);
  useEffect(()=>{
    const controller=new AbortController();
    if(request)api.post<Forecast>(base,request,{signal:controller.signal})
      .then(r=>{if(!controller.signal.aborted)setResult(r.data);})
      .catch(e=>{if(!controller.signal.aborted)setForecastError(getErrorMessage(e));})
      .finally(()=>{if(!controller.signal.aborted)setBusy(false);});
    return ()=>controller.abort();
  },[request]);
  function resetForecast(){setRequest(null);setResult(null);setForecastError('');setBusy(false);}
  const supported = Boolean(metadata?.forecast_status==='qualified_private_historical_snapshot' && support?.forecast_support[series]?.includes(horizon));
  function submit(e:FormEvent){e.preventDefault();if(!supported||busy)return;setResult(null);setForecastError('');setBusy(true);setRequest({series_id:series,horizon_days:horizon});}
  const commodities=[...new Set(support?.series.map(s=>s.commodity)??[])].sort();
  const markets=support?.series.filter(s=>s.commodity===commodity)??[];
  return <section className="page platform-page terrain-market-research">
    <header className="page-header"><div><p className="eyebrow">Historical market research</p><h1>Market price intelligence</h1><p className="page-subtitle">Explore observed weekly modal-price medians. Historical research is separate from <a href="/mandi">operational mandi prices</a>.</p></div></header>
    {loading?<Loading what="price research availability"/>:error?<ErrorNotice message={error} onRetry={()=>setRetry(n=>n+1)}/>:metadata&&support?<><div className="terrain-research-layout"><form className="panel stack-form terrain-market-picker" onSubmit={submit}><h2>Market series</h2>
       {!support.series.length&&<p>No approved historical research series are available.</p>}
       <label>Commodity<select value={commodity} disabled={!commodities.length} onChange={e=>{setCommodity(e.target.value);setSeries('');resetForecast();}}><option value="">Choose commodity</option>{commodities.map(c=><option key={c}>{c}</option>)}</select></label>
       <label>Market, variety and grade<select value={series} disabled={!commodity} onChange={e=>{setSeries(e.target.value);resetForecast();}}><option value="">Choose market series</option>{markets.map(s=><option key={s.series_id} value={s.series_id}>{s.state} / {s.district} / {s.market} — {s.variety}, {s.grade} (code {s.commodity_code})</option>)}</select></label>
       {metadata.forecast_status==='qualified_private_historical_snapshot' && <><label>Forecast horizon<select value={horizon} onChange={e=>{setHorizon(Number(e.target.value) as Horizon);resetForecast();}}><option value={7}>7 days</option><option value={14}>14 days</option><option value={28}>28 days</option></select></label>
       {series && !supported && <p className="meta-text" role="status">{`Supported horizons for this series: ${support.forecast_support[series]?.length ? support.forecast_support[series].map(days=>days+' days').join(', ') : 'none'}.`}</p>}
       <button type="submit" disabled={!supported||busy}>{busy?'Loading forecast…':'View historical forecast snapshot'}</button>
       {forecastError&&<ErrorNotice message={forecastError}/>}
       {result&&<section className="forecast-result" aria-label="Forecast result" aria-live="polite"><h3>{result.forecast_price.toFixed(2)} {result.unit}</h3><p>Origin {result.origin}; target week ending {result.target_week}; last observed week {result.last_observation_week}.</p><p>{result.candidate} · {result.model_version}</p><p>{result.limitations}</p><p>No calibrated prediction interval.</p></section>}</>}
    </form><section className="panel intelligence-result terrain-chart-workspace" aria-label="Historical observed prices"><h2>Historical observed prices</h2>{historyLoading?<Loading what="observed prices"/>:historyError?<ErrorNotice message={historyError}/>:history?<><p>Observed weekly medians; at least three reporting days per week. Cutoff {history.source_cutoff}.</p><ObservedPrices points={history.points} unit={history.unit}/></>:<p>Select a market series to see historical observations.</p>}</section></div><section className="panel terrain-research-disclosure" aria-label="Qualification status"><h2>{metadata.forecast_status==='unavailable'?'Forecast unavailable':'Qualified historical research snapshot'}</h2><p>{metadata.forecast_status==='unavailable'?'No qualified forecast values are available for publication. Historical observations are not forecasts.':'This snapshot was generated at a historical origin; it is not a forecast as of today.'}</p><p>Historical data cutoff: {metadata.history_cutoff??'Unavailable'}. Forecast input cutoff: {metadata.forecast_cutoff??'Unavailable'}.</p><details><summary>Data source and research limitations</summary><p>{metadata.provenance}</p><p>{metadata.limitations}</p></details></section></>:null}
  </section>;
}
