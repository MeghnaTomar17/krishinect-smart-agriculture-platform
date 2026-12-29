import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { User } from '../../types/user';

const mocks = vi.hoisted(() => ({
  context: { user: null as User | null, isLoading: false, login: vi.fn(), registerFarmer: vi.fn(), registerBuyer: vi.fn(), refreshUser: vi.fn(), logoutAll: vi.fn() },
  status: vi.fn(), start: vi.fn(), onboarding: vi.fn(), complete: vi.fn(), link: vi.fn(), sessions: vi.fn(), navigateGoogle: vi.fn(),
}));
vi.mock('../../context/AuthContext', () => ({ useAuth: () => mocks.context }));
vi.mock('../../services/authService', () => ({ authService: {
  googleStatus: mocks.status, startGoogle: mocks.start, googleOnboarding: mocks.onboarding, completeGoogleOnboarding: mocks.complete,
  startGoogleLink: mocks.link, listSessions: mocks.sessions,
} }));
vi.mock('./googleNavigation', async importOriginal => ({ ...await importOriginal<typeof import('./googleNavigation')>(), navigateToGoogle: mocks.navigateGoogle }));

import Login from './Login';
import Register from './Register';
import CheckEmail from './CheckEmail';
import GoogleAuth from './GoogleAuth';
import AccountSecurity from '../profile/AccountSecurity';
import { googleAuthorizationUrl } from './googleNavigation';

const authorizationUrl = 'https://accounts.google.com/o/oauth2/v2/auth?state=test';
const signedIn = (role: User['role']): User => ({ id: `id-${role}`, email: 'user@example.test', role, email_verified_at: '2026-12-28T00:00:00Z' });
const mount = (initial = '/google-auth?status=success') => render(<MemoryRouter initialEntries={[initial]}><Routes>
  <Route path="/login" element={<Login />} /><Route path="/register" element={<Register />} /><Route path="/google-auth" element={<GoogleAuth />} />
  <Route path="/check-email" element={<CheckEmail />} />
  <Route path="/farmer" element={<div>Farmer workspace</div>} /><Route path="/buyer" element={<div>Buyer workspace</div>} /><Route path="/profile" element={<AccountSecurity />} />
</Routes></MemoryRouter>);

describe('Google sign-in and account linking', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    mocks.context.user = null;
    mocks.context.isLoading = false;
    mocks.status.mockResolvedValue({ enabled: false });
    mocks.sessions.mockResolvedValue([]);
    mocks.context.refreshUser.mockResolvedValue(undefined);
  });

  it('keeps the default sign-in compact, hides unavailable Google and exposes password visibility', async () => {
    mount('/login');
    await waitFor(() => expect(mocks.status).toHaveBeenCalled());
    expect(screen.getByLabelText(/Email address/)).toBeInTheDocument();
    const password = screen.getByLabelText(/^Password/);
    fireEvent.change(password, { target: { value: 'example-password' } });
    expect(password).toHaveAttribute('type', 'password');
    fireEvent.click(screen.getByRole('button', { name: 'Show password' }));
    expect(password).toHaveAttribute('type', 'text');
    expect(password).toHaveValue('example-password');
    fireEvent.click(screen.getByRole('button', { name: 'Hide password' }));
    expect(password).toHaveAttribute('type', 'password');
    expect(screen.getByRole('link', { name: /Forgot your password/ })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Create an account/ })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /verif|marketplace/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Sign in with Google' })).not.toBeInTheDocument();
    expect(mocks.context.login).not.toHaveBeenCalled();
  });

  it('provides generic verification recovery only after a failed password sign-in', async () => {
    mocks.context.login.mockRejectedValue({ isAxiosError: true, response: { data: { detail: 'Incorrect email or password' } } });
    mount('/login');
    fireEvent.change(screen.getByLabelText(/Email address/), { target: { value: 'user@example.test' } });
    fireEvent.change(screen.getByLabelText(/^Password/), { target: { value: 'example-password' } });
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/Incorrect email or password/);
    expect(screen.getByRole('link', { name: /If you still need to verify/ })).toHaveAttribute('href', '/check-email');
  });

  it('does not imply verification trouble on unrelated sign-in errors', async () => {
    mocks.context.login.mockRejectedValue(new Error('network failure'));
    mount('/login');
    fireEvent.change(screen.getByLabelText(/Email address/), { target: { value: 'user@example.test' } });
    fireEvent.change(screen.getByLabelText(/^Password/), { target: { value: 'example-password' } });
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/Please try again/);
    expect(screen.queryByRole('link', { name: /If you still need to verify/ })).not.toBeInTheDocument();
  });

  it.each(['farmer', 'buyer'] as const)('routes generic %s registration acceptance to the same recovery guidance', async role => {
    const register = role === 'farmer' ? mocks.context.registerFarmer : mocks.context.registerBuyer;
    register.mockResolvedValue(undefined);
    mount('/register');
    fireEvent.change(screen.getByLabelText(/I am joining as/), { target: { value: role } });
    fireEvent.change(screen.getByLabelText(/Your name/), { target: { value: 'Returning User' } });
    fireEvent.change(screen.getByLabelText(/Email address/), { target: { value: 'returning@example.test' } });
    fireEvent.change(screen.getByLabelText(/^Password/), { target: { value: 'example-password-123' } });
    fireEvent.click(screen.getByRole('button', { name: 'Create account' }));
    expect(await screen.findByRole('heading', { name: 'Check your inbox' })).toBeInTheDocument();
    expect(register).toHaveBeenCalledTimes(1);
    expect(screen.getByRole('status')).toHaveTextContent(/if a new account can be registered/i);
    expect(screen.getByLabelText(/Email address/)).toHaveValue('returning@example.test');
    expect(screen.getByRole('link', { name: 'Sign in' })).toHaveAttribute('href', '/login');
    expect(screen.getByRole('link', { name: 'Forgot password' })).toHaveAttribute('href', '/forgot-password');
  });

  it.each(['/login', '/register'])('starts Google only when enabled on %s', async path => {
    mocks.status.mockResolvedValue({ enabled: true });
    mocks.start.mockResolvedValue(authorizationUrl);
    mount(path);
    const button = await screen.findByRole('button', { name: 'Sign in with Google' });
    expect(screen.getByRole('img', { name: 'Sign in with Google' })).toHaveAttribute('src', '/google-signin-light.png');
    fireEvent.click(button);
    await waitFor(() => expect(mocks.navigateGoogle).toHaveBeenCalledWith(authorizationUrl));
    expect(mocks.start).toHaveBeenCalledTimes(1);
    expect(mocks.context.login).not.toHaveBeenCalled();
    expect(mocks.context.registerFarmer).not.toHaveBeenCalled();
  });

  it('retains the password sign-in alternative when Google start fails', async () => {
    mocks.status.mockResolvedValue({ enabled: true });
    mocks.start.mockRejectedValue(new Error('provider unavailable'));
    mount('/login');
    fireEvent.click(await screen.findByRole('button', { name: 'Sign in with Google' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/could not be started/);
    expect(screen.getByRole('button', { name: 'Sign in' })).toBeEnabled();
    expect(mocks.navigateGoogle).not.toHaveBeenCalled();
  });

  it.each(['farmer', 'buyer'] as const)('routes a restored %s session without trusting an URL role', async role => {
    mocks.context.user = signedIn(role);
    mount('/google-auth?status=success&role=admin');
    expect(await screen.findByText(role === 'farmer' ? 'Farmer workspace' : 'Buyer workspace')).toBeInTheDocument();
  });

  it('does not authorize a forged success callback without a real session', () => {
    mount();
    expect(screen.getByRole('alert')).toHaveTextContent(/No new session was confirmed/);
  });

  it('waits for the shared secure bootstrap on the success callback', () => {
    mocks.context.isLoading = true;
    mount();
    expect(screen.getByRole('status')).toHaveTextContent(/Checking your secure session/);
    expect(screen.queryByText('Farmer workspace')).not.toBeInTheDocument();
  });

  it('provides collision guidance without silently linking or requesting onboarding', () => {
    mount('/google-auth?status=collision');
    expect(screen.getByRole('link', { name: 'Sign in with password' })).toHaveAttribute('href', '/login');
    expect(screen.getByRole('link', { name: /Forgot your password/ })).toHaveAttribute('href', '/forgot-password');
    expect(mocks.onboarding).not.toHaveBeenCalled();
    expect(mocks.link).not.toHaveBeenCalled();
  });

  it.each(['farmer', 'buyer'] as const)('requires explicit %s onboarding role and never submits a new email/password', async role => {
    mocks.onboarding.mockResolvedValue({ display_name: 'Google User', email: 'verified@example.test' });
    mocks.complete.mockResolvedValue({ role, token_type: 'bearer', access_token: 'in-memory-only' });
    mount('/google-auth?status=onboarding');
    expect(await screen.findByText('verified@example.test')).toBeInTheDocument();
    expect(screen.queryByLabelText(/Password|Email address/)).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Create account' })).toBeDisabled();
    fireEvent.change(screen.getByLabelText(/I am joining as/), { target: { value: role } });
    if (role === 'farmer') {
      fireEvent.change(screen.getByLabelText(/District/), { target: { value: 'Pune' } });
    } else {
      fireEvent.change(screen.getByLabelText(/Organization/), { target: { value: 'Cooperative' } });
    }
    fireEvent.click(screen.getByRole('button', { name: 'Create account' }));
    expect(await screen.findByText(role === 'farmer' ? 'Farmer workspace' : 'Buyer workspace')).toBeInTheDocument();
    expect(mocks.complete).toHaveBeenCalledWith({ role, display_name: 'Google User', phone: undefined,
      ...(role === 'farmer' ? { district: 'Pune', state: undefined } : { organization: 'Cooperative' }) });
    expect(mocks.context.refreshUser).toHaveBeenCalledTimes(1);
  });

  it('rejects onboarding when the protected flow is absent', async () => {
    mocks.onboarding.mockRejectedValue(new Error('missing flow cookie'));
    mount('/google-auth?status=onboarding');
    expect(await screen.findByRole('alert')).toHaveTextContent(/no longer available/);
    expect(mocks.complete).not.toHaveBeenCalled();
  });

  it('requires current password to start linking within account security', async () => {
    mocks.context.user = signedIn('farmer');
    mocks.status.mockResolvedValue({ enabled: true, linked: false, has_password: true });
    mocks.link.mockResolvedValue(authorizationUrl);
    mount('/profile');
    const button = await screen.findByRole('button', { name: 'Link Google account' });
    expect(button).toBeDisabled();
    fireEvent.change(screen.getByLabelText('Current password for Google linking'), { target: { value: 'existing-password' } });
    fireEvent.click(button);
    await waitFor(() => expect(mocks.link).toHaveBeenCalledWith('existing-password'));
    await waitFor(() => expect(mocks.navigateGoogle).toHaveBeenCalledWith(authorizationUrl));
  });

  it('does not present a password-change form to a Google-only account', async () => {
    mocks.context.user = signedIn('buyer');
    mocks.status.mockResolvedValue({ enabled: true, linked: true, has_password: false });
    mount('/profile');
    expect(await screen.findByText(/has no KrishiNect password/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Change password' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Link Google account' })).not.toBeInTheDocument();
  });

  it('never presents Google linking to an administrator', async () => {
    mocks.context.user = signedIn('admin');
    mount('/profile');
    await waitFor(() => expect(mocks.sessions).toHaveBeenCalled());
    expect(mocks.status).not.toHaveBeenCalled();
    expect(screen.queryByRole('button', { name: 'Link Google account' })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Change password' })).toBeInTheDocument();
  });

  it('requires explicit confirmation before signing out all devices', async () => {
    mocks.context.user = signedIn('farmer');
    mocks.context.logoutAll.mockResolvedValue(undefined);
    mount('/profile');
    fireEvent.click(screen.getByRole('button', { name: 'Sign out all devices' }));
    const dialog = screen.getByRole('dialog', { name: 'Sign out all devices?' });
    expect(mocks.context.logoutAll).not.toHaveBeenCalled();
    fireEvent.click(within(dialog).getByRole('button', { name: 'Cancel' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(mocks.context.logoutAll).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Sign out all devices' }));
    fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Sign out all devices' }));
    await waitFor(() => expect(mocks.context.logoutAll).toHaveBeenCalledOnce());
  });

  it('distinguishes a failed session read from an empty session list', async () => {
    mocks.context.user = signedIn('farmer');
    mocks.sessions.mockRejectedValueOnce(new Error('unavailable')).mockResolvedValueOnce([]);
    mount('/profile');
    expect(await screen.findByText(/Session information is unavailable/)).toBeInTheDocument();
    expect(screen.queryByText('No active sessions found.')).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Retry sessions' }));
    expect(await screen.findByText('No active sessions found.')).toBeInTheDocument();
  });

  it('only confirms linking when the backend account status confirms it', async () => {
    mocks.context.user = signedIn('farmer');
    mocks.status.mockResolvedValue({ enabled: true, linked: true, has_password: true });
    mount('/google-auth?status=linked');
    expect(await screen.findByText('Google sign-in is linked to your account.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open account settings' })).toHaveAttribute('href', '/profile');
  });

  it('only accepts the exact Google HTTPS authorization endpoint', () => {
    expect(googleAuthorizationUrl(authorizationUrl)).toBe(authorizationUrl);
    for (const url of ['http://accounts.google.com/o/oauth2/v2/auth', 'https://accounts.google.com.evil.test/o/oauth2/v2/auth', 'https://evil.test', 'https://accounts.google.com/other', 'javascript:alert(1)']) {
      expect(() => googleAuthorizationUrl(url)).toThrow();
    }
  });
});
