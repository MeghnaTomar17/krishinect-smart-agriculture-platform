import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios';

// Empty default keeps browser requests same-origin so the Vite proxy can route
// /api locally. Production deployments should serve the UI and API same-site.
const API_URL = import.meta.env.VITE_API_URL ?? '';

export const api = axios.create({
  baseURL: API_URL,
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
});

let accessToken: string | null = null;
let refreshPromise: Promise<string> | null = null;
let sessionGeneration = 0;

try {
  // Remove the legacy persistent access token once; the new access token is memory-only.
  localStorage.removeItem('krishinect_token');
} catch {
  // Storage can be unavailable in hardened browser contexts.
}

declare module 'axios' {
  export interface AxiosRequestConfig {
    authRetry?: boolean;
    authGeneration?: number;
  }
}

export function setAuthToken(token: string | null): void {
  // Explicit login, logout or token clearing supersedes an in-flight refresh.
  sessionGeneration++;
  applyAuthToken(token);
}

function applyAuthToken(token: string | null): void {
  accessToken = token;
  if (token) {
    api.defaults.headers.common.Authorization = `Bearer ${token}`;
  } else {
    delete api.defaults.headers.common.Authorization;
  }
}

export function getAuthToken(): string | null {
  return accessToken;
}

function getCsrfCookie(): string {
  const cookie = document.cookie.split('; ').find((item) => item.startsWith('krishinect_csrf='))
    ?? document.cookie.split('; ').find((item) => item.startsWith('__Host-krishinect_csrf='));
  return cookie ? decodeURIComponent(cookie.slice(cookie.indexOf('=') + 1)) : '';
}

function publishSessionExpired(): void {
  setAuthToken(null);
  window.dispatchEvent(new Event('krishinect:session-expired'));
}

async function refreshAccessToken(): Promise<string> {
  const csrfToken = getCsrfCookie();
  const { data } = await axios.post<{ access_token: string }>(
    `${API_URL}/api/v1/auth/refresh`,
    {},
    {
      withCredentials: true,
      headers: csrfToken ? { 'X-CSRF-Token': csrfToken } : {},
    },
  );
  return data.access_token;
}

// The bootstrap and interceptor must share the same rotating-cookie request.
export function refreshSession(): Promise<string> {
  if (refreshPromise) return refreshPromise;
  const generation = sessionGeneration;
  refreshPromise = refreshAccessToken()
    .then(token => {
      if (generation !== sessionGeneration) throw new Error('Session changed during refresh');
      applyAuthToken(token);
      return token;
    })
    .catch(error => {
      if (generation === sessionGeneration) publishSessionExpired();
      throw error;
    })
    .finally(() => { refreshPromise = null; });
  return refreshPromise;
}

// Allow a pending cookie rotation to settle before an explicit account change.
export async function waitForSessionRefresh(): Promise<void> {
  if (refreshPromise) await refreshPromise.catch(() => undefined);
}

function isAuthEntryPoint(url = ''): boolean {
  return /\/api\/v1\/auth\/(login|register\/|refresh|logout|password\/forgot|password\/reset|email\/verification\/confirm|google(?:\/|$))/.test(url);
}

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  config.authGeneration ??= sessionGeneration;
  if (config.authGeneration !== sessionGeneration) {
    throw new axios.CanceledError('Session changed before request');
  }
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const config = error.config;
    if (error.response?.status !== 401 || !config || isAuthEntryPoint(config.url)) {
      return Promise.reject(error);
    }
    if (config.authRetry) {
      if (config.authGeneration === sessionGeneration) publishSessionExpired();
      return Promise.reject(error);
    }

    // A request started under another login must not be replayed as the new user.
    if (config.authGeneration !== sessionGeneration) return Promise.reject(error);
    config.authRetry = true;
    const generation = sessionGeneration;
    // A late 401 may arrive after another request has already refreshed the token.
    const token = accessToken && config.headers.Authorization !== `Bearer ${accessToken}`
      ? accessToken
      : await refreshSession();
    if (generation !== sessionGeneration) return Promise.reject(error);
    config.headers.Authorization = `Bearer ${token}`;
    return api(config);
  },
);

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) return detail.map((item) => item.msg).join(', ');
  }
  return 'Something went wrong. Please try again.';
}
