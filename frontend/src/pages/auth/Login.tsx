import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Button } from '../../components/common/Button';
import { FormField } from '../../components/forms/FormField';
import { useAuth } from '../../context/AuthContext';
import { getErrorMessage } from '../../services/api';
import { homePathFor } from '../../routes/homePath';
import GoogleContinue from './GoogleContinue';
import './AuthGoogle.css';

export default function Login(): React.ReactElement {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [googleBusy, setGoogleBusy] = useState(false);

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (googleBusy || submitting) return;
    setError('');
    setSubmitting(true);
    try {
      const role = await login(email, password);
      navigate(homePathFor(role), { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <p className="eyebrow">WELCOME BACK</p>
      <h1>Sign in to your workspace</h1>
      <p className="auth-subtitle">Pick up where your work in the field left off.</p>
      <form className="auth-form" onSubmit={handleSubmit} aria-busy={submitting}>
        {error && <div className="form-error" role="alert">{error}{error === 'Incorrect email or password' && <> <Link to="/check-email">If you still need to verify your email, request another link.</Link></>}</div>}
        <FormField label="Email address" required>
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
            autoComplete="email"
            placeholder="you@example.com"
          />
        </FormField>
        <div className="auth-password-control">
          <FormField label="Password" required>
            <input
              id="login-password"
              type={showPassword ? 'text' : 'password'}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
              minLength={8}
              autoComplete="current-password"
              placeholder="Enter your password"
            />
          </FormField>
          <button type="button" className="password-visibility" aria-controls="login-password" aria-label={showPassword ? 'Hide password' : 'Show password'} onClick={() => setShowPassword(value => !value)}>{showPassword ? 'Hide' : 'Show'}</button>
        </div>
        <Link className="auth-forgot-link" to="/forgot-password">Forgot your password?</Link>
        <Button type="submit" isLoading={submitting} disabled={googleBusy} className="auth-submit">
          {submitting ? 'Signing in' : 'Sign in'}
        </Button>
      </form>
      <GoogleContinue disabled={submitting} onBusyChange={setGoogleBusy} />
      <p className="auth-footer">New to KrishiNect? <Link to="/register">Create an account</Link></p>
    </div>
  );
}
