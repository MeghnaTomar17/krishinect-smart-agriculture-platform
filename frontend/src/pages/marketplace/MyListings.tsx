import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import ListingCard from '../../components/marketplace/ListingCard';
import { getErrorMessage } from '../../services/api';
import { cropService } from '../../services/cropService';
import type { CropListing, ListingStatus } from '../../types/marketplace';

export default function MyListings(): React.ReactElement {
  const [listings, setListings] = useState<CropListing[]>([]);
  const [statusFilter, setStatusFilter] = useState<ListingStatus | ''>('');
  const [search, setSearch] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const loadListings = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await cropService.getMyListings({
        search: search || undefined,
        status: statusFilter || undefined,
        page_size: 20,
      });
      setListings(data.items);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter]);

  useEffect(() => {
    void loadListings();
  }, [loadListings]);

  const handleStatusChange = async (id: string, status: ListingStatus) => {
    try {
      await cropService.updateListingStatus(id, status);
      await loadListings();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm('Delete this listing?')) return;
    try {
      await cropService.deleteListing(id);
      await loadListings();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div className="page marketplace-page">
      <div className="page-header">
        <div>
          <h1>My Listings</h1>
          <p className="page-subtitle">Manage your marketplace listings</p>
        </div>
        <Link className="button-link" to="/marketplace/create">
          New listing
        </Link>
      </div>

      <div className="filters-panel">
        <input
          type="search"
          placeholder="Search my listings..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as ListingStatus | '')}
        >
          <option value="">All statuses</option>
          <option value="draft">Draft</option>
          <option value="active">Active</option>
          <option value="sold">Sold</option>
          <option value="archived">Archived</option>
        </select>
      </div>

      {error && <div className="form-error">{error}</div>}
      {loading ? (
        <div className="page-loading">Loading your listings...</div>
      ) : listings.length === 0 ? (
        <p className="empty-state">You have no listings yet.</p>
      ) : (
        <div className="listing-grid">
          {listings.map((listing) => (
            <ListingCard
              key={listing.id}
              listing={listing}
              showStatus
              manageMode
              onStatusChange={handleStatusChange}
              onDelete={handleDelete}
            />
          ))}
        </div>
      )}
    </div>
  );
}
