import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import BrandLogo from './BrandLogo';

describe('KrishiNect identity', () => {
  it('keeps the accessible workspace home link and local dark symbol', () => {
    render(<MemoryRouter><BrandLogo to="/farmer" variant="dark" /></MemoryRouter>);
    const link = screen.getByRole('link', { name: 'KrishiNect home' });
    expect(link).toHaveAttribute('href', '/farmer');
    expect(link).toHaveTextContent('KrishiNect');
    expect(link.querySelector('img')).toHaveAttribute('src', '/brand/symbol-dark.svg');
  });

  it('supports a labelled standalone symbol without requiring a router', () => {
    render(<BrandLogo variant="mono" size="sm" symbolOnly />);
    const logo = screen.getByRole('img', { name: 'KrishiNect' });
    expect(logo).toHaveClass('brand-logo--sm');
    expect(logo.querySelector('img')).toHaveAttribute('src', '/brand/symbol-mono.svg');
    expect(logo.querySelector('img')).toHaveAttribute('alt', '');
  });
});
