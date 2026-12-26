import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { authService, type AuthSession } from '../../services/authService';
import { getErrorMessage } from '../../services/api';

export default function AccountSecurity(): React.ReactElement {
  const navigate = useNavigate();
  const { user, logoutAll, refreshUser } = useAuth();
  const [sessions, setSessions] = useState<AuthSession[]>([]);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmation, setConfirmation] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const loadSessions = useCallback(async () => {
    try {
      setSessions(await authService.listSessions());
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void loadSessions(); }, [loadSessions]);

  const changePassword = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError('');
    setMessage('');
    if (newPassword !== confirmation) { setError('The passwords do not match.'); return; }
    setSubmitting(true);
    try {
      await authService.changePassword(currentPassword, newPassword);
      setCurrentPassword('');
      setNewPassword('');
      setConfirmation('');
      setMessage('Password changed. Other sessions have been signed out.');
      await refreshUser();
      await loadSessions();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const resendVerification = async () => {
    setError('');
    setMessage('');
    setSubmitting(true);
    try {
      await authService.requestEmailVerificationFor(user?.email ?? '');
      setMessage('If verification is needed, instructions will be sent.');
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const revoke = async (session: AuthSession) => {
    setError('');
    try {
      await authService.revokeSession(session.id);
      if (session.is_current) {
        authService.clearToken();
        window.dispatchEvent(new Event('krishinect:session-expired'));
        navigate('/login', { replace: true });
        return;
      }
      await loadSessions();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const endEverywhere = async () => {
    setError('');
    try {
      await logoutAll();
      navigate('/login', { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <section className="profile-security" aria-labelledby="account-security-heading">
      <h2 id="account-security-heading">Account security</h2>
      {error && <div className="form-error" role="alert">{error}</div>}
      {message && <div className="form-success" role="status">{message}</div>}

      <div className="security-email-status">
        <p>Email verification: <strong>{user?.email_verified_at ? 'Verified' : 'Pending'}</strong></p>
        {!user?.email_verified_at && <button type="button" disabled={submitting} onClick={() => void resendVerification()}>Resend verification email</button>}
      </div>

      <form className="profile-form" onSubmit={changePassword} aria-busy={submitting}>
        <h3>Change password</h3>
        <label>Current password<input type="password" value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} autoComplete="current-password" minLength={8} required /></label>
        <label>New password<input type="password" value={newPassword} onChange={(event) => setNewPassword(event.target.value)} autoComplete="new-password" minLength={12} maxLength={72} required /></label>
        <label>Confirm new password<input type="password" value={confirmation} onChange={(event) => setConfirmation(event.target.value)} autoComplete="new-password" minLength={12} maxLength={72} required /></label>
        <p className="meta-text">Use at least 12 characters, up to 72 UTF-8 bytes.</p>
        <button type="submit" disabled={submitting}>{submitting ? 'Updating...' : 'Change password'}</button>
      </form>

      <div className="auth-session-list">
        <h3>Active sessions</h3>
        {loading ? <p>Loading sessions...</p> : sessions.length === 0 ? <p>No active sessions found.</p> : (
          <ul>{sessions.map((session) => (
            <li key={session.id}>
              <span>{session.is_current ? 'This device' : 'Other device'} · last active {new Date(session.last_used_at).toLocaleString()}</span>
              <button type="button" onClick={() => void revoke(session)}>{session.is_current ? 'Sign out' : 'Revoke'}</button>
            </li>
          ))}</ul>
        )}
        <button type="button" disabled={submitting} onClick={() => void endEverywhere()}>Sign out all devices</button>
      </div>
    </section>
  );
}
