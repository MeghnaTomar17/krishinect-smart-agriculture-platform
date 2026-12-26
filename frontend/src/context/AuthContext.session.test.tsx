import React from 'react';
import axios, { AxiosError, AxiosHeaders, type InternalAxiosRequestConfig } from 'axios';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it } from 'vitest';
import { AuthProvider, useAuth } from './AuthContext';
import { ProtectedRoute } from '../routes/ProtectedRoutes';
import { api, getAuthToken, setAuthToken } from '../services/api';
import type { UserRole } from '../types/user';

const originalAdapter = api.defaults.adapter;
const originalGlobalAdapter = axios.defaults.adapter;

function response(config: InternalAxiosRequestConfig, status: number, data: unknown) {
  return { config, status, statusText: String(status), headers: new AxiosHeaders(), data };
}

function unauthorized(config: InternalAxiosRequestConfig): never {
  throw new AxiosError('Unauthorized', 'ERR_BAD_REQUEST', config, undefined, response(config, 401, {}));
}

// Model the already-tested backend policy: one successful rotation, followed by
// revocation on reuse. No refresh token is exposed to application JavaScript.
function rotatingSession(role: UserRole, initialStatus: 'active' | 'expired' | 'revoked' = 'active') {
  let csrf = 'csrf-original';
  let refreshCalls = 0;
  let revoked = initialStatus !== 'active';
  document.cookie = 'krishinect_csrf=csrf-original; path=/';
  const adapter = async (config: InternalAxiosRequestConfig) => {
    const path = config.url ?? '';
    if (path.endsWith('/auth/refresh')) {
      refreshCalls++;
      const submittedCsrf = config.headers.get('X-CSRF-Token');
      // Both StrictMode effects can enter before either response arrives.
      await new Promise(resolve => setTimeout(resolve, 0));
      if (revoked || submittedCsrf !== csrf) {
        revoked = true;
        unauthorized(config);
      }
      csrf = 'csrf-rotated';
      document.cookie = 'krishinect_csrf=csrf-rotated; path=/';
      return response(config, 200, { access_token: role + '-access', token_type: 'bearer', role });
    }
    if (path.endsWith('/users/me')) {
      if (revoked || config.headers.get('Authorization') !== 'Bearer ' + role + '-access') unauthorized(config);
      return response(config, 200, { id: role + '-id', email: role + '@example.com', role });
    }
    if (path.endsWith('/auth/logout')) {
      expect(config.headers.get('X-CSRF-Token')).toBe(csrf);
      revoked = true;
      return response(config, 204, null);
    }
    throw new Error('Unexpected request: ' + path);
  };
  api.defaults.adapter = adapter;
  axios.defaults.adapter = adapter;
  return { get refreshCalls() { return refreshCalls; }, get revoked() { return revoked; } };
}

function SessionProbe() {
  const { user, isLoading, logout } = useAuth();
  return <>
    <div data-testid="session">{isLoading ? 'loading' : user?.role ?? 'anonymous'}</div>
    <button onClick={() => void logout()}>Logout</button>
  </>;
}

function mount(path = '/farmer') {
  return render(<React.StrictMode><MemoryRouter initialEntries={[path]}>
    <AuthProvider>
      <SessionProbe />
      <Routes>
        <Route path="/farmer" element={<ProtectedRoute allowedRoles={['farmer']}><div>Farmer dashboard</div></ProtectedRoute>} />
        <Route path="/buyer" element={<ProtectedRoute allowedRoles={['buyer']}><div>Buyer dashboard</div></ProtectedRoute>} />
        <Route path="/login" element={<div>Login required</div>} />
      </Routes>
    </AuthProvider>
  </MemoryRouter></React.StrictMode>);
}

describe('auth reload with StrictMode and rotating cookies', () => {
  afterEach(() => {
    setAuthToken(null);
    api.defaults.adapter = originalAdapter;
    axios.defaults.adapter = originalGlobalAdapter;
    document.cookie = 'krishinect_csrf=; Max-Age=0; path=/';
  });

  it.each(['farmer', 'buyer'] as const)('recovers the %s session with exactly one refresh and preserves route isolation', async role => {
    const session = rotatingSession(role);
    // Browser reload loses the in-memory access token but keeps cookies.
    setAuthToken(null);
    mount(role === 'farmer' ? '/buyer' : '/farmer');
    await waitFor(() => expect(screen.getByTestId('session')).not.toHaveTextContent('loading'));
    expect(session.refreshCalls).toBe(1);
    expect(session.revoked).toBe(false);
    expect(screen.getByTestId('session')).toHaveTextContent(role);
    expect(await screen.findByText(role === 'farmer' ? 'Farmer dashboard' : 'Buyer dashboard')).toBeInTheDocument();
    expect(getAuthToken()).toBe(role + '-access');
  });

  it.each(['expired', 'revoked'] as const)('fails closed on an %s session without recursive refresh', async status => {
    const session = rotatingSession('farmer', status);
    mount();
    await screen.findByText('Login required');
    expect(session.refreshCalls).toBe(1);
    expect(getAuthToken()).toBeNull();
    expect(screen.getByTestId('session')).toHaveTextContent('anonymous');
  });

  it('logs out a restored session and cannot restore it on a subsequent mount', async () => {
    const session = rotatingSession('farmer');
    const first = mount();
    await screen.findByText('Farmer dashboard');
    fireEvent.click(screen.getByRole('button', { name: 'Logout' }));
    await screen.findByText('Login required');
    expect(session.revoked).toBe(true);
    expect(getAuthToken()).toBeNull();
    first.unmount();
    mount();
    await screen.findByText('Login required');
    expect(session.refreshCalls).toBe(2);
    expect(getAuthToken()).toBeNull();
  });
});
