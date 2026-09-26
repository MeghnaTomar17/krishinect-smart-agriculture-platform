import React from 'react';
import { Link, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useUnreadMessages } from '../hooks/useUnreadMessages';

export default function DashboardLayout(): React.ReactElement {
  const { user, logout } = useAuth();
  const { unreadCount } = useUnreadMessages();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login', { replace: true });
  };

  const homePath = user?.role === 'farmer' ? '/farmer' : '/buyer';

  return (
    <div className="layout-dashboard">
      <header className="dashboard-header">
        <Link to={homePath} className="brand">
          KrishiNect
        </Link>
        <nav className="dashboard-nav">
          {user?.role === 'farmer' && <Link to="/farmer">Dashboard</Link>}
          {user?.role === 'buyer' && <Link to="/buyer">Dashboard</Link>}
          <Link to="/marketplace">Marketplace</Link>
          {user?.role === 'farmer' && <Link to="/marketplace/mine">My Listings</Link>}
          <Link to="/mandi">Mandi Prices</Link>
          {user?.role === 'farmer' && <Link to="/crop-recommendation">Crop Recommendation</Link>}
          {user?.role === 'farmer' && <Link to="/fertilizer-recommendation">Fertilizer Recommendation</Link>}
          {user?.role === 'farmer' && <Link to="/maps">Farm Map</Link>}
          <Link to="/messages">
            Messages
            {unreadCount > 0 && <span className="nav-badge">{unreadCount}</span>}
          </Link>
          <Link to="/profile">Profile</Link>
        </nav>
        <div className="dashboard-user">
          <span>{user?.email}</span>
          <button type="button" onClick={handleLogout}>
            Logout
          </button>
        </div>
      </header>
      <main className="dashboard-main">
        <Outlet />
      </main>
    </div>
  );
}
