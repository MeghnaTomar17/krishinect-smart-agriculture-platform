export interface ListingDraftFields {
  categoryId: string;
  title: string;
  pricePerUnit: string;
  quantity: string;
}

export function validateListingDraft(fields: ListingDraftFields): string | null {
  if (!fields.categoryId) return 'Choose a crop category.';
  if (fields.title.trim().length < 3) return 'Enter a title with at least 3 characters.';

  const price = Number(fields.pricePerUnit);
  if (!Number.isFinite(price) || price <= 0) return 'Enter a price greater than zero.';

  const quantity = Number(fields.quantity);
  if (!Number.isFinite(quantity) || quantity <= 0) return 'Enter a quantity greater than zero.';
  return null;
}
