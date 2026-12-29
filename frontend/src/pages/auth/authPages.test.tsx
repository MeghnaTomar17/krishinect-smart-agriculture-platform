import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const authMock = vi.hoisted(() => ({
  confirmEmailVerification: vi.fn(),
  resetPassword: vi.fn(),
  requestPasswordReset: vi.fn(),
  requestEmailVerificationFor: vi.fn(),
}));

vi.mock('../../services/authService', () => ({ authService: authMock }));

import ForgotPassword from './ForgotPassword';
import CheckEmail from './CheckEmail';
import ResetPassword from './ResetPassword';
import VerifyEmail from './VerifyEmail';

describe('authentication recovery screens', () => {
  beforeEach(() => vi.clearAllMocks());

  it.each([
    ['Sign in', '/login', 'Sign-in destination'],
    ['Forgot password', '/forgot-password', 'Recovery destination'],
  ])('offers %s after generic registration confirmation without exposing account existence', (label, path, destination) => {
    render(<MemoryRouter initialEntries={['/check-email?email=person%40example.test']}><Routes>
      <Route path="/check-email" element={<CheckEmail />} />
      <Route path="/login" element={<h1>Sign-in destination</h1>} />
      <Route path="/forgot-password" element={<h1>Recovery destination</h1>} />
    </Routes></MemoryRouter>);
    expect(screen.getByRole('status')).toHaveTextContent(/if a new account can be registered/i);
    expect(screen.getByRole('heading', { name: 'Already have an account?' })).toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    const link = screen.getByRole('link', { name: label });
    expect(link).toHaveAttribute('href', path);
    fireEvent.click(link);
    expect(screen.getByRole('heading', { name: destination })).toBeInTheDocument();
    expect(authMock.requestEmailVerificationFor).not.toHaveBeenCalled();
    expect(authMock.requestPasswordReset).not.toHaveBeenCalled();
  });

  it('retains contextual verification resend with a generic response and recovery links', async () => {
    authMock.requestEmailVerificationFor.mockResolvedValue(undefined);
    render(<MemoryRouter initialEntries={['/check-email?email=person%40example.test']}><CheckEmail /></MemoryRouter>);
    expect(screen.getByLabelText(/Email address/)).toHaveValue('person@example.test');
    fireEvent.click(screen.getByRole('button', { name: 'Resend verification link' }));
    await waitFor(() => expect(authMock.requestEmailVerificationFor).toHaveBeenCalledWith('person@example.test'));
    expect(await screen.findByRole('status')).toHaveTextContent(/if verification is needed/i);
    expect(screen.getByRole('link', { name: 'Sign in' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Forgot password' })).toBeInTheDocument();
  });

  it('shows an expired verification link state without calling the API', () => {
    render(<MemoryRouter initialEntries={['/verify-email']}><VerifyEmail /></MemoryRouter>);
    expect(screen.getByRole('alert')).toHaveTextContent(/missing or invalid/i);
    expect(screen.getByRole('button', { name: 'Verify email' })).toBeDisabled();
    expect(authMock.confirmEmailVerification).not.toHaveBeenCalled();
  });

  it('consumes a verification token from the URL fragment', async () => {
    authMock.confirmEmailVerification.mockResolvedValue(undefined);
    render(<MemoryRouter initialEntries={['/verify-email#token=one-time-token']}><VerifyEmail /></MemoryRouter>);
    fireEvent.click(screen.getByRole('button', { name: 'Verify email' }));
    await waitFor(() => expect(authMock.confirmEmailVerification).toHaveBeenCalledWith('one-time-token'));
    expect(await screen.findByRole('status')).toHaveTextContent(/email verified/i);
  });

  it('does not submit a reset when passwords do not match', async () => {
    render(<MemoryRouter initialEntries={['/reset-password#token=one-time-token']}><ResetPassword /></MemoryRouter>);
    fireEvent.change(screen.getByLabelText(/New password/), { target: { value: 'new-secure-pass-123' } });
    fireEvent.change(screen.getByLabelText(/Confirm password/), { target: { value: 'new-secure-pass-456' } });
    fireEvent.click(screen.getByRole('button', { name: 'Update password' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/passwords do not match/i);
    expect(authMock.resetPassword).not.toHaveBeenCalled();
  });

  it('shows the same generic forgot-password confirmation after submission', async () => {
    authMock.requestPasswordReset.mockResolvedValue(undefined);
    render(<MemoryRouter><ForgotPassword /></MemoryRouter>);
    fireEvent.change(screen.getByLabelText(/Email address/), { target: { value: 'person@example.test' } });
    fireEvent.click(screen.getByRole('button', { name: 'Send reset link' }));
    expect(await screen.findByRole('status')).toHaveTextContent(/if the account can receive email/i);
  });
});
