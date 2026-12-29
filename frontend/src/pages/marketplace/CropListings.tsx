import React, { useCallback, useEffect, useRef, useState } from 'react';
import ListingCard from '../../components/marketplace/ListingCard';
import { LocationFields } from '../../components/marketplace/LocationFields';
import { getErrorMessage } from '../../services/api';
import { cropService } from '../../services/cropService';
import type { CropCategory, CropListing, ListingSortField, SortOrder } from '../../types/marketplace';

export default function CropListings(): React.ReactElement {
  const [listings, setListings] = useState<CropListing[]>([]);
  const [categories, setCategories] = useState<CropCategory[]>([]);
  const categoriesRef = useRef<CropCategory[]>([]);
  const categoriesLoaded = useRef(false);
  const [search, setSearch] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [state, setState] = useState('');
  const [district, setDistrict] = useState('');
  const [unit, setUnit] = useState('');
  const [minPrice, setMinPrice] = useState('');
  const [maxPrice, setMaxPrice] = useState('');
  const [minQuantity, setMinQuantity] = useState('');
  const [maxQuantity, setMaxQuantity] = useState('');
  const [sortBy, setSortBy] = useState<ListingSortField>('created_at');
  const [sortOrder, setSortOrder] = useState<SortOrder>('desc');
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState('');
  const [origin, setOrigin] = useState({ latitude: '', longitude: '' });
  const [radius, setRadius] = useState('50');
  const hasOrigin = origin.latitude !== '' && origin.longitude !== '';
  const [loading, setLoading] = useState(true);

  const loadListings = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [categoryData, listingData] = await Promise.all([
        categoriesLoaded.current ? Promise.resolve(categoriesRef.current) : cropService.getCategories(),
        cropService.browseListings({
          page,
          page_size: 9,
          search: search || undefined,
          category_id: categoryId || undefined,
          state: state || undefined,
          district: district || undefined,
          unit: unit.trim() || undefined,
          min_price: unit.trim() ? minPrice || undefined : undefined,
          max_price: unit.trim() ? maxPrice || undefined : undefined,
          min_quantity: unit.trim() ? minQuantity || undefined : undefined,
          max_quantity: unit.trim() ? maxQuantity || undefined : undefined,
          sort_by: sortBy === 'distance' && !hasOrigin ? 'created_at' : sortBy,
          sort_order: sortBy === 'distance' ? 'asc' : sortOrder,
          ...(hasOrigin ? { ...origin, radius_km: radius || undefined } : {}),
        }),
      ]);
      if (!categoriesLoaded.current) {
        categoriesRef.current = categoryData;
        categoriesLoaded.current = true;
        setCategories(categoryData);
      }
      setListings(listingData.items);
      setPages(listingData.pages);
      setTotal(listingData.total);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [page, search, categoryId, state, district, unit, minPrice, maxPrice, minQuantity, maxQuantity, sortBy, sortOrder, origin, radius, hasOrigin]);

  useEffect(() => {
    void loadListings();
  }, [loadListings]);

  return (
    <div className="page marketplace-page terrain-marketplace">
      <div className="page-header">
        <div>
          <h1>Marketplace</h1>
          <p className="page-subtitle">Browse fresh crop listings from farmers across India</p>
        </div>
      </div>

      <section className="filters-panel aligned-filter-grid marketplace-search-filters" aria-label="Filter marketplace listings">
        <label className="marketplace-search-field">
          Search
          <input
          id="listing-search"
          type="search"
          placeholder="Crop or listing name"
          value={search}
          onChange={(e) => {
            setPage(1);
            setSearch(e.target.value);
          }}
          />
        </label>
        <div className="filter-field">
          <label htmlFor="listing-category">Crop category</label>
          <select
            id="listing-category"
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
        </div>
        <label>
          State
          <input
          id="listing-state"
          type="text"
          placeholder="e.g. Maharashtra"
          value={state}
          onChange={(e) => {
            setPage(1);
            setState(e.target.value);
          }}
          />
        </label>
        <label>
          District
          <input id="listing-district" type="text" value={district} onChange={(e) => { setPage(1); setDistrict(e.target.value); }} />
        </label>
        <label>
          Comparison unit (required for price and quantity filters)
          <input value={unit} maxLength={32} placeholder="e.g. kg, quintal" onChange={(e) => {
            setPage(1); setUnit(e.target.value);
            if (!e.target.value.trim()) { setMinPrice(''); setMaxPrice(''); setMinQuantity(''); setMaxQuantity(''); if (sortBy === 'price_per_unit') setSortBy('created_at'); }
          }} />
        </label>
        <label>
          Minimum price (₹ / unit)
          <input disabled={!unit.trim()} id="listing-min-price" type="number" min="0" step="0.01" value={minPrice} onChange={(e) => { setPage(1); setMinPrice(e.target.value); }} />
        </label>
        <label>
          Maximum price (₹ / unit)
          <input disabled={!unit.trim()} id="listing-max-price" type="number" min="0" step="0.01" value={maxPrice} onChange={(e) => { setPage(1); setMaxPrice(e.target.value); }} />
        </label>
        <label>
          Minimum available quantity
          <input disabled={!unit.trim()} id="listing-min-quantity" type="number" min="0" step="0.01" value={minQuantity} onChange={(e) => { setPage(1); setMinQuantity(e.target.value); }} />
        </label>
        <label>
          Maximum available quantity
          <input disabled={!unit.trim()} id="listing-max-quantity" type="number" min="0" step="0.01" value={maxQuantity} onChange={(e) => { setPage(1); setMaxQuantity(e.target.value); }} />
        </label>
        <div className="filter-field">
          <label htmlFor="listing-sort">Sort by</label>
          <select
            id="listing-sort"
            value={sortBy}
            onChange={(e) => { setPage(1); setSortBy(e.target.value as ListingSortField); }}
          >
            <option value="created_at">Newest</option>
            <option value="price_per_unit" disabled={!unit.trim()}>Price (same unit)</option>
            <option value="title">Title</option>
            {hasOrigin && <option value="distance">Nearest</option>}
          </select>
        </div>
        <div className="filter-field">
          <label htmlFor="listing-sort-order">Order</label>
          <select
            id="listing-sort-order"
            value={sortOrder}
            onChange={(e) => { setPage(1); setSortOrder(e.target.value as SortOrder); }}
          >
            <option value="desc">Descending</option>
            <option value="asc">Ascending</option>
          </select>
        </div>
      </section>

      <details className="panel nearby-filter">
        <summary>Search near a location</summary>
        <p className="meta-text">Distances are straight-line, to the approximate point a farmer chose to publish. Listings without a location are excluded while a radius is set.</p>
        <div className="grid-form">
          <LocationFields value={origin} onChange={(value) => { setPage(1); setOrigin(value); }} />
          <label>Radius (km)<input type="number" min="1" max="200" value={radius} onChange={(event) => { setPage(1); setRadius(event.target.value); }} /></label>
        </div>
      </details>

      {error ? <div className="form-error" role="alert">{error}<button type="button" onClick={() => void loadListings()}>Try again</button></div> : loading ? (
        <div className="page-loading" role="status" aria-live="polite">Loading listings...</div>
      ) : listings.length === 0 ? (
        <p className="empty-state" role="status">No active listings match these filters.</p>
      ) : (
        <>
          <p className="results-meta" aria-live="polite">{total} active {total === 1 ? 'listing' : 'listings'} found</p>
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
