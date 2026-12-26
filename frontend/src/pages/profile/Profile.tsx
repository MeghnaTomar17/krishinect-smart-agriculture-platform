import React, { useEffect, useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { authService, type BuyerProfile, type FarmerProfile } from '../../services/authService';
import { getErrorMessage } from '../../services/api';
import AccountSecurity from './AccountSecurity';

export default function Profile(): React.ReactElement {
  const { user, refreshUser } = useAuth();
  const [profile, setProfile] = useState<FarmerProfile | BuyerProfile | null>(null);
  const [displayName, setDisplayName] = useState('');
  const [phone, setPhone] = useState('');
  const [district, setDistrict] = useState('');
  const [state, setState] = useState('');
  const [organization, setOrganization] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const loadProfile = async () => {
      if (!user) return;
      try {
        const data =
          user.role === 'farmer'
            ? await authService.getFarmerProfile()
            : await authService.getBuyerProfile();
        setProfile(data);
        setDisplayName(data.display_name);
        setPhone(data.phone ?? '');
        if (user.role === 'farmer') {
          const farmerProfile = data as FarmerProfile;
          setDistrict(farmerProfile.district ?? '');
          setState(farmerProfile.state ?? '');
        } else {
          const buyerProfile = data as BuyerProfile;
          setOrganization(buyerProfile.organization ?? '');
        }
      } catch (err) {
        setError(getErrorMessage(err));
      } finally {
        setLoading(false);
      }
    };
    void loadProfile();
  }, [user]);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!user) return;
    setError('');
    setMessage('');
    setSubmitting(true);
    try {
      const updated =
        user.role === 'farmer'
          ? await authService.updateFarmerProfile({
              display_name: displayName,
              phone: phone || null,
              district: district || null,
              state: state || null,
            })
          : await authService.updateBuyerProfile({
              display_name: displayName,
              phone: phone || null,
              organization: organization || null,
            });
      setProfile(updated);
      setMessage('Profile updated successfully.');
      await refreshUser();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="page-loading">Loading profile...</div>;
  }

  return (
    <div className="page">
      <h1>Profile</h1>
      <p className="page-subtitle">{user?.email}</p>
      <form className="profile-form" onSubmit={handleSubmit}>
        {error && <div className="form-error">{error}</div>}
        {message && <div className="form-success">{message}</div>}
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
          Phone
          <input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} />
        </label>
        {user?.role === 'farmer' ? (
          <>
            <label>
              District
              <input type="text" value={district} onChange={(e) => setDistrict(e.target.value)} />
            </label>
            <label>
              State
              <input type="text" value={state} onChange={(e) => setState(e.target.value)} />
            </label>
          </>
        ) : (
          <label>
            Organization
            <input
              type="text"
              value={organization}
              onChange={(e) => setOrganization(e.target.value)}
            />
          </label>
        )}
        <button type="submit" disabled={submitting}>
          {submitting ? 'Saving...' : 'Save changes'}
        </button>
      </form>
      {profile && (
        <p className="meta-text">Member since {new Date(profile.created_at).toLocaleDateString()}</p>
      )}
      <AccountSecurity />
    </div>
  );
}
