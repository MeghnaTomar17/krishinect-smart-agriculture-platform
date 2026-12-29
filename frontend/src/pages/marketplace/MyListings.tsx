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
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const loadListings = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await cropService.getMyListings({
        search: search || undefined,
        status: statusFilter || undefined,
        page,
        page_size: 12,
      });
      setListings(data.items);
      setPages(data.pages);
      setTotal(data.total);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter, page]);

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

      <div className="filters-panel aligned-filter-grid my-listings-filters">
        <label>
          Search my listings
          <input type="search" value={search} onChange={(e) => { setPage(1); setSearch(e.target.value); }} />
        </label>
        <div className="filter-field">
          <label htmlFor="my-listings-status">Status</label>
          <select id="my-listings-status" value={statusFilter} onChange={(e) => { setPage(1); setStatusFilter(e.target.value as ListingStatus | ''); }}>
            <option value="">All statuses</option>
            <option value="draft">Draft</option>
            <option value="active">Active</option>
            <option value="sold">Sold</option>
            <option value="archived">Archived</option>
          </select>
        </div>
      </div>

      {error && <div className="form-error" role="alert">{error}<button type="button" onClick={() => void loadListings()}>Try again</button></div>}
      {loading ? (
        <div className="page-loading" role="status">Loading your listings…</div>
      ) : listings.length === 0 ? (
        <p className="empty-state" role="status">No listings match these filters.</p>
      ) : (
        <>
        <p className="results-meta" aria-live="polite">{total} {total === 1 ? 'listing' : 'listings'}</p>
        <div className="listing-grid">
          {listings.map((listing) => (
            <ListingCard
              key={listing.id}
              listing={listing}
              showStatus
              manageMode
              onStatusChange={handleStatusChange}
            />
          ))}
        </div>
        {pages > 1 && <div className="pagination" aria-label="My listings pages">
          <button type="button" disabled={page <= 1} onClick={() => setPage((current) => current - 1)}>Previous</button>
          <span aria-live="polite">Page {page} of {pages}</span>
          <button type="button" disabled={page >= pages} onClick={() => setPage((current) => current + 1)}>Next</button>
        </div>}
        </>
      )}
    </div>
  );
}
