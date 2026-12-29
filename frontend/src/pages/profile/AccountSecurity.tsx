import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { authService, type AuthSession } from '../../services/authService';
import { getErrorMessage } from '../../services/api';
import { ConfirmDialog } from '../../components/common/ConfirmDialog';
import { useGoogleStatus } from '../auth/useGoogleStatus';
import { navigateToGoogle } from '../auth/googleNavigation';
import '../auth/AuthGoogle.css';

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
  const [sessionsFailed, setSessionsFailed] = useState(false);
  const [sessionAction, setSessionAction] = useState<AuthSession | 'all' | null>(null);
  const [sessionBusy, setSessionBusy] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [googlePassword, setGooglePassword] = useState('');
  const [linkBusy, setLinkBusy] = useState(false);
  const [linkError, setLinkError] = useState('');
  const google = useGoogleStatus(!!user && user.role !== 'admin', user?.id);

  const loadSessions = useCallback(async () => {
    setLoading(true);
    setSessionsFailed(false);
    try {
      setSessions(await authService.listSessions());
    } catch (err) {
      setSessionsFailed(true);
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

  const linkGoogle = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!user || user.role === 'admin' || !google?.enabled || google.linked || google.has_password !== true || linkBusy) return;
    setLinkBusy(true);
    setLinkError('');
    try {
      navigateToGoogle(await authService.startGoogleLink(googlePassword));
      setGooglePassword('');
    } catch {
      setGooglePassword('');
      setLinkError('Google linking could not be started. Confirm your current password and try again.');
      setLinkBusy(false);
    }
  };

  const revoke = async (session: AuthSession) => {
    setError('');
    setSessionBusy(true);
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
    } finally { setSessionBusy(false); }
  };

  const endEverywhere = async () => {
    setError('');
    setSessionBusy(true);
    try {
      await logoutAll();
      navigate('/login', { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally { setSessionBusy(false); }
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

      {google?.has_password === false ? <p className="meta-text">This account uses Google-managed sign-in and has no KrishiNect password.</p> : <form className="profile-form" onSubmit={changePassword} aria-busy={submitting}>
        <h3>Change password</h3>
        <label>Current password<input type="password" value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} autoComplete="current-password" minLength={8} required /></label>
        <label>New password<input type="password" value={newPassword} onChange={(event) => setNewPassword(event.target.value)} autoComplete="new-password" minLength={12} maxLength={72} required /></label>
        <label>Confirm new password<input type="password" value={confirmation} onChange={(event) => setConfirmation(event.target.value)} autoComplete="new-password" minLength={12} maxLength={72} required /></label>
        <p className="meta-text">Use at least 12 characters, up to 72 UTF-8 bytes.</p>
        <button type="submit" disabled={submitting}>{submitting ? 'Updating...' : 'Change password'}</button>
      </form>}

      {google?.enabled && user?.role !== 'admin' && (google.linked ? <p className="meta-text">Google sign-in: <strong>Linked</strong></p> : google.has_password === true ? <form className="profile-form google-link-form" onSubmit={linkGoogle} aria-busy={linkBusy}>
        <h3>Link Google sign-in</h3>
        <p className="meta-text">Confirm your current password, then approve the connection in Google. This does not change your role or replace your password.</p>
        {linkError && <div className="form-error" role="alert">{linkError}</div>}
        <label>Current password for Google linking<input type="password" required minLength={8} maxLength={128} autoComplete="current-password" disabled={linkBusy} value={googlePassword} onChange={event => setGooglePassword(event.target.value)} /></label>
        <button type="submit" disabled={linkBusy || !googlePassword}>{linkBusy ? 'Opening Google…' : 'Link Google account'}</button>
      </form> : null)}

      <div className="auth-session-list">
        <h3>Active sessions</h3>
        {loading ? <p role="status">Loading sessions...</p> : sessionsFailed ? <p>Session information is unavailable. <button type="button" className="text-button" onClick={() => { setError(''); void loadSessions(); }}>Retry sessions</button></p> : sessions.length === 0 ? <p>No active sessions found.</p> : (
          <ul>{sessions.map((session) => (
            <li key={session.id}>
              <span>{session.is_current ? 'This device' : 'Other device'} · last active {new Date(session.last_used_at).toLocaleString()}</span>
              <button type="button" disabled={sessionBusy || submitting} onClick={() => setSessionAction(session)}>{session.is_current ? 'Sign out' : 'Revoke'}</button>
            </li>
          ))}</ul>
        )}
        <button type="button" disabled={submitting || sessionBusy} onClick={() => setSessionAction('all')}>Sign out all devices</button>
      </div>
      {sessionAction && <ConfirmDialog title={sessionAction === 'all' ? 'Sign out all devices?' : sessionAction.is_current ? 'Sign out this device?' : 'Revoke this session?'} description={sessionAction === 'all' ? 'All active sessions, including this one, will end. You will need to sign in again.' : 'The selected session will end. This action does not delete account data.'} confirmLabel={sessionAction === 'all' ? 'Sign out all devices' : sessionAction.is_current ? 'Sign out' : 'Revoke session'} onCancel={() => setSessionAction(null)} onConfirm={() => { const selected = sessionAction; setSessionAction(null); if (selected === 'all') void endEverywhere(); else void revoke(selected); }} />}
    </section>
  );
}
