import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { SavedNotice } from './FieldContextSelect';

describe('Prediction history feedback', () => {
  it('renders explicit failure without a field-history link', () => {
    render(<MemoryRouter><SavedNotice fieldId="field" historyStatus="not_saved" /></MemoryRouter>);
    expect(screen.getByRole('status')).toHaveTextContent('was not saved');
    expect(screen.queryByRole('link')).not.toBeInTheDocument();
  });
  it('confirms saved history only when a record ID exists', () => {
    render(<MemoryRouter><SavedNotice fieldId="field" recordId="record" historyStatus="saved" /></MemoryRouter>);
    expect(screen.getByRole('status')).toHaveTextContent('Saved to your prediction history');
    expect(screen.getByRole('link')).toHaveAttribute('href', '/fields/field');
  });
});
