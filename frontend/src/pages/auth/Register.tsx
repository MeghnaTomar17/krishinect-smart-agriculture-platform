import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { getErrorMessage } from '../../services/api';
import type { UserRole } from '../../types/user';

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

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const registeredRole =
        role === 'farmer'
          ? await registerFarmer({
              email,
              password,
              display_name: displayName,
              phone: phone || undefined,
              district: district || undefined,
              state: state || undefined,
            })
          : await registerBuyer({
              email,
              password,
              display_name: displayName,
              phone: phone || undefined,
              organization: organization || undefined,
            });
      navigate(registeredRole === 'farmer' ? '/farmer' : '/buyer', { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <h1>Create account</h1>
      <p className="auth-subtitle">Join KrishiNect as a farmer or buyer</p>
      <form className="auth-form" onSubmit={handleSubmit}>
        {error && <div className="form-error">{error}</div>}
        <label>
          I am a
          <select value={role} onChange={(e) => setRole(e.target.value as UserRole)}>
            <option value="farmer">Farmer</option>
            <option value="buyer">Buyer</option>
          </select>
        </label>
        <label>
          Display name
          <input
            type="text"
            value={displayName}
            onChange={(e) => setDisplayName(e.target.value)}
            required
          />
        </label>
        <label>
          Email
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoComplete="email"
          />
        </label>
        <label>
          Password
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={8}
            autoComplete="new-password"
          />
        </label>
        <label>
          Phone (optional)
          <input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} />
        </label>
        {role === 'farmer' ? (
          <>
            <label>
              District (optional)
              <input type="text" value={district} onChange={(e) => setDistrict(e.target.value)} />
            </label>
            <label>
              State (optional)
              <input type="text" value={state} onChange={(e) => setState(e.target.value)} />
            </label>
          </>
        ) : (
          <label>
            Organization (optional)
            <input
              type="text"
              value={organization}
              onChange={(e) => setOrganization(e.target.value)}
            />
          </label>
        )}
        <button type="submit" disabled={submitting}>
          {submitting ? 'Creating account...' : 'Create account'}
        </button>
      </form>
      <p className="auth-footer">
        Already have an account? <Link to="/login">Sign in</Link>
      </p>
    </div>
  );
}
