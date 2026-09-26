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
  onDelete?: (id: string) => void;
}

export default function ListingCard({
  listing,
  showStatus = false,
  manageMode = false,
  onStatusChange,
  onDelete,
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
          {listing.farmer?.state ? ` · ${listing.farmer.state}` : ''}
        </p>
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
            <button type="button" onClick={() => onStatusChange(listing.id, 'active')}>
              Publish
            </button>
          )}
          {manageMode && onStatusChange && listing.status === 'active' && (
            <button type="button" onClick={() => onStatusChange(listing.id, 'sold')}>
              Mark sold
            </button>
          )}
          {manageMode && onDelete && (
            <button type="button" className="danger-button" onClick={() => onDelete(listing.id)}>
              Delete
            </button>
          )}
        </div>
      </div>
    </article>
  );
}
