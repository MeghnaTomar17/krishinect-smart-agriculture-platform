import { describe, expect, it } from 'vitest';
import { validateListingDraft } from './listingValidation';

const validFields = {
  categoryId: 'category-id',
  title: 'Fresh wheat',
  pricePerUnit: '1200',
  quantity: '8.5',
};

describe('validateListingDraft', () => {
  it('accepts a complete positive-price and positive-quantity listing', () => {
    expect(validateListingDraft(validFields)).toBeNull();
  });

  it('requires category and a non-whitespace title', () => {
    expect(validateListingDraft({ ...validFields, categoryId: '' })).toMatch(/category/i);
    expect(validateListingDraft({ ...validFields, title: '  ' })).toMatch(/title/i);
  });

  it('rejects invalid, zero, or negative price and quantity', () => {
    for (const pricePerUnit of ['', '0', '-1', 'not-a-number']) {
      expect(validateListingDraft({ ...validFields, pricePerUnit })).toMatch(/price/i);
    }
    for (const quantity of ['', '0', '-1', 'not-a-number']) {
      expect(validateListingDraft({ ...validFields, quantity })).toMatch(/quantity/i);
    }
  });
});
