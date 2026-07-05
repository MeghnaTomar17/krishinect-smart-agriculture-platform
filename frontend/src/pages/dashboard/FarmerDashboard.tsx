import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { authService, type FarmerProfile, type FarmerStats } from '../../services/authService';
import { getErrorMessage } from '../../services/api';

export default function FarmerDashboard(): React.ReactElement {
  const [profile, setProfile] = useState<FarmerProfile | null>(null);
  const [stats, setStats] = useState<FarmerStats | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    const load = async () => {
      try {
        const [profileData, statsData] = await Promise.all([
          authService.getFarmerProfile(),
          authService.getFarmerStats(),
        ]);
        setProfile(profileData);
        setStats(statsData);
      } catch (err) {
        setError(getErrorMessage(err));
      }
    };
    void load();
  }, []);

  return (
    <div className="page">
      <h1>Farmer Dashboard</h1>
      {error && <div className="form-error">{error}</div>}
      {profile && (
        <p className="page-subtitle">
          Welcome, {profile.display_name}
          {profile.state ? ` · ${profile.state}` : ''}
        </p>
      )}
      <div className="stats-grid">
        <div className="stat-card">
          <span className="stat-label">Total listings</span>
          <strong>{stats?.listings_count ?? 0}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Active listings</span>
          <strong>{stats?.active_listings_count ?? 0}</strong>
        </div>
      </div>
      <div className="action-row">
        <Link className="button-link" to="/marketplace/create">
          Create listing
        </Link>
        <Link className="button-link secondary" to="/mandi">
          View mandi prices
        </Link>
      </div>
    </div>
  );
}
