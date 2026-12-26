import React, { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Button } from '../../components/common/Button';
import { FormField } from '../../components/forms/FormField';
import { authService } from '../../services/authService';
import { getErrorMessage } from '../../services/api';

export default function ResetPassword(): React.ReactElement {
  const location = useLocation();
  const token = new URLSearchParams(location.hash.slice(1)).get('token') ?? '';
  const [password, setPassword] = useState('');
  const [confirmation, setConfirmation] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError('');
    setMessage('');
    if (!token) { setError('This reset link is missing or invalid. Request a new link.'); return; }
    if (password !== confirmation) { setError('The passwords do not match.'); return; }
    setSubmitting(true);
    try {
      await authService.resetPassword(token, password);
      setMessage('Your password was changed. Sign in with your new password.');
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <p className="eyebrow">ACCOUNT RECOVERY</p>
      <h1>Choose a new password</h1>
      <form className="auth-form" onSubmit={submit} aria-busy={submitting}>
        {error && <div className="form-error" role="alert">{error}</div>}
        {message && <div className="form-success" role="status">{message}</div>}
        <FormField label="New password" hint="At least 12 characters; maximum 72 UTF-8 bytes." required>
          <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} minLength={12} maxLength={72} autoComplete="new-password" required />
        </FormField>
        <FormField label="Confirm password" required>
          <input type="password" value={confirmation} onChange={(event) => setConfirmation(event.target.value)} minLength={12} maxLength={72} autoComplete="new-password" required />
        </FormField>
        <Button type="submit" isLoading={submitting} className="auth-submit">Update password</Button>
      </form>
      <p className="auth-footer"><Link to="/login">Back to sign in</Link></p>
    </div>
  );
}
