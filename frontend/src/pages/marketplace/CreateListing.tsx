import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { LocationFields } from '../../components/marketplace/LocationFields';
import { getErrorMessage } from '../../services/api';
import { cropService, resolveImageUrl } from '../../services/cropService';
import type { CropCategory, ListingStatus } from '../../types/marketplace';
import { validateListingDraft } from './listingValidation';

export default function CreateListing(): React.ReactElement {
  const navigate = useNavigate();
  const { id } = useParams();
  const [categories, setCategories] = useState<CropCategory[]>([]);
  const [categoryId, setCategoryId] = useState('');
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [pricePerUnit, setPricePerUnit] = useState('');
  const [quantity, setQuantity] = useState('');
  const [unit, setUnit] = useState('quintal');
  const [status, setStatus] = useState<ListingStatus>('draft');
  const [imageUrl, setImageUrl] = useState<string | null>(null);
  const [error, setError] = useState('');
  const [location, setLocation] = useState({ latitude: '', longitude: '' });
  const [locality, setLocality] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [loadAttempt, setLoadAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      setLoading(true);
      setError('');
      try {
        const [data, listing] = await Promise.all([
          cropService.getCategories(),
          id ? cropService.getListing(id) : Promise.resolve(null),
        ]);
        if (cancelled) return;
        setCategories(data);
        if (listing) {
          setCategoryId(listing.category_id);
          setTitle(listing.title);
          setDescription(listing.description ?? '');
          setPricePerUnit(listing.price_per_unit);
          setQuantity(listing.quantity);
          setUnit(listing.unit);
          setStatus(listing.status);
          setImageUrl(listing.image_url);
          setLocation({
            latitude: listing.public_latitude == null ? '' : String(listing.public_latitude),
            longitude: listing.public_longitude == null ? '' : String(listing.public_longitude),
          });
          setLocality(listing.public_locality ?? '');
        } else if (data[0]) {
          setCategoryId(data[0].id);
        }
      } catch (err) {
        if (!cancelled) setError(getErrorMessage(err));
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    void load();
    return () => { cancelled = true; };
  }, [id, loadAttempt]);

  const handleImageUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError('');
    try {
      const url = await cropService.uploadImage(file);
      setImageUrl(url);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setUploading(false);
    }
  };

  const saveListing = async () => {
    const validationError = validateListingDraft({
      categoryId,
      title,
      pricePerUnit,
      quantity,
    });
    if (validationError) {
      setError(validationError);
      return;
    }
    if ((location.latitude === '') !== (location.longitude === '')) {
      setError('Enter both latitude and longitude, or leave both empty.');
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const listingFields = {
        category_id: categoryId,
        title: title.trim(),
        description: description || undefined,
        price_per_unit: pricePerUnit,
        quantity,
        unit,
        image_url: imageUrl,
        public_latitude: location.latitude === '' ? null : Number(location.latitude),
        public_longitude: location.longitude === '' ? null : Number(location.longitude),
        public_locality: locality.trim() || null,
      };
      const listing = id
        ? await cropService.updateListing(id, listingFields)
        : await cropService.createListing({ ...listingFields, status });
      navigate(`/marketplace/${listing.id}`);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="page">
      <h1>{id ? 'Edit listing' : 'Create listing'}</h1>
      <p className="page-subtitle">Manage your produce details and availability.</p>
      {loading ? <div className="page-loading" role="status">Loading listing form…</div> : (
      <form className="profile-form" onSubmit={(event) => { event.preventDefault(); void saveListing(); }}>
        {error && <div className="form-error" role="alert">{error}{!categories.length && <button type="button" onClick={() => setLoadAttempt((attempt) => attempt + 1)}>Try loading again</button>}</div>}
        <label>
          Category
          <select value={categoryId} onChange={(e) => setCategoryId(e.target.value)} required>
            {categories.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Title
          <input type="text" minLength={3} maxLength={255} value={title} onChange={(e) => setTitle(e.target.value)} required />
        </label>
        <label>
          Description
          <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={4} />
        </label>
        <label>
          Price per unit (₹)
          <input
            type="number"
            min="0.01"
            step="0.01"
            value={pricePerUnit}
            onChange={(e) => setPricePerUnit(e.target.value)}
            required
          />
        </label>
        <label>
          Quantity
          <input
            type="number"
            min="0.01"
            step="0.01"
            value={quantity}
            onChange={(e) => setQuantity(e.target.value)}
            required
          />
        </label>
        <label>
          Unit
          <select value={unit} onChange={(e) => setUnit(e.target.value)}>
            <option value="quintal">Quintal</option>
            <option value="kg">Kg</option>
            <option value="ton">Ton</option>
          </select>
        </label>
        {id ? (
          <p className="meta-text">Current status: <strong>{status}</strong>. Change availability from My Listings.</p>
        ) : (
          <label>
            Status
            <select value={status} onChange={(e) => setStatus(e.target.value as ListingStatus)}>
              <option value="draft">Draft</option>
              <option value="active">Active</option>
            </select>
          </label>
        )}
        <label>
          Listing image
          <input type="file" accept="image/png,image/jpeg,image/webp" onChange={handleImageUpload} />
          {uploading && <span className="meta-text" role="status">Uploading image…</span>}
          {imageUrl && (
            <div className="uploaded-image-preview">
              <img src={resolveImageUrl(imageUrl) ?? undefined} alt="Current listing" />
              <button type="button" className="text-button" onClick={() => setImageUrl(null)}>Remove image</button>
            </div>
          )}
        </label>
        <fieldset className="location-consent">
          <legend>Public location (optional)</legend>
          <p className="meta-text">Buyers see the locality and an approximate point, rounded to about 1 km. Your field boundaries are never shared. Leave empty to publish no location.</p>
          <label>Village or locality<input value={locality} maxLength={255} onChange={(event) => setLocality(event.target.value)} /></label>
          <LocationFields value={location} onChange={setLocation} />
        </fieldset>
        <button type="submit" disabled={submitting || uploading || !categories.length}>
          {submitting ? 'Saving…' : id ? 'Save changes' : 'Save listing'}
        </button>
      </form>
      )}
    </div>
  );
}
