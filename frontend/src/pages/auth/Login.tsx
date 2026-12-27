import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Button } from '../../components/common/Button';
import { FormField } from '../../components/forms/FormField';
import { useAuth } from '../../context/AuthContext';
import { getErrorMessage } from '../../services/api';
import { homePathFor } from '../../routes/homePath';

export default function Login(): React.ReactElement {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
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
        {error && <div className="form-error" role="alert">{error}</div>}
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
        <FormField label="Password" required>
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
            minLength={8}
            autoComplete="current-password"
            placeholder="Enter your password"
          />
        </FormField>
        <Button type="submit" isLoading={submitting} className="auth-submit">
          {submitting ? 'Signing in' : 'Sign in'}
        </Button>
      </form>
      <p className="auth-footer"><Link to="/marketplace">Browse marketplace without signing in</Link></p>
      <p className="auth-footer"><Link to="/forgot-password">Forgot your password?</Link></p>
      <p className="auth-footer"><Link to="/check-email">Need an email verification link?</Link></p>
      <p className="auth-footer">New to KrishiNect? <Link to="/register">Create an account</Link></p>
    </div>
  );
}
