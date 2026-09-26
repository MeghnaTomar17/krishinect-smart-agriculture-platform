import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { authService, type FarmerProfile } from '../../services/authService';
import { cropService } from '../../services/cropService';
import { messageService } from '../../services/messageService';
import { getErrorMessage } from '../../services/api';
import type { ListingAnalytics } from '../../types/marketplace';

export default function FarmerDashboard(): React.ReactElement {
  const [profile, setProfile] = useState<FarmerProfile | null>(null);
  const [analytics, setAnalytics] = useState<ListingAnalytics | null>(null);
  const [unreadCount, setUnreadCount] = useState(0);
  const [error, setError] = useState('');

  useEffect(() => {
    const load = async () => {
      try {
        const [profileData, analyticsData, threads] = await Promise.all([
          authService.getFarmerProfile(),
          cropService.getAnalytics(),
          messageService.getThreads(),
        ]);
        setProfile(profileData);
        setAnalytics(analyticsData);
        setUnreadCount(threads.reduce((sum, thread) => sum + thread.unread_count, 0));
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

      {unreadCount > 0 && (
        <div className="form-success">
          You have {unreadCount} unread message{unreadCount === 1 ? '' : 's'}.
        </div>
      )}

      <div className="stats-grid">
        <div className="stat-card">
          <span className="stat-label">Total listings</span>
          <strong>{analytics?.total_listings ?? 0}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Active listings</span>
          <strong>{analytics?.active_listings ?? 0}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Draft listings</span>
          <strong>{analytics?.draft_listings ?? 0}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Sold listings</span>
          <strong>{analytics?.sold_listings ?? 0}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Total quantity listed</span>
          <strong>{analytics?.total_quantity_listed ?? '0'}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Average price</span>
          <strong>{analytics?.average_price ? `₹${analytics.average_price}` : '—'}</strong>
        </div>
      </div>

      <div className="action-row">
        <Link className="button-link" to="/marketplace/create">
          Create listing
        </Link>
        <Link className="button-link secondary" to="/marketplace/mine">
          Manage listings
        </Link>
        <Link className="button-link secondary" to="/maps">
          Farm map
        </Link>
        <Link className="button-link secondary" to="/mandi">
          View mandi prices
        </Link>
        <Link className="button-link secondary" to="/crop-recommendation">
          Crop recommendation
        </Link>
        <Link className="button-link secondary" to="/fertilizer-recommendation">
          Fertilizer recommendation
        </Link>
        <Link className="button-link secondary" to="/messages">
          Messages
        </Link>
      </div>
    </div>
  );
}
