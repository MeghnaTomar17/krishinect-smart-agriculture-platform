import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('../context/AuthContext', () => ({ useAuth: () => ({ isLoading: false, isAuthenticated: false, user: null }) }));
vi.mock('../pages/marketplace/CropListings', () => ({ default: () => <h1>Public listing feed</h1> }));
vi.mock('../pages/marketplace/CropDetails', () => ({ default: () => <h1>Public listing detail</h1> }));
vi.mock('../pages/marketplace/CreateListing', () => ({ default: () => <h1>Private creation</h1> }));
vi.mock('../pages/auth/Login', () => ({ default: () => <h1>Login screen</h1> }));
import AppRoutes from './AppRoutes';

describe('Public marketplace routes', () => {
  beforeEach(() => window.history.replaceState({}, '', '/'));
  it('allows visitors to browse and offers sign-in', () => {
    window.history.replaceState({}, '', '/marketplace');
    render(<AppRoutes />);
    expect(screen.getByRole('heading', { name: 'Public listing feed' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Sign in' })).toHaveAttribute('href', '/login');
  });
  it('allows visitors to open a listing detail', () => {
    window.history.replaceState({}, '', '/marketplace/listing-id');
    render(<AppRoutes />);
    expect(screen.getByRole('heading', { name: 'Public listing detail' })).toBeInTheDocument();
  });
  it('still protects listing creation', () => {
    window.history.replaceState({}, '', '/marketplace/create');
    render(<AppRoutes />);
    expect(screen.getByRole('heading', { name: 'Login screen' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Private creation' })).not.toBeInTheDocument();
  });
});
