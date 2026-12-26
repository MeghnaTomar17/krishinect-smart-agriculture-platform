import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../../components/common/Button';
import { FormField } from '../../components/forms/FormField';
import { authService } from '../../services/authService';
import { getErrorMessage } from '../../services/api';

export default function ForgotPassword(): React.ReactElement {
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError('');
    setMessage('');
    setSubmitting(true);
    try {
      await authService.requestPasswordReset(email);
      setMessage('If the account can receive email, password reset instructions will be sent.');
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <p className="eyebrow">ACCOUNT RECOVERY</p>
      <h1>Reset your password</h1>
      <p className="auth-subtitle">Enter the email associated with your account.</p>
      <form className="auth-form" onSubmit={submit} aria-busy={submitting}>
        {error && <div className="form-error" role="alert">{error}</div>}
        {message && <div className="form-success" role="status">{message}</div>}
        <FormField label="Email address" required>
          <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" />
        </FormField>
        <Button type="submit" isLoading={submitting} className="auth-submit">Send reset link</Button>
      </form>
      <p className="auth-footer"><Link to="/login">Back to sign in</Link></p>
    </div>
  );
}
