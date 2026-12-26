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

try {
  // Remove the legacy persistent access token once; the new access token is memory-only.
  localStorage.removeItem('krishinect_token');
} catch {
  // Storage can be unavailable in hardened browser contexts.
}

declare module 'axios' {
  export interface AxiosRequestConfig {
    authRetry?: boolean;
  }
}

export function setAuthToken(token: string | null): void {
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
  setAuthToken(data.access_token);
  return data.access_token;
}

function isAuthEntryPoint(url = ''): boolean {
  return /\/api\/v1\/auth\/(login|register\/|refresh|logout|password\/forgot|password\/reset|email\/verification\/confirm)/.test(url);
}

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const config = error.config;
    if (error.response?.status !== 401 || !config || config.authRetry || isAuthEntryPoint(config.url)) {
      return Promise.reject(error);
    }

    config.authRetry = true;
    try {
      refreshPromise ??= refreshAccessToken().finally(() => { refreshPromise = null; });
      const token = await refreshPromise;
      config.headers.Authorization = `Bearer ${token}`;
      return await api(config);
    } catch (refreshError) {
      publishSessionExpired();
      return Promise.reject(refreshError);
    }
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
