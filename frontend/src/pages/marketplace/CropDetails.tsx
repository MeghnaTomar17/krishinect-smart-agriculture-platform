import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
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

  useEffect(() => {
    const load = async () => {
      if (!id) return;
      try {
        const data = await cropService.getListing(id);
        setListing(data);
      } catch (err) {
        setError(getErrorMessage(err));
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, [id]);

  if (loading) return <div className="page-loading">Loading listing...</div>;
  if (error || !listing) return <div className="form-error">{error || 'Listing not found'}</div>;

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
            {listing.farmer?.state ? ` · ${listing.farmer.state}` : ''}
          </p>
          <div className="detail-price">
            ₹{listing.price_per_unit} <span>/ {listing.unit}</span>
          </div>
          <p>
            Available quantity: {listing.quantity} {listing.unit}
          </p>
          {listing.description && <p>{listing.description}</p>}
          <div className="action-row">
            {user?.role === 'buyer' && listing.farmer?.user_id && (
              <Link
                className="button-link"
                to={`/messages?with=${listing.farmer.user_id}&listing=${listing.id}`}
              >
                Contact farmer
              </Link>
            )}
            {user?.role === 'farmer' && (
              <Link className="button-link secondary" to="/marketplace/mine">
                Manage my listings
              </Link>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
