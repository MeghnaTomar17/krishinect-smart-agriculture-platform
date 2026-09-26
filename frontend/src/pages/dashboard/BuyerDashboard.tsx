import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { authService, type BuyerProfile } from '../../services/authService';
import { messageService } from '../../services/messageService';
import { getErrorMessage } from '../../services/api';

export default function BuyerDashboard(): React.ReactElement {
  const [profile, setProfile] = useState<BuyerProfile | null>(null);
  const [unreadCount, setUnreadCount] = useState(0);
  const [error, setError] = useState('');

  useEffect(() => {
    const load = async () => {
      try {
        const [profileData, threads] = await Promise.all([
          authService.getBuyerProfile(),
          messageService.getThreads(),
        ]);
        setProfile(profileData);
        setUnreadCount(threads.reduce((sum, thread) => sum + thread.unread_count, 0));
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

      {unreadCount > 0 && (
        <div className="form-success">
          You have {unreadCount} unread message{unreadCount === 1 ? '' : 's'}.
        </div>
      )}

      <div className="action-row">
        <Link className="button-link" to="/marketplace">
          Browse crop listings
        </Link>
        <Link className="button-link secondary" to="/mandi">
          View mandi prices
        </Link>
        <Link className="button-link secondary" to="/messages">
          Messages
        </Link>
      </div>
    </div>
  );
}
