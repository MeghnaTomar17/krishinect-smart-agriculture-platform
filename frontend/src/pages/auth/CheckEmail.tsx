import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Button } from '../../components/common/Button';
import { FormField } from '../../components/forms/FormField';
import { authService } from '../../services/authService';
import { getErrorMessage } from '../../services/api';

export default function CheckEmail(): React.ReactElement {
  const [searchParams] = useSearchParams();
  const [email, setEmail] = useState(searchParams.get('email') ?? '');
  const [message, setMessage] = useState('Check your inbox for a verification link if an account can be registered for that address.');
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
      <form className="auth-form" onSubmit={resend} aria-busy={submitting}>
        {error && <div className="form-error" role="alert">{error}</div>}
        <FormField label="Email address" required>
          <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" />
        </FormField>
        <Button type="submit" isLoading={submitting} className="auth-submit">Send verification link</Button>
      </form>
      <p className="auth-footer"><Link to="/login">Back to sign in</Link></p>
    </div>
  );
}
