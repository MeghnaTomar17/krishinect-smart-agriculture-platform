import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const authMock = vi.hoisted(() => ({
  confirmEmailVerification: vi.fn(),
  resetPassword: vi.fn(),
  requestPasswordReset: vi.fn(),
}));

vi.mock('../../services/authService', () => ({ authService: authMock }));

import ForgotPassword from './ForgotPassword';
import ResetPassword from './ResetPassword';
import VerifyEmail from './VerifyEmail';

describe('authentication recovery screens', () => {
  beforeEach(() => vi.clearAllMocks());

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
