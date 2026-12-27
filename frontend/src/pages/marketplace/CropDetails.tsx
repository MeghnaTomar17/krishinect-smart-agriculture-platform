import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { BuyerActions } from '../../components/marketplace/BuyerActions';
import { useAuth } from '../../context/AuthContext';
import { getErrorMessage } from '../../services/api';
import { cropService, resolveImageUrl } from '../../services/cropService';
import type { CropListing } from '../../types/marketplace';

export default function CropDetails(): React.ReactElement {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [listing, setListing] = useState<CropListing | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const loadListing = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setError('');
    try {
      const data = await cropService.getListing(id);
      setListing(data);
    } catch (err) {
      setError(getErrorMessage(err));
      setListing(null);
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => { void loadListing(); }, [loadListing]);

  if (loading) return <div className="page-loading" role="status">Loading listing…</div>;
  if (error || !listing) return <div className="form-error" role="alert">{error || 'Listing not found'} <button type="button" onClick={() => void loadListing()}>Try again</button></div>;

  const imageUrl = resolveImageUrl(listing.image_url);

  return (
    <div className="page listing-detail-page">
      <button type="button" className="text-button" onClick={() => navigate(-1)}>
        ← Back
      </button>
      <div className="listing-detail-grid">
        <div className="listing-detail-media">
          {imageUrl ? (
            <img src={imageUrl} alt={listing.title} />
          ) : (
            <div className="listing-card-placeholder large">{listing.category?.name ?? 'Crop'}</div>
          )}
        </div>
        <div>
          <h1>{listing.title}</h1>
          <p className="page-subtitle">
            {listing.category?.name} · {listing.farmer?.display_name}
            {listing.farmer?.district || listing.farmer?.state
              ? ` · ${[listing.farmer.district, listing.farmer.state].filter(Boolean).join(', ')}`
              : ''}
          </p>
          <p className={`status-badge status-${listing.status}`}>
            {listing.status === 'active' ? 'Available' : `Listing ${listing.status}`}
          </p>
          <div className="detail-price">
            ₹{listing.price_per_unit} <span>/ {listing.unit}</span>
          </div>
          <p>
            {listing.status === 'active' ? 'Available quantity' : 'Listed quantity'}: {listing.quantity} {listing.unit}
          </p>
          {listing.public_locality && <p>Area: {listing.public_locality}</p>}
          {listing.hidden_reason && <p className="notice">Hidden by an administrator: {listing.hidden_reason}</p>}
          {listing.description && <p>{listing.description}</p>}
          <div className="action-row">
            {!user && <Link className="button-link" to="/login">Sign in to contact a farmer</Link>}
            {user?.role === 'buyer' && listing.status === 'active' && listing.farmer?.user_id && (
              <Link
                className="button-link"
                to={`/messages?with=${listing.farmer.user_id}&listing=${listing.id}`}
              >
                Contact farmer
              </Link>
            )}
            {user?.role === 'farmer' && listing.farmer?.user_id === user.id && (
              <>
                <Link className="button-link" to={`/marketplace/${listing.id}/edit`}>Edit listing</Link>
                <Link className="button-link secondary" to="/marketplace/mine">Manage my listings</Link>
              </>
            )}
          </div>
          {user?.role === 'buyer' && listing.status === 'active' && <BuyerActions listing={listing} />}
        </div>
      </div>
    </div>
  );
}
