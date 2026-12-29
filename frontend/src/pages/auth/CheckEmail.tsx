import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Button } from '../../components/common/Button';
import { FormField } from '../../components/forms/FormField';
import { authService } from '../../services/authService';
import { getErrorMessage } from '../../services/api';
import './AuthGoogle.css';

export default function CheckEmail(): React.ReactElement {
  const [searchParams] = useSearchParams();
  const [email, setEmail] = useState(searchParams.get('email') ?? '');
  const [message, setMessage] = useState('If a new account can be registered for your email address, a verification link will be sent. Check your inbox and spam folder.');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const resend = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await authService.requestEmailVerificationFor(email);
      setMessage('If verification is needed, instructions will be sent.');
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <p className="eyebrow">VERIFY YOUR EMAIL</p>
      <h1>Check your inbox</h1>
      <p className="auth-subtitle" role="status">{message}</p>
      <section className="auth-recovery-options" aria-labelledby="existing-account-heading">
        <h2 id="existing-account-heading">Already have an account?</h2>
        <p>Sign in with your existing credentials, or reset your password if you cannot remember it.</p>
        <div className="auth-recovery-actions">
          <Link className="ui-button ui-button--primary" to="/login">Sign in</Link>
          <Link className="ui-button ui-button--secondary" to="/forgot-password">Forgot password</Link>
        </div>
      </section>
      <form className="auth-form" onSubmit={resend} aria-busy={submitting} aria-labelledby="resend-verification-heading">
        <div className="auth-resend-intro">
          <h2 id="resend-verification-heading">Still need to verify your email?</h2>
          <p>Request another link if you have not completed verification.</p>
        </div>
        {error && <div className="form-error" role="alert">{error}</div>}
        <FormField label="Email address" required>
          <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" />
        </FormField>
        <Button type="submit" isLoading={submitting} className="auth-submit">Resend verification link</Button>
      </form>
    </div>
  );
}
