import React, { useCallback, useEffect, useState } from 'react';
import { EmptyState, ErrorNotice, Loading, Pager } from '../../components/common/States';
import { adminService } from '../../services/adminService';
import { getErrorMessage } from '../../services/api';
import type { KnowledgeDocument } from '../../types/platform';
import type { PaginatedResponse } from '../../types/marketplace';

const initial = { source_key: '', title: '', publisher: '', licence: '', url: '', region: '', crop: '', category: 'general', published_on: '', verified_on: '', text: '', reason: '' };
const fields = [
  ['source_key', 'Stable source key', 128], ['title', 'Source title', 255], ['publisher', 'Publisher', 255],
  ['licence', 'Licence or permission', 255], ['url', 'HTTPS source URL', 512], ['region', 'Region', 128], ['crop', 'Crop', 128],
  ['category', 'Category key', 64],
] as const;

export default function KnowledgeManagement(): React.ReactElement {
  const [form, setForm] = useState(initial);
  const [approved, setApproved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [data, setData] = useState<PaginatedResponse<KnowledgeDocument> | null>(null);
  const [page, setPage] = useState(1);
  const load = useCallback(async () => {
    try { setData(await adminService.documents(page)); }
    catch (err) { setError(getErrorMessage(err)); }
  }, [page]);
  useEffect(() => { void load(); }, [load]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (busy || !approved) return;
    setBusy(true); setError(''); setNotice('');
    try {
      const { chunks } = await adminService.importKnowledge({ ...form, url: form.url || null, region: form.region || null,
        crop: form.crop || null, published_on: form.published_on || null, verified_on: form.verified_on || null, permissions_confirmed: true });
      setNotice(`Source indexed: ${chunks} passages.`); setForm(initial); setApproved(false); await load();
    } catch (err) { setError(getErrorMessage(err)); }
    finally { setBusy(false); }
  }

  async function remove(item: KnowledgeDocument) {
    const reason = window.prompt(`Reason to remove ${item.title} from the searchable corpus (audited)` )?.trim();
    if (!reason || reason.length < 3 || busy) return;
    setBusy(true); setError(''); setNotice('');
    try { await adminService.removeKnowledge(item.id, reason); setNotice('Source removed from search.'); await load(); }
    catch (err) { setError(getErrorMessage(err)); }
    finally { setBusy(false); }
  }

  return <div className="two-column">
    <form className="panel stack-form" onSubmit={submit}>
      <h2>Index approved material</h2>
      <p className="meta-text">Use text you are permitted to publish. An existing stable source key replaces that source; the action is audited.</p>
      {fields.map(([key, title, maxLength], index) => <label key={key}>{title}<input value={form[key]} maxLength={maxLength} required={index < 4} disabled={busy} type={key === 'url' ? 'url' : 'text'} pattern={key === 'source_key' ? '[a-zA-Z0-9_.-]+' : undefined} onChange={event => setForm(previous => ({ ...previous, [key]: event.target.value }))} /></label>)}
      <label>Publication date<input type="date" value={form.published_on} disabled={busy} onChange={event => setForm(previous => ({ ...previous, published_on: event.target.value }))}/></label>
      <label>Source verified on<input type="date" required value={form.verified_on} disabled={busy} onChange={event => setForm(previous => ({ ...previous, verified_on: event.target.value }))}/></label>
      <label>Approved source text (Markdown or plain text)<textarea rows={8} required maxLength={100000} disabled={busy} value={form.text} onChange={event => setForm(previous => ({ ...previous, text: event.target.value }))}/></label>
      <label>Reason for import or correction<input value={form.reason} required minLength={3} maxLength={500} disabled={busy} onChange={event => setForm(previous => ({ ...previous, reason: event.target.value }))}/></label>
      <label><input type="checkbox" checked={approved} disabled={busy} onChange={event => setApproved(event.target.checked)}/> I have confirmed permission and source accuracy.</label>
      <button type="submit" disabled={busy || !approved}>{busy ? 'Working…' : 'Index source'}</button>
      {error && <ErrorNotice message={error} onRetry={() => void load()}/>}{notice && <p role="status">{notice}</p>}
    </form>
    <section className="panel"><h2>Indexed sources</h2>
      {!data ? (error ? null : <Loading what="sources"/>) : data.items.length === 0 ? <EmptyState title="No indexed sources"/> : <ul className="record-list">{data.items.map(item => <li key={item.id}><div><strong>{item.title}</strong><span>{item.publisher} · {item.licence}</span><span className="meta-text">{item.category} · {item.verified_on ? `Verified ${item.verified_on}` : 'Verification date missing'} · {item.source_key}</span></div><button type="button" className="secondary-button" disabled={busy} onClick={() => { setForm({ ...initial, source_key: item.source_key, title: item.title, publisher: item.publisher, licence: item.licence, url: item.url ?? '', region: item.region ?? '', crop: item.crop ?? '', category: item.category, published_on: item.published_on ?? '', verified_on: item.verified_on ?? '' }); setApproved(false); }}>Prepare update</button><button type="button" className="danger-button" disabled={busy} onClick={() => void remove(item)}>Remove</button></li>)}</ul>}
      {data && <Pager page={page} pages={data.pages} onPage={setPage} label="Knowledge source pages"/>}
    </section>
  </div>;
}
