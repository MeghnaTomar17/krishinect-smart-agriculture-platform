import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Button } from '../../components/common/Button';
import { FormField } from '../../components/forms/FormField';
import { useAuth } from '../../context/AuthContext';
import { getErrorMessage } from '../../services/api';
import type { UserRole } from '../../types/user';
import GoogleContinue from './GoogleContinue';

export default function Register(): React.ReactElement {
  const navigate = useNavigate();
  const { registerFarmer, registerBuyer } = useAuth();
  const [role, setRole] = useState<UserRole>('farmer');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [phone, setPhone] = useState('');
  const [district, setDistrict] = useState('');
  const [state, setState] = useState('');
  const [organization, setOrganization] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [googleBusy, setGoogleBusy] = useState(false);

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (googleBusy || submitting) return;
    setError('');
    setSubmitting(true);
    try {
      if (role === 'farmer') {
        await registerFarmer({
            email,
            password,
            display_name: displayName,
            phone: phone || undefined,
            district: district || undefined,
            state: state || undefined,
          });
      } else {
        await registerBuyer({
            email,
            password,
            display_name: displayName,
            phone: phone || undefined,
            organization: organization || undefined,
          });
      }
      navigate(`/check-email?email=${encodeURIComponent(email)}`, { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page auth-page--register">
      <p className="eyebrow">GET STARTED</p>
      <h1>Create your account</h1>
      <p className="auth-subtitle">Set up a workspace that fits the way you work.</p>
      <form className="auth-form auth-form--register" onSubmit={handleSubmit} aria-busy={submitting}>
        {error && <div className="form-error auth-form-wide" role="alert">{error}</div>}
        <FormField label="I am joining as" id="account-role" required>
          <select value={role} onChange={(event) => setRole(event.target.value as UserRole)}>
            <option value="farmer">Farmer</option>
            <option value="buyer">Buyer</option>
          </select>
        </FormField>
        <FormField label="Your name" id="display-name" required>
          <input type="text" value={displayName} onChange={(event) => setDisplayName(event.target.value)} required autoComplete="name" placeholder="Name shown in your workspace" />
        </FormField>
        <FormField label="Email address" id="register-email" required>
          <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" placeholder="you@example.com" />
        </FormField>
        <FormField label="Password" id="register-password" hint="Use at least 12 characters (up to 72 UTF-8 bytes)." required>
          <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} required minLength={12} maxLength={72} autoComplete="new-password" placeholder="Create a password" />
        </FormField>
        <FormField label="Phone" id="register-phone" hint="Optional">
          <input type="tel" value={phone} onChange={(event) => setPhone(event.target.value)} autoComplete="tel" placeholder="Add a contact number" />
        </FormField>
        {role === 'farmer' ? (
          <>
            <FormField label="District" id="register-district" hint="Optional">
              <input type="text" value={district} onChange={(event) => setDistrict(event.target.value)} autoComplete="address-level2" placeholder="Your district" />
            </FormField>
            <FormField label="State" id="register-state" hint="Optional">
              <input type="text" value={state} onChange={(event) => setState(event.target.value)} autoComplete="address-level1" placeholder="Your state" />
            </FormField>
          </>
        ) : (
          <FormField label="Organization" id="register-organization" hint="Optional">
            <input type="text" value={organization} onChange={(event) => setOrganization(event.target.value)} autoComplete="organization" placeholder="Your business or organization" />
          </FormField>
        )}
        <Button type="submit" isLoading={submitting} disabled={googleBusy} className="auth-submit auth-form-wide">
          {submitting ? 'Creating your account' : 'Create account'}
        </Button>
      </form>
      <GoogleContinue disabled={submitting} onBusyChange={setGoogleBusy} />
      <p className="auth-footer">Already have an account? <Link to="/login">Sign in</Link></p>
    </div>
  );
}
