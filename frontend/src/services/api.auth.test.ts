import axios, { AxiosError, AxiosHeaders, type InternalAxiosRequestConfig } from 'axios';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { api, getAuthToken, setAuthToken } from './api';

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
