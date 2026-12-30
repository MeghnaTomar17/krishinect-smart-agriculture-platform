import { fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import Landing from './Landing';

describe('Public landing', () => {
  it('presents the six supported scopes and verified dated market evidence', () => {
    render(<MemoryRouter><Landing /></MemoryRouter>);
    expect(screen.getByRole('heading', { name: /Rooted in nature.*Driven by intelligence/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Historical Market Price Intelligence' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Next-Day Soil Moisture Estimation' })).toBeInTheDocument();
    expect(screen.getByText(/historical intelligence, not future-price forecasts/)).toBeInTheDocument();
    expect(screen.getByText(/30,341 official observations verified at launch/)).toBeInTheDocument();
    expect(screen.getByText(/synchronize automatically every day at 8 PM IST through India API/)).toBeInTheDocument();
    expect(screen.getByText('283')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Explore marketplace' })).toHaveAttribute('href', '/marketplace');
    expect(screen.getByRole('link', { name: 'Privacy policy' })).toHaveAttribute('href', '/privacy');
  });

  it('toggles mobile navigation and closes it after selecting a section', () => {
    render(<MemoryRouter><Landing /></MemoryRouter>);
    const menu = screen.getByRole('button', { name: 'Menu' });
    expect(menu).toHaveAttribute('aria-expanded', 'false');
    fireEvent.click(menu);
    expect(menu).toHaveAttribute('aria-expanded', 'true');
    fireEvent.click(within(screen.getByRole('navigation', { name: 'Public navigation' })).getByRole('link', { name: 'Intelligence' }));
    expect(menu).toHaveAttribute('aria-expanded', 'false');
  });

  it('does not expose the private validation image in the public build', () => {
    vi.stubEnv('DEV', false);
    try {
      render(<MemoryRouter><Landing /></MemoryRouter>);
      expect(screen.getByRole('heading', { name: 'How model attention works' })).toBeInTheDocument();
      expect(screen.queryByRole('img', { name: /Validation leaf photographs/ })).not.toBeInTheDocument();
    } finally {
      vi.unstubAllEnvs();
    }
  });
});
