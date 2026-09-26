import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getErrorMessage } from '../../services/api';
import { cropService } from '../../services/cropService';
import type { CropCategory, ListingStatus } from '../../types/marketplace';

export default function CreateListing(): React.ReactElement {
  const navigate = useNavigate();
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
  const [submitting, setSubmitting] = useState(false);
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    const load = async () => {
      const data = await cropService.getCategories();
      setCategories(data);
      if (data[0]) setCategoryId(data[0].id);
    };
    void load();
  }, []);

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

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      const listing = await cropService.createListing({
        category_id: categoryId,
        title,
        description: description || undefined,
        price_per_unit: pricePerUnit,
        quantity,
        unit,
        status,
        image_url: imageUrl,
      });
      navigate(`/marketplace/${listing.id}`);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="page">
      <h1>Create Listing</h1>
      <p className="page-subtitle">List your produce on the KrishiNect marketplace</p>
      <form className="profile-form" onSubmit={handleSubmit}>
        {error && <div className="form-error">{error}</div>}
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
          <input type="text" value={title} onChange={(e) => setTitle(e.target.value)} required />
        </label>
        <label>
          Description
          <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={4} />
        </label>
        <label>
          Price per unit (₹)
          <input
            type="number"
            min="0"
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
            min="0"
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
        <label>
          Status
          <select value={status} onChange={(e) => setStatus(e.target.value as ListingStatus)}>
            <option value="draft">Draft</option>
            <option value="active">Active</option>
          </select>
        </label>
        <label>
          Listing image
          <input type="file" accept="image/png,image/jpeg,image/webp" onChange={handleImageUpload} />
          {uploading && <span className="meta-text">Uploading...</span>}
          {imageUrl && <span className="meta-text">Image uploaded</span>}
        </label>
        <button type="submit" disabled={submitting || uploading}>
          {submitting ? 'Creating...' : 'Create listing'}
        </button>
      </form>
    </div>
  );
}
