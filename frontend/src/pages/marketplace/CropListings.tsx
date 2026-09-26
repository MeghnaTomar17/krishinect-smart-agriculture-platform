import React, { useCallback, useEffect, useState } from 'react';
import ListingCard from '../../components/marketplace/ListingCard';
import { getErrorMessage } from '../../services/api';
import { cropService } from '../../services/cropService';
import type { CropCategory, CropListing, ListingSortField, SortOrder } from '../../types/marketplace';

export default function CropListings(): React.ReactElement {
  const [listings, setListings] = useState<CropListing[]>([]);
  const [categories, setCategories] = useState<CropCategory[]>([]);
  const [search, setSearch] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [state, setState] = useState('');
  const [sortBy, setSortBy] = useState<ListingSortField>('created_at');
  const [sortOrder, setSortOrder] = useState<SortOrder>('desc');
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const loadListings = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [categoryData, listingData] = await Promise.all([
        categories.length ? Promise.resolve(categories) : cropService.getCategories(),
        cropService.browseListings({
          page,
          page_size: 9,
          search: search || undefined,
          category_id: categoryId || undefined,
          state: state || undefined,
          sort_by: sortBy,
          sort_order: sortOrder,
          status: 'active',
        }),
      ]);
      if (!categories.length) setCategories(categoryData);
      setListings(listingData.items);
      setPages(listingData.pages);
      setTotal(listingData.total);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [categories, page, search, categoryId, state, sortBy, sortOrder]);

  useEffect(() => {
    void loadListings();
  }, [loadListings]);

  return (
    <div className="page marketplace-page">
      <div className="page-header">
        <div>
          <h1>Marketplace</h1>
          <p className="page-subtitle">Browse fresh crop listings from farmers across India</p>
        </div>
      </div>

      <div className="filters-panel">
        <input
          type="search"
          placeholder="Search listings..."
          value={search}
          onChange={(e) => {
            setPage(1);
            setSearch(e.target.value);
          }}
        />
        <select
          value={categoryId}
          onChange={(e) => {
            setPage(1);
            setCategoryId(e.target.value);
          }}
        >
          <option value="">All categories</option>
          {categories.map((category) => (
            <option key={category.id} value={category.id}>
              {category.name}
            </option>
          ))}
        </select>
        <input
          type="text"
          placeholder="Filter by state"
          value={state}
          onChange={(e) => {
            setPage(1);
            setState(e.target.value);
          }}
        />
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value as ListingSortField)}
        >
          <option value="created_at">Newest</option>
          <option value="price_per_unit">Price</option>
          <option value="title">Title</option>
        </select>
        <select
          value={sortOrder}
          onChange={(e) => setSortOrder(e.target.value as SortOrder)}
        >
          <option value="desc">Descending</option>
          <option value="asc">Ascending</option>
        </select>
      </div>

      {error && <div className="form-error">{error}</div>}
      {loading ? (
        <div className="page-loading">Loading listings...</div>
      ) : listings.length === 0 ? (
        <p className="empty-state">No active listings found.</p>
      ) : (
        <>
          <p className="results-meta">{total} listings found</p>
          <div className="listing-grid">
            {listings.map((listing) => (
              <ListingCard key={listing.id} listing={listing} />
            ))}
          </div>
        </>
      )}

      {pages > 1 && (
        <div className="pagination">
          <button type="button" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
            Previous
          </button>
          <span>
            Page {page} of {pages}
          </span>
          <button type="button" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>
            Next
          </button>
        </div>
      )}
    </div>
  );
}
