import React from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { resolveImageUrl } from '../../services/cropService';
import type { CropListing } from '../../types/marketplace';

interface ListingCardProps {
  listing: CropListing;
  showStatus?: boolean;
  manageMode?: boolean;
  onStatusChange?: (id: string, status: CropListing['status']) => void;
}

export default function ListingCard({
  listing,
  showStatus = false,
  manageMode = false,
  onStatusChange,
}: ListingCardProps): React.ReactElement {
  const { user } = useAuth();
  const imageUrl = resolveImageUrl(listing.image_url);

  return (
    <article className="listing-card">
      <div className="listing-card-media">
        {imageUrl ? (
          <img src={imageUrl} alt={listing.title} />
        ) : (
          <div className="listing-card-placeholder">{listing.category?.name ?? 'Crop'}</div>
        )}
      </div>
      <div className="listing-card-body">
        <div className="listing-card-header">
          <h3>{listing.title}</h3>
          {showStatus && <span className={`status-badge status-${listing.status}`}>{listing.status}</span>}
        </div>
        <p className="listing-card-meta">
          {listing.category?.name ?? 'Uncategorized'} · ₹{listing.price_per_unit}/{listing.unit}
        </p>
        <p className="listing-card-meta">
          Qty: {listing.quantity} {listing.unit}
          {listing.farmer?.district || listing.farmer?.state
            ? ` · ${[listing.farmer.district, listing.farmer.state].filter(Boolean).join(', ')}`
            : ''}
        </p>
        {(listing.public_locality || listing.distance_km != null) && (
          <p className="listing-card-meta">
            {[listing.public_locality, listing.distance_km != null ? `about ${listing.distance_km} km away` : null].filter(Boolean).join(' · ')}
          </p>
        )}
        {listing.description && <p className="listing-card-description">{listing.description}</p>}
        <div className="listing-card-actions">
          <Link to={`/marketplace/${listing.id}`} className="button-link secondary">
            View details
          </Link>
          {!manageMode && user?.role === 'buyer' && listing.farmer?.user_id && (
            <Link
              to={`/messages?with=${listing.farmer.user_id}&listing=${listing.id}`}
              className="button-link"
            >
              Contact farmer
            </Link>
          )}
          {manageMode && onStatusChange && listing.status !== 'active' && (
            listing.status === 'draft' || listing.status === 'archived' ? (
              <button type="button" onClick={() => onStatusChange(listing.id, 'active')}>
                {listing.status === 'draft' ? 'Publish' : 'Reactivate'}
              </button>
            ) : null
          )}
          {manageMode && onStatusChange && listing.status === 'draft' && <button type="button" onClick={() => onStatusChange(listing.id, 'archived')}>Archive draft</button>}
          {manageMode && onStatusChange && listing.status === 'active' && (
            <>
              <button type="button" onClick={() => onStatusChange(listing.id, 'sold')}>
                Mark sold
              </button>
              <button type="button" onClick={() => onStatusChange(listing.id, 'archived')}>
                Archive
              </button>
            </>
          )}
          {manageMode && listing.status !== 'sold' && (
            <Link to={`/marketplace/${listing.id}/edit`} className="button-link secondary">Edit</Link>
          )}
          {manageMode && <span className="listing-retention-note">Listings are archived instead of deleted so their history is preserved.</span>}
        </div>
      </div>
    </article>
  );
}
