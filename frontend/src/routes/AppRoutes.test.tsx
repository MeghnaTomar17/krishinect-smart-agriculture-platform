import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('../context/AuthContext', () => ({ useAuth: () => ({ isLoading: false, isAuthenticated: false, user: null }) }));
vi.mock('../pages/marketplace/CropListings', () => ({ default: () => <h1>Public listing feed</h1> }));
vi.mock('../pages/marketplace/CropDetails', () => ({ default: () => <h1>Public listing detail</h1> }));
vi.mock('../pages/marketplace/CreateListing', () => ({ default: () => <h1>Private creation</h1> }));
vi.mock('../pages/auth/Login', () => ({ default: () => <h1>Login screen</h1> }));
import AppRoutes from './AppRoutes';

describe('Public marketplace routes', () => {
  beforeEach(() => window.history.replaceState({}, '', '/'));
  it('presents the public Living Terrain landing with real account and marketplace routes', () => {
    render(<AppRoutes />);
    expect(screen.getByRole('heading', { name: /Rooted in nature.*Driven by intelligence/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Create your account/i })).toHaveAttribute('href', '/register');
    expect(screen.getByRole('link', { name: 'Explore marketplace' })).toHaveAttribute('href', '/marketplace');
  });
  it('allows visitors to browse and offers sign-in', async () => {
    window.history.replaceState({}, '', '/marketplace');
    render(<AppRoutes />);
    expect(screen.getByRole('link', { name: 'Sign in' })).toHaveAttribute('href', '/login');
    expect(screen.getByRole('status')).toHaveTextContent('Loading page\u2026');
    expect(await screen.findByRole('heading', { name: 'Public listing feed' })).toBeInTheDocument();
  });
  it('makes the privacy policy publicly readable without authentication', () => {
    window.history.replaceState({}, '', '/privacy');
    render(<AppRoutes />);
    expect(screen.getByRole('heading', { name: 'Privacy policy' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Authentication and Google Sign-In' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'External services' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Login screen' })).not.toBeInTheDocument();
  });
  it('links the shared authentication layout to the public policy', () => {
    window.history.replaceState({}, '', '/login');
    render(<AppRoutes />);
    const link = screen.getByRole('link', { name: 'Privacy policy' });
    expect(link).toHaveAttribute('href', '/privacy');
    fireEvent.click(link);
    expect(screen.getByRole('heading', { name: 'Privacy policy' })).toBeInTheDocument();
  });
  it('allows visitors to open a listing detail', async () => {
    window.history.replaceState({}, '', '/marketplace/listing-id');
    render(<AppRoutes />);
    expect(await screen.findByRole('heading', { name: 'Public listing detail' })).toBeInTheDocument();
  });
  it('shows an intentional recovery page for an unknown route', () => {
    window.history.replaceState({}, '', '/unknown-route');
    render(<AppRoutes />);
    expect(screen.getByRole('heading', { name: 'Page not found' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Go to sign in' })).toHaveAttribute('href', '/login');
  });
  it('still protects listing creation', () => {
    window.history.replaceState({}, '', '/marketplace/create');
    render(<AppRoutes />);
    expect(screen.getByRole('heading', { name: 'Login screen' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Private creation' })).not.toBeInTheDocument();
  });
});
