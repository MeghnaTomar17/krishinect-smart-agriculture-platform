import React, { FormEvent, useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { EmptyState, ErrorNotice, Loading, Pager } from '../../components/common/States';
import { useAuth } from '../../context/AuthContext';
import { getErrorMessage } from '../../services/api';
import { inquiryService } from '../../services/inquiryService';
import type { CropListing, PaginatedResponse } from '../../types/marketplace';
import type { Inquiry, InquiryStatus } from '../../types/platform';
import { formatDateTime, label } from '../../utils/format';

const STATUSES: InquiryStatus[] = ['pending', 'responded', 'declined', 'withdrawn', 'closed'];

function Response({ onSend, busy }: { onSend: (message: string, decline: boolean) => void; busy: boolean }): React.ReactElement {
  const [message, setMessage] = useState('');
  const send = (decline: boolean) => (event: FormEvent) => {
    event.preventDefault();
    if (message.trim()) onSend(message.trim(), decline);
  };
  return (
    <form className="stack-form" onSubmit={send(false)}>
      <label>Your reply<textarea value={message} maxLength={2000} rows={2} required onChange={(event) => setMessage(event.target.value)} /></label>
      <div className="row-actions">
        <button type="submit" disabled={busy || !message.trim()}>Send reply</button>
        <button type="button" className="secondary-button" disabled={busy || !message.trim()} onClick={send(true)}>Decline</button>
      </div>
    </form>
  );
}

export default function Inquiries(): React.ReactElement {
  const { user } = useAuth();
  const farmer = user?.role === 'farmer';
  const [data, setData] = useState<PaginatedResponse<Inquiry> | null>(null);
  const [favorites, setFavorites] = useState<PaginatedResponse<CropListing> | null>(null);
  const [favoritePage, setFavoritePage] = useState(1);
  const [favoriteError, setFavoriteError] = useState('');
  const [favoriteLoading, setFavoriteLoading] = useState(false);
  const [favoriteRevision, setFavoriteRevision] = useState(0);
  const [status, setStatus] = useState<InquiryStatus | ''>('');
  const [page, setPage] = useState(1);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const inquiries = await inquiryService.list({ page, status: status || undefined });
      setData(inquiries);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [page, status]);

  useEffect(() => { void load(); }, [load]);
  useEffect(() => {
    if (farmer) return;
    let active = true;
    setFavoriteLoading(true); setFavoriteError('');
    inquiryService.listFavorites(favoritePage).then(saved => {
      if (!active) return;
      if (favoritePage > 1 && favoritePage > saved.pages) { setFavoritePage(Math.max(1, saved.pages)); return; }
      setFavorites(saved);
    }).catch(err => { if (active) setFavoriteError(getErrorMessage(err)); })
      .finally(() => { if (active) setFavoriteLoading(false); });
    return () => { active = false; };
  }, [farmer, favoritePage, favoriteRevision]);

  async function removeFavorite(id: string) {
    setBusy(true); setFavoriteError('');
    try { await inquiryService.setFavorite(id, false); setFavoriteRevision(value => value + 1); }
    catch (err) { setFavoriteError(getErrorMessage(err)); }
    finally { setBusy(false); }
  }

  const act = async (action: () => Promise<void>) => {
    setBusy(true);
    setError('');
    try {
      await action();
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="page platform-page">
      <header className="page-header">
        <div>
          <p className="eyebrow">Marketplace</p>
          <h1>Inquiries</h1>
          <p className="page-subtitle">
            {farmer ? 'Buyers interested in your listings.' : 'Your interest in listed produce.'} An inquiry is not a sale: nothing is reserved or paid.
          </p>
        </div>
        <div className="toolbar aligned-filter-toolbar">
          <div className="filter-field">
            <label htmlFor="inquiry-status">Status</label>
            <select id="inquiry-status" value={status} onChange={(event) => { setPage(1); setStatus(event.target.value as InquiryStatus | ''); }}>
              <option value="">All</option>
              {STATUSES.map((item) => <option key={item} value={item}>{label(item)}</option>)}
            </select>
          </div>
        </div>
      </header>

      {error && <ErrorNotice message={error} onRetry={() => void load()} />}

      <section className="panel" aria-label="Inquiry list">
        {loading ? <Loading what="inquiries" /> : !data ? null : data.items.length === 0 ? (
          <EmptyState title="No inquiries here">
            {farmer ? <p>Inquiries appear when a buyer asks about one of your active listings.</p> : <Link to="/marketplace">Find produce in the marketplace</Link>}
          </EmptyState>
        ) : (
          <ul className="record-list">
            {data.items.map((item) => (
              <li key={item.id}>
                <div>
                  <strong><Link to={`/marketplace/${item.listing_id}`}>{item.listing_title}</Link></strong>
                  <span>
                    {item.quantity} {item.unit}
                    {item.proposed_price ? ` · offered ₹${item.proposed_price}/${item.unit}` : ''} · asking ₹{item.asking_price}/{item.unit}
                  </span>
                  <span className="meta-text">{farmer ? 'From' : 'To'} {item.counterpart_name} · {formatDateTime(item.created_at)}</span>
                  {item.pickup_timeframe && <span className="meta-text">Pickup: {item.pickup_timeframe}</span>}
                  {item.note && <span>{item.note}</span>}
                  {item.farmer_response && <span className="meta-text">Farmer replied: {item.farmer_response}</span>}
                  {farmer && item.status === 'pending' && (
                    <Response busy={busy} onSend={(message, decline) => void act(() => inquiryService.respond(item.id, message, decline))} />
                  )}
                </div>
                <div className="row-actions">
                  <span className="chip">{label(item.status)}</span>
                  <Link to={`/messages?with=${item.counterpart_user_id}&listing=${item.listing_id}`}>Message</Link>
                  {!farmer && (item.status === 'pending' || item.status === 'responded') && (
                    <button type="button" className="secondary-button" disabled={busy} onClick={() => void act(() => inquiryService.withdraw(item.id))}>Withdraw</button>
                  )}
                  {item.status === 'responded' && (
                    <button type="button" className="secondary-button" disabled={busy} onClick={() => void act(() => inquiryService.close(item.id))}>Close</button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
        {data && <Pager page={data.page} pages={data.pages} onPage={setPage} label="Inquiry pages" />}
      </section>

      {!farmer && (
        <section className="panel" aria-labelledby="saved-heading">
          <h2 id="saved-heading">Saved listings</h2>
          {favoriteError ? <ErrorNotice message={favoriteError} onRetry={() => setFavoriteRevision(value => value + 1)}/> : favoriteLoading || !favorites ? <Loading what="saved listings"/> : favorites.items.length === 0 ? <p className="meta-text">Save a listing to find it again here.</p> : (
            <ul className="record-list">
              {favorites.items.map((listing) => (
                <li key={listing.id}>
                  <div>
                    <Link to={`/marketplace/${listing.id}`}><strong>{listing.title}</strong></Link>
                    <span className="meta-text">₹{listing.price_per_unit}/{listing.unit} · {listing.quantity} {listing.unit}</span>
                  </div>
                  <button type="button" className="secondary-button" disabled={busy} aria-label={`Remove ${listing.title}`} onClick={() => void removeFavorite(listing.id)}>Remove</button>
                </li>
              ))}
            </ul>
          )}
          {favorites && !favoriteLoading && !favoriteError && <Pager page={favorites.page} pages={favorites.pages} onPage={setFavoritePage} label="Saved listing pages"/>}
        </section>
      )}
    </section>
  );
}
