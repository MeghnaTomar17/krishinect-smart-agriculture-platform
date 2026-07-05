import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { authService, type BuyerProfile } from '../../services/authService';
import { getErrorMessage } from '../../services/api';

export default function BuyerDashboard(): React.ReactElement {
  const [profile, setProfile] = useState<BuyerProfile | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    const load = async () => {
      try {
        const profileData = await authService.getBuyerProfile();
        setProfile(profileData);
      } catch (err) {
        setError(getErrorMessage(err));
      }
    };
    void load();
  }, []);

  return (
    <div className="page">
      <h1>Buyer Dashboard</h1>
      {error && <div className="form-error">{error}</div>}
      {profile && (
        <p className="page-subtitle">
          Welcome, {profile.display_name}
          {profile.organization ? ` · ${profile.organization}` : ''}
        </p>
      )}
      <div className="action-row">
        <Link className="button-link" to="/marketplace">
          Browse crop listings
        </Link>
        <Link className="button-link secondary" to="/mandi">
          View mandi prices
        </Link>
      </div>
    </div>
  );
}
