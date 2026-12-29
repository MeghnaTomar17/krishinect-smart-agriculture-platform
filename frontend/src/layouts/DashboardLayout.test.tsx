import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import DashboardLayout from './DashboardLayout';

const account = vi.hoisted(() => ({ role: 'farmer' }));
vi.mock('../context/AuthContext', () => ({ useAuth: () => ({ user: { role: account.role, email: 'test@example.test' }, logout: vi.fn() }) }));
vi.mock('../hooks/useUnreadMessages', () => ({ useUnreadMessages: () => ({ unreadCount: 2, unreadNotificationCount: 0 }) }));

describe('Workspace navigation', () => {
  beforeEach(() => { account.role = 'farmer'; });
  it('exposes farmer price forecasting and indicates the active route', () => {
    render(<MemoryRouter initialEntries={['/price-forecasting']}><DashboardLayout /></MemoryRouter>);
    const link = screen.getByRole('link', { name: 'Market price intelligence' });
    expect(link).toHaveAttribute('href', '/price-forecasting');
    expect(link).toHaveAttribute('aria-current', 'page');
  });
  it('does not expose farmer-only tools to buyers', () => {
    account.role = 'buyer';
    render(<MemoryRouter initialEntries={['/buyer']}><DashboardLayout /></MemoryRouter>);
    expect(screen.queryByRole('link', { name: 'Market price intelligence' })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Field map' })).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Buyer home' })).toHaveAttribute('aria-current', 'page');
    fireEvent.click(screen.getByRole('button', {name: 'Markets'}));
    expect(screen.getByRole('link', {name: 'Marketplace'})).toHaveAttribute('href', '/marketplace');
    expect(screen.queryByRole('link', {name: 'Market price intelligence'})).not.toBeInTheDocument();
  });
  it('lets a farmer open another contextual group without changing route', () => {
    render(<MemoryRouter initialEntries={['/farmer']}><DashboardLayout /></MemoryRouter>);
    fireEvent.click(screen.getByRole('button',{name:'Land'}));
    expect(screen.getByRole('link',{name:'Field map'})).toHaveAttribute('href','/maps');
    fireEvent.click(screen.getByRole('button',{name:'Intelligence'}));
    expect(screen.getByRole('link',{name:'Disease detection'})).toHaveAttribute('href','/disease-detection');
  });
  it.each([
    ['/fields/field-id', 'Land', 'Farms & fields'],
    ['/knowledge/source-key', 'Resources', 'Knowledge'],
    ['/marketplace/create', 'Markets', 'My listings'],
    ['/marketplace/listing-id/edit', 'Markets', 'My listings'],
    ['/marketplace/listing-id', 'Markets', 'Marketplace'],
  ])('selects the contextual parent on %s', (path, group, item) => {
    render(<MemoryRouter initialEntries={[path]}><DashboardLayout /></MemoryRouter>);
    expect(screen.getByRole('button', {name: group})).toHaveClass('is-current');
    expect(screen.getByRole('link', {name: item})).toHaveAttribute('aria-current', 'page');
  });
  it.each(['farmer', 'buyer', 'admin'])('marks Markets as the current group on the mandi page for %s', (role) => {
    account.role = role;
    render(<MemoryRouter initialEntries={['/mandi']}><DashboardLayout /></MemoryRouter>);
    const group = screen.getByRole('button', { name: 'Markets' });
    expect(group).toHaveClass('is-current');
    expect(group).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByRole('link', { name: 'Mandi prices' })).toHaveAttribute('aria-current', 'page');
    fireEvent.click(screen.getByRole('button', { name: role === 'admin' ? 'Operations' : 'Overview' }));
    expect(group).toHaveClass('is-current');
    expect(group).toHaveAttribute('aria-expanded', 'false');
  });
  it('closes the mobile navigation on Escape', () => {
    vi.stubGlobal('matchMedia', () => ({ matches: true, addEventListener: vi.fn(), removeEventListener: vi.fn() }));
    try {
      render(<MemoryRouter><DashboardLayout /></MemoryRouter>);
      fireEvent.click(screen.getByRole('button', { name: 'Open navigation menu' }));
      expect(screen.getByRole('button', { name: 'Close navigation menu' })).toHaveAttribute('aria-expanded', 'true');
      fireEvent.keyDown(window, { key: 'Escape' });
      expect(screen.getByRole('button', { name: 'Open navigation menu' })).toHaveAttribute('aria-expanded', 'false');
    } finally { vi.unstubAllGlobals(); }
  });
});
