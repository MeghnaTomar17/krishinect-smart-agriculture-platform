import { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { authService } from '../../services/authService';
import { navigateToGoogle } from './googleNavigation';
import { useGoogleStatus } from './useGoogleStatus';
import './AuthGoogle.css';

export default function GoogleContinue({ disabled, onBusyChange }: { disabled: boolean; onBusyChange: (busy: boolean) => void }) {
  const { isLoading, user } = useAuth();
  const status = useGoogleStatus(!isLoading, user?.id);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  if (status?.enabled !== true) return null;

  const start = async () => {
    setBusy(true);
    onBusyChange(true);
    setError('');
    try {
      navigateToGoogle(await authService.startGoogle());
    } catch {
      setError('Google sign-in could not be started. Please try again, or sign in with your password.');
      setBusy(false);
      onBusyChange(false);
    }
  };

  return <div className="google-continue">
    <div className="google-auth-divider"><span>or</span></div>
    <button type="button" className="google-auth-button" disabled={disabled || busy} aria-busy={busy} onClick={() => void start()}>
      <img src={`${import.meta.env.BASE_URL}google-signin-light.png`} alt="Sign in with Google" width={180} height={40} />
    </button>
    {busy && <p className="google-auth-progress" role="status">Opening Google…</p>}
    {error && <p className="form-error" role="alert">{error}</p>}
  </div>;
}
