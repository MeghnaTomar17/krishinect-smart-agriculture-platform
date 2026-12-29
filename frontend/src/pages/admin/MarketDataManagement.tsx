import React, { useEffect, useRef, useState } from 'react';
import { ErrorNotice } from '../../components/common/States';
import { SourceStatus } from '../../components/mandi/NearbyMarkets';
import { MandiSyncDetails } from '../../components/mandi/MandiPresentation';
import { adminService } from '../../services/adminService';
import { getErrorMessage } from '../../services/api';
import type { MandiSyncStatus } from '../../types/mandi';

function DailySyncPanel({onComplete}: {onComplete: () => void}): React.ReactElement {
  const [status, setStatus] = useState<MandiSyncStatus | null>(null);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [reload, setReload] = useState(0);
  const inFlight = useRef(false);
  useEffect(() => {
    let active = true;
    adminService.marketSyncStatus().then(value => {if (active) setStatus(value);}).catch(() => {if (active) {setStatus(null); setError('Synchronization status unavailable.');}});
    return () => {active = false;};
  }, [reload]);
  async function synchronize() {
    if (inFlight.current || busy || !status?.can_attempt || reason.trim().length < 3) return;
    inFlight.current = true; setBusy(true); setError('');
    try { setStatus(await adminService.synchronizeMarkets(reason.trim())); }
    catch (err) { setError(getErrorMessage(err)); }
    finally { inFlight.current = false; setBusy(false); setReload(n => n + 1); onComplete(); }
  }
  return <section className="panel stack-form" aria-label="Daily market synchronization">
    <h2>Daily market synchronization</h2>
    <p>Scheduled for 8 PM IST when activated. A complete official snapshot is required; CSV import remains available.</p>
    {status ? <MandiSyncDetails status={status}/> : !error && <p role="status">Loading synchronization status.</p>}
    <p className="meta-text">Recent synchronization attempts are recorded in the administrator Audit tab. Only backend-permitted attempts can be started.</p>
    <label>Synchronization reason<input value={reason} maxLength={500} onChange={e => setReason(e.target.value)} disabled={busy}/></label>
    <button type="button" disabled={busy || !status?.can_attempt || reason.trim().length < 3} onClick={() => void synchronize()}>{busy ? 'Synchronizing…' : 'Synchronize official prices'}</button>
    <button type="button" className="text-button" disabled={busy} onClick={() => {setError(''); setReload(n => n + 1);}}>Refresh synchronization status</button>
    {error && <ErrorNotice message={error}/>}
  </section>;
}

export default function MarketDataManagement(): React.ReactElement {
  const [file, setFile] = useState<File | null>(null);
  const [unit, setUnit] = useState('');
  const [reason, setReason] = useState('');
  const [approved, setApproved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<Awaited<ReturnType<typeof adminService.importMarketExport>> | null>(null);
  const [revision, setRevision] = useState(0);
  const [category, setCategory] = useState({name:'',slug:'',reason:''});
  const [categoryBusy, setCategoryBusy] = useState(false);
  const [categoryFeedback, setCategoryFeedback] = useState<{message:string; error:boolean} | null>(null);
  async function addCategory(event: React.FormEvent) {
    event.preventDefault(); setCategoryBusy(true); setCategoryFeedback(null);
    try { await adminService.addCategory(category.name.trim(),category.slug.trim(),category.reason.trim()); setCategory({name:'',slug:'',reason:''}); setCategoryFeedback({message:'Category added. Its exact name can now be matched by the next import.',error:false}); }
    catch (err) { setCategoryFeedback({message:getErrorMessage(err),error:true}); }
    finally { setCategoryBusy(false); }
  }
  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!file || !unit || !approved || busy) return;
    setError(''); setResult(null); setBusy(true);
    try {
      if (file.size > 500000) throw new Error('Use a CSV no larger than 500 KB; larger exports require the operator CLI.');
      const value = await adminService.importMarketExport({csv_text: await file.text(), unit, reason:reason.trim(), permissions_confirmed:true});
      setResult(value); setRevision(value => value + 1);
    } catch (err) { setError(getErrorMessage(err)); }
    finally { setBusy(false); }
  }
  return <div className="two-column"><form className="panel stack-form" onSubmit={submit}>
    <h2>Import official market observations</h2>
    <p>Export dated records from <a href="https://data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi" target="_blank" rel="noreferrer noopener">data.gov.in (AGMARKNET)</a>. Imports do not create forecasts or infer market coordinates.</p>
    <label>Official CSV export (up to 500 KB)<input type="file" accept=".csv,text/csv" required disabled={busy} onChange={event => setFile(event.target.files?.[0] ?? null)}/></label>
    <label>Confirmed source price unit<select required value={unit} disabled={busy} onChange={event=>setUnit(event.target.value)}><option value="">Select verified unit</option><option value="quintal">INR / quintal</option><option value="kg">INR / kg</option><option value="tonne">INR / tonne</option></select></label>
    <label>Import reason<input required minLength={3} maxLength={500} value={reason} disabled={busy} onChange={event => setReason(event.target.value)}/></label>
    <label><input type="checkbox" checked={approved} disabled={busy} onChange={event => setApproved(event.target.checked)}/> I verified the official export, unit and permission to import.</label>
    <button type="submit" disabled={!file || !approved || !unit || busy}>{busy ? 'Importing…' : 'Import observations'}</button>
    {error && <ErrorNotice message={error}/>}
    {result && <section aria-live="polite"><h3>Import result</h3><p>{result.inserted_count} inserted · {result.updated_count} corrected · {result.unchanged_count} unchanged · {result.rejected_count} rejected</p><p>Latest observation: {result.latest_observation ?? 'None accepted'}</p>{result.rejections.length > 0 && <ul>{result.rejections.map(item => <li key={item.line}>Row {item.line}: {item.reason}</li>)}</ul>}</section>}
  </form><div><section className="panel"><h2>Market source status</h2><SourceStatus key={revision} showDiagnostics/><DailySyncPanel onComplete={()=>setRevision(value=>value+1)}/><p className="meta-text">Unknown coordinates remain unavailable. Only independently verified locations can be used for distance discovery.</p></section><form className="panel stack-form" onSubmit={addCategory}><h2>Add supported commodity</h2><p className="meta-text">Unrecognized commodities are rejected. Add only a reviewed, distinct commodity; existing categories are preserved.</p><label>Official commodity name<input required maxLength={128} value={category.name} disabled={categoryBusy} onChange={event=>setCategory(value=>({...value,name:event.target.value}))}/></label><label>Category slug<input required maxLength={128} pattern="[a-z0-9]+(?:-[a-z0-9]+)*" value={category.slug} disabled={categoryBusy} onChange={event=>setCategory(value=>({...value,slug:event.target.value}))}/></label><label>Category change reason<input required minLength={3} maxLength={500} value={category.reason} disabled={categoryBusy} onChange={event=>setCategory(value=>({...value,reason:event.target.value}))}/></label><button type="submit" disabled={categoryBusy}>Add commodity</button>{categoryFeedback && <p role={categoryFeedback.error?'alert':'status'}>{categoryFeedback.message}</p>}</form></div></div>;
}
