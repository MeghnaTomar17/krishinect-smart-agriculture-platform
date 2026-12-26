import React, { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Button } from '../../components/common/Button';
import { authService } from '../../services/authService';
import { getErrorMessage } from '../../services/api';

export default function VerifyEmail(): React.ReactElement {
  const location = useLocation();
  const token = new URLSearchParams(location.hash.slice(1)).get('token') ?? '';
  const [message, setMessage] = useState('');
  const [error, setError] = useState(token ? '' : 'This verification link is missing or invalid. Request a new link.');
  const [submitting, setSubmitting] = useState(false);

  const verify = async () => {
    if (!token) return;
    setError('');
    setSubmitting(true);
    try {
      await authService.confirmEmailVerification(token);
      setMessage('Email verified. You can now sign in.');
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <p className="eyebrow">VERIFY YOUR EMAIL</p>
      <h1>Confirm your email address</h1>
      {error && <div className="form-error" role="alert">{error}</div>}
      {message && <div className="form-success" role="status">{message}</div>}
      {!message && <Button type="button" disabled={!token} isLoading={submitting} className="auth-submit" onClick={() => void verify()}>Verify email</Button>}
      <p className="auth-footer"><Link to="/check-email">Request a new verification link</Link></p>
      <p className="auth-footer"><Link to="/login">Sign in</Link></p>
    </div>
  );
}
