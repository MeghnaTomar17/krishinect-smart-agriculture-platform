import { useEffect, useState, type FormEvent } from 'react';
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom';
import { Button } from '../../components/common/Button';
import { FormField } from '../../components/forms/FormField';
import { useAuth } from '../../context/AuthContext';
import { homePathFor } from '../../routes/homePath';
import { authService, type GoogleOnboardingProfile } from '../../services/authService';
import { getErrorMessage } from '../../services/api';
import { useGoogleStatus } from './useGoogleStatus';
import './AuthGoogle.css';

function AuthMessage({ heading, children }: { heading: string; children: React.ReactNode }) {
  return <div className="auth-page google-auth-status"><h1>{heading}</h1>{children}</div>;
}

function GoogleOnboarding() {
  const navigate = useNavigate();
  const { refreshUser } = useAuth();
  const [profile, setProfile] = useState<GoogleOnboardingProfile | null>(null);
  const [role, setRole] = useState<'' | 'farmer' | 'buyer'>('');
  const [displayName, setDisplayName] = useState('');
  const [phone, setPhone] = useState('');
  const [district, setDistrict] = useState('');
  const [state, setState] = useState('');
  const [organization, setOrganization] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    void authService.googleOnboarding().then(result => {
      if (!active) return;
      setProfile(result);
      setDisplayName(result.display_name);
    }).catch(() => {
      if (active) setError('This Google sign-up request is no longer available. Please start again.');
    });
    return () => { active = false; };
  }, []);

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!profile || !role || !displayName.trim() || busy) return;
    setBusy(true);
    setError('');
    try {
      const result = await authService.completeGoogleOnboarding({ role, display_name: displayName.trim(), phone: phone.trim() || undefined,
        ...(role === 'farmer' ? { district: district.trim() || undefined, state: state.trim() || undefined } : { organization: organization.trim() || undefined }) });
      await refreshUser();
      navigate(homePathFor(result.role), { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (!profile) return <AuthMessage heading="Complete your Google sign-up">
    {error ? <><p className="form-error" role="alert">{error}</p><Link to="/login">Return to sign in</Link></> : <p role="status">Checking your Google sign-up…</p>}
  </AuthMessage>;

  return <div className="auth-page auth-page--register">
    <p className="eyebrow">GET STARTED</p>
    <h1>Complete your Google sign-up</h1>
    <p className="auth-subtitle">Choose your workspace and confirm your profile.</p>
    <form className="auth-form auth-form--register" onSubmit={submit} aria-busy={busy}>
      <p className="google-auth-email auth-form-wide">Google-verified email: <strong>{profile.email}</strong></p>
      {error && <p className="form-error auth-form-wide" role="alert">{error}</p>}
      <FormField label="I am joining as" required><select value={role} disabled={busy} onChange={event => setRole(event.target.value as typeof role)}><option value="" disabled>Choose a workspace</option><option value="farmer">Farmer</option><option value="buyer">Buyer</option></select></FormField>
      <FormField label="Your name" required><input value={displayName} disabled={busy} maxLength={255} autoComplete="name" onChange={event => setDisplayName(event.target.value)} /></FormField>
      <FormField label="Phone" hint="Optional"><input type="tel" value={phone} maxLength={32} disabled={busy} autoComplete="tel" onChange={event => setPhone(event.target.value)} /></FormField>
      {role === 'farmer' && <>
        <FormField label="District" hint="Optional"><input value={district} maxLength={128} disabled={busy} autoComplete="address-level2" onChange={event => setDistrict(event.target.value)} /></FormField>
        <FormField label="State" hint="Optional"><input value={state} maxLength={128} disabled={busy} autoComplete="address-level1" onChange={event => setState(event.target.value)} /></FormField>
      </>}
      {role === 'buyer' && <FormField label="Organization" hint="Optional"><input value={organization} maxLength={255} disabled={busy} autoComplete="organization" onChange={event => setOrganization(event.target.value)} /></FormField>}
      <Button type="submit" isLoading={busy} disabled={!role || !displayName.trim()} className="auth-submit auth-form-wide">{busy ? 'Creating your account…' : 'Create account'}</Button>
    </form>
    <p className="auth-footer"><Link to="/login">Cancel and return to sign in</Link></p>
  </div>;
}

export default function GoogleAuth() {
  const [params] = useSearchParams();
  const status = params.get('status');
  const { user, isLoading } = useAuth();
  const link = useGoogleStatus(status === 'linked' && !isLoading && !!user && user.role !== 'admin', user?.id);

  // Only the backend-issued session, recovered by the existing shared cookie bootstrap,
  // authorizes navigation. A status query parameter never becomes an access token or role.
  if (isLoading) return <AuthMessage heading="Connecting your workspace"><p role="status">Checking your secure session…</p></AuthMessage>;

  if (status === 'success' && user && user.role !== 'admin') return <Navigate to={homePathFor(user.role)} replace />;

  if (status === 'onboarding') return user ? <AuthMessage heading="An account is already signed in"><p>Sign out of the current workspace before creating another account.</p><Link to={homePathFor(user.role)}>Return to your workspace</Link></AuthMessage> : <GoogleOnboarding />;

  if (status === 'linked' && user && user.role !== 'admin') return <AuthMessage heading="Google sign-in connection">
    <p role="status">{link?.linked === true ? 'Google sign-in is linked to your account.' : 'Check the connection status in Account security.'}</p><Link className="button-link" to="/profile">Open account settings</Link>
  </AuthMessage>;

  if (status === 'collision') return <AuthMessage heading="Sign in to link your existing account"><p>Use your existing KrishiNect password to sign in, then link Google from Account security. If you forgot your password, use the recovery link.</p><Link className="button-link" to="/login">Sign in with password</Link><Link to="/forgot-password">Forgot your password?</Link></AuthMessage>;

  return <AuthMessage heading="Google sign-in could not be completed"><p role="alert">No new session was confirmed. Please try again or use password sign-in.</p><Link className="button-link" to="/login">Return to sign in</Link></AuthMessage>;
}
