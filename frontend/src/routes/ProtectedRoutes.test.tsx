import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const authMock = vi.hoisted(() => vi.fn());
vi.mock('../context/AuthContext', () => ({ useAuth: authMock }));

import { ProtectedRoute } from './ProtectedRoutes';

function renderProtectedRoute() {
  return render(
    <MemoryRouter initialEntries={['/private']}>
      <Routes>
        <Route path="/login" element={<p>Login screen</p>} />
        <Route path="/buyer" element={<p>Buyer home</p>} />
        <Route path="/private" element={
          <ProtectedRoute allowedRoles={['farmer']}>
            <p>Farmer-only tools</p>
          </ProtectedRoute>
        } />
      </Routes>
    </MemoryRouter>,
  );
}

describe('ProtectedRoute', () => {
  beforeEach(() => vi.clearAllMocks());

  it('shows loading while authentication is unresolved', () => {
    authMock.mockReturnValue({ isLoading: true, isAuthenticated: false, user: null });
    renderProtectedRoute();
    expect(screen.getByText('Loading...')).toBeInTheDocument();
  });

  it('redirects signed-out users to login', () => {
    authMock.mockReturnValue({ isLoading: false, isAuthenticated: false, user: null });
    renderProtectedRoute();
    expect(screen.getByText('Login screen')).toBeInTheDocument();
  });

  it('redirects a buyer away from farmer-only routes', () => {
    authMock.mockReturnValue({
      isLoading: false,
      isAuthenticated: true,
      user: { id: 'buyer-id', email: 'buyer@example.test', role: 'buyer' },
    });
    renderProtectedRoute();
    expect(screen.getByText('Buyer home')).toBeInTheDocument();
    expect(screen.queryByText('Farmer-only tools')).not.toBeInTheDocument();
  });
});
