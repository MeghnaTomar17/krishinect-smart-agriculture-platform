import axios, { AxiosError, AxiosHeaders, type InternalAxiosRequestConfig } from 'axios';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { api, getAuthToken, refreshSession, setAuthToken } from './api';
import { authService } from './authService';

function unauthorized(config: InternalAxiosRequestConfig) {
  const response = {
    data: { detail: 'Could not validate credentials' },
    status: 401,
    statusText: 'Unauthorized',
    headers: new AxiosHeaders(),
    config,
  };
  return new AxiosError('Unauthorized', 'ERR_BAD_REQUEST', config, undefined, response);
}

describe('API authentication refresh', () => {
  afterEach(() => {
    setAuthToken(null);
    vi.restoreAllMocks();
    api.defaults.adapter = undefined;
    document.cookie = 'krishinect_csrf=; Max-Age=0; path=/';
  });

  it('shares one refresh request across concurrent unauthorized calls', async () => {
    document.cookie = 'krishinect_csrf=csrf-test-token; path=/';
    setAuthToken('expired-access');
    const refresh = vi.spyOn(axios, 'post').mockResolvedValue({ data: { access_token: 'fresh-access' } });
    const adapter = vi.fn(async (config: InternalAxiosRequestConfig) => {
      if (config.headers.Authorization === 'Bearer fresh-access') {
        return {
          data: { ok: true }, status: 200, statusText: 'OK', headers: new AxiosHeaders(), config,
        };
      }
      throw unauthorized(config);
    });
    api.defaults.adapter = adapter;

    const [first, second] = await Promise.all([
      api.get('/api/v1/farms'),
      api.get('/api/v1/notifications'),
    ]);

    expect(first.status).toBe(200);
    expect(second.status).toBe(200);
    expect(refresh).toHaveBeenCalledTimes(1);
    expect(refresh.mock.calls[0]?.[2]?.headers).toMatchObject({ 'X-CSRF-Token': 'csrf-test-token' });
    expect(getAuthToken()).toBe('fresh-access');
    expect(adapter).toHaveBeenCalledTimes(4);
  });

  it('joins bootstrap restoration and a concurrent unauthorized request into one rotating refresh', async () => {
    document.cookie = 'krishinect_csrf=csrf-test-token; path=/';
    let resolveRefresh!: (value: { data: { access_token: string } }) => void;
    const refresh = vi.spyOn(axios, 'post').mockReturnValue(new Promise(resolve => { resolveRefresh = resolve; }));
    const adapter = vi.fn(async (config: InternalAxiosRequestConfig) => {
      if (config.headers.Authorization !== 'Bearer new-access') throw unauthorized(config);
      return { data: { ok: true }, status: 200, statusText: 'OK', headers: new AxiosHeaders(), config };
    });
    api.defaults.adapter = adapter;
    const restore = authService.restoreSession();
    const secondRestore = authService.restoreSession();
    const request = api.get('/api/v1/users/me');
    await vi.waitFor(() => expect(adapter).toHaveBeenCalledTimes(1));
    expect(refresh).toHaveBeenCalledTimes(1);
    expect(refresh.mock.calls[0]?.[2]).toMatchObject({
      withCredentials: true, headers: { 'X-CSRF-Token': 'csrf-test-token' },
    });
    resolveRefresh({ data: { access_token: 'new-access' } });
    await Promise.all([restore, secondRestore, request]);
    expect(refresh).toHaveBeenCalledTimes(1);
    expect(getAuthToken()).toBe('new-access');
  });

  it('does not let a stale refresh response replace a newer account token', async () => {
    let resolveRefresh!: (value: { data: { access_token: string } }) => void;
    vi.spyOn(axios, 'post').mockReturnValue(new Promise(resolve => { resolveRefresh = resolve; }));
    const stale = refreshSession();
    const assertion = expect(stale).rejects.toThrow('Session changed during refresh');
    setAuthToken('different-account');
    resolveRefresh({ data: { access_token: 'old-account' } });
    await assertion;
    expect(getAuthToken()).toBe('different-account');
  });

  it('never replays an unauthorized request from the previous account under a new account', async () => {
    setAuthToken('farmer-access');
    let rejectRequest!: () => void;
    const refresh = vi.spyOn(axios, 'post');
    const adapter = vi.fn((config: InternalAxiosRequestConfig) => new Promise<never>((_, reject) => {
      rejectRequest = () => reject(unauthorized(config));
    }));
    // Use the real adapter/error pipeline with a deliberately delayed old response.
    api.defaults.adapter = adapter;
    const request = api.get('/api/v1/farmers/profile');
    const assertion = expect(request).rejects.toMatchObject({ response: { status: 401 } });
    await vi.waitFor(() => expect(adapter).toHaveBeenCalledTimes(1));
    setAuthToken('buyer-access');
    // The captured rejection is produced from the original request config.
    rejectRequest();
    await assertion;
    expect(adapter).toHaveBeenCalledTimes(1);
    expect(refresh).not.toHaveBeenCalled();
    expect(getAuthToken()).toBe('buyer-access');
  });

  it('reuses the new access token for a delayed unauthorized response without another rotation', async () => {
    setAuthToken('old-access');
    const refresh = vi.spyOn(axios, 'post').mockResolvedValue({ data: { access_token: 'new-access' } });
    let releaseLate!: () => void;
    const adapter = vi.fn(async (config: InternalAxiosRequestConfig) => {
      if (config.headers.Authorization === 'Bearer new-access') {
        return { data: {}, status: 200, statusText: 'OK', headers: new AxiosHeaders(), config };
      }
      if (config.url?.endsWith('/late')) await new Promise<void>(resolve => { releaseLate = resolve; });
      throw unauthorized(config);
    });
    api.defaults.adapter = adapter;
    const late = api.get('/api/v1/late');
    await vi.waitFor(() => expect(adapter).toHaveBeenCalledTimes(1));
    await api.get('/api/v1/early');
    releaseLate();
    await late;
    expect(refresh).toHaveBeenCalledTimes(1);
    expect(getAuthToken()).toBe('new-access');
  });

  it('waits for rotation before sending logout with the current CSRF cookie', async () => {
    document.cookie = 'krishinect_csrf=csrf-before; path=/';
    let resolveRefresh!: (value: { data: { access_token: string } }) => void;
    vi.spyOn(axios, 'post').mockReturnValue(new Promise(resolve => { resolveRefresh = resolve; }));
    const adapter = vi.fn(async (config: InternalAxiosRequestConfig) => {
      expect(config.url).toBe('/api/v1/auth/logout');
      expect(config.headers.get('X-CSRF-Token')).toBe('csrf-after');
      return { data: {}, status: 204, statusText: 'OK', headers: new AxiosHeaders(), config };
    });
    api.defaults.adapter = adapter;
    const restore = authService.restoreSession();
    const logout = authService.logout();
    await Promise.resolve();
    expect(adapter).not.toHaveBeenCalled();
    document.cookie = 'krishinect_csrf=csrf-after; path=/';
    resolveRefresh({ data: { access_token: 'new-access' } });
    await Promise.all([restore, logout]);
    expect(adapter).toHaveBeenCalledTimes(1);
    expect(getAuthToken()).toBeNull();
  });

  it('does not recursively refresh authentication entry points', async () => {
    const refresh = vi.spyOn(axios, 'post');
    api.defaults.adapter = async (config) => { throw unauthorized(config); };
    await expect(api.post('/api/v1/auth/login', { email: 'user@example.com', password: 'password' }))
      .rejects.toMatchObject({ response: { status: 401 } });
    expect(refresh).not.toHaveBeenCalled();
  });

  it('clears the in-memory token and announces terminal session expiry', async () => {
    const expired = vi.fn();
    window.addEventListener('krishinect:session-expired', expired);
    setAuthToken('expired-access');
    vi.spyOn(axios, 'post').mockRejectedValue(new Error('refresh rejected'));
    api.defaults.adapter = async (config) => { throw unauthorized(config); };

    await expect(api.get('/api/v1/users/me')).rejects.toThrow('refresh rejected');
    expect(getAuthToken()).toBeNull();
    expect(expired).toHaveBeenCalledTimes(1);
    window.removeEventListener('krishinect:session-expired', expired);
  });
});
