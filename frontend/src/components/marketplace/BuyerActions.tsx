import React, { FormEvent, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { getErrorMessage } from '../../services/api';
import { inquiryService } from '../../services/inquiryService';
import type { CropListing } from '../../types/marketplace';

/** Inquiry, save and report controls for a buyer viewing an active listing. */
export function BuyerActions({ listing }: { listing: CropListing }): React.ReactElement {
  const [quantity, setQuantity] = useState('');
  const [price, setPrice] = useState('');
  const [pickup, setPickup] = useState('');
  const [note, setNote] = useState('');
  const [sent, setSent] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  // One key per distinct request, so retrying after a timeout cannot create a duplicate.
  const attempt = useRef({ body: '', key: '' });

  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await action();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const payload = {
      listing_id: listing.id,
      quantity,
      proposed_price: price || undefined,
      pickup_timeframe: pickup.trim() || undefined,
      note: note.trim() || undefined,
    };
    const body = JSON.stringify(payload);
    if (attempt.current.body !== body) attempt.current = { body, key: crypto.randomUUID() };
    void run(async () => {
      await inquiryService.create(payload, attempt.current.key);
      setSent(true);
    });
  };

  const report = () => {
    const reason = window.prompt('What is wrong with this listing?');
    if (reason && reason.trim().length >= 3) {
      void run(async () => {
        await inquiryService.reportListing(listing.id, reason.trim());
        setNotice('Thank you. An administrator will review this listing.');
      });
    }
  };

  return (
    <section className="panel" aria-labelledby="inquiry-heading">
      <h2 id="inquiry-heading">Ask about this produce</h2>
      {error && <div className="form-error" role="alert">{error}</div>}
      {notice && <p className="form-success" role="status">{notice}</p>}
      {sent ? (
        <p className="form-success" role="status">Inquiry sent. <Link to="/inquiries">Track it in Inquiries</Link>.</p>
      ) : (
        <form className="stack-form" onSubmit={submit}>
          <label>Quantity needed ({listing.unit})
            <input type="number" min="0.01" step="0.01" max={listing.quantity} value={quantity} required onChange={(event) => setQuantity(event.target.value)} />
          </label>
          <label>Your price per {listing.unit} (optional)
            <input type="number" min="0.01" step="0.01" value={price} onChange={(event) => setPrice(event.target.value)} />
          </label>
          <label>Pickup timeframe (optional)<input value={pickup} maxLength={128} onChange={(event) => setPickup(event.target.value)} /></label>
          <label>Note (optional)<textarea value={note} maxLength={2000} rows={2} onChange={(event) => setNote(event.target.value)} /></label>
          <button type="submit" disabled={busy || !quantity}>Send inquiry</button>
        </form>
      )}
      <div className="row-actions">
        <button type="button" className="secondary-button" disabled={busy} onClick={() => void run(async () => { await inquiryService.setFavorite(listing.id, true); setNotice('Saved to your listings.'); })}>Save listing</button>
        <button type="button" className="text-button" disabled={busy} onClick={report}>Report listing</button>
      </div>
    </section>
  );
}
