import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useUnreadMessages } from '../hooks/useUnreadMessages';
import { getErrorMessage } from '../services/api';
import { homePathFor } from '../routes/homePath';

type NavigationItem = {
  label: string;
  to: string;
  icon: 'home' | 'market' | 'prices' | 'map' | 'advice' | 'messages' | 'notifications' | 'profile' | 'weather' | 'analytics' | 'fields' | 'inquiries' | 'knowledge' | 'admin';
  end?: boolean;
};

const iconPaths: Record<NavigationItem['icon'], string> = {
  home: 'M3 10.8 12 3l9 7.8v9.7a.5.5 0 0 1-.5.5h-6v-6h-5v6h-6a.5.5 0 0 1-.5-.5z',
  market: 'M3 9h18l-1.5-5h-15zM5 9v11h14V9M9 20v-6h6v6',
  prices: 'M4 19V5m0 14h16M7 15l4-4 3 2 5-6',
  map: 'M9 18 3 21V6l6-3m0 15 6 3m-6-3V3m6 18 6-3V3l-6 3m0 15V6m0 0L9 3',
  advice: 'M12 21s8-4 8-11a4 4 0 0 0-8-1 4 4 0 0 0-8 1c0 7 8 11 8 11Zm0-8c1-2 2-3 4-4',
  messages: 'M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8z',
  notifications: 'M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9m-8 12a2 2 0 0 0 4 0',
  profile: 'M20 21a8 8 0 0 0-16 0m8-10a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z',
  weather: 'M20 15.5a4.5 4.5 0 0 0-4.4-4.5A6 6 0 1 0 5 17h11a4 4 0 0 0 4-1.5ZM8 21l1-2m4 2 1-2',
  analytics: 'M4 19V5m0 14h16M7 15l4-4 3 2 5-6',
  fields: 'M3 6h7v5H3zm11 0h7v5h-7zM3 14h7v5H3zm11 0h7v5h-7z',
  inquiries: 'M6 3h9l4 4v14H6zM15 3v4h4M9 12h7M9 16h7',
  knowledge: 'M4 5a3 3 0 0 1 3-2h13v16H7a3 3 0 0 0-3 2zm0 16V5',
  admin: 'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z',
};

function NavigationIcon({ name }: { name: NavigationItem['icon'] }): React.ReactElement {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
      <path d={iconPaths[name]} />
    </svg>
  );
}

export default function DashboardLayout(): React.ReactElement {
  const { user, logout } = useAuth();
  const { unreadCount, unreadNotificationCount } = useUnreadMessages();
  const navigate = useNavigate();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);
  const [logoutError, setLogoutError] = useState('');
  const menuToggleRef = useRef<HTMLButtonElement>(null);
  const sidebarRef = useRef<HTMLElement>(null);

  const closeMenu = useCallback(() => {
    setMenuOpen(false);
    if (window.matchMedia('(max-width: 800px)').matches) {
      window.requestAnimationFrame(() => menuToggleRef.current?.focus());
    }
  }, []);

  useEffect(() => setMenuOpen(false), [location.pathname]);

  useEffect(() => {
    if (!menuOpen) return undefined;
    // The open drawer scrolls on its own; the page behind it must not move.
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    sidebarRef.current?.querySelector('a')?.focus();
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') closeMenu();
    };
    window.addEventListener('keydown', closeOnEscape);
    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener('keydown', closeOnEscape);
    };
  }, [closeMenu, menuOpen]);

  const handleLogout = async () => {
    setLogoutError('');
    try {
      await logout();
      navigate('/login', { replace: true });
    } catch (error) {
      setLogoutError(getErrorMessage(error));
    }
  };

  const role = user?.role;
  const homePath = homePathFor(role);
  const farmerItems: NavigationItem[] = [
    { label: 'Farms & fields', to: '/farms', icon: 'fields' },
    { label: 'Field map', to: '/maps', icon: 'map' },
    { label: 'Weather', to: '/weather', icon: 'weather' },
    { label: 'Crop advice', to: '/crop-recommendation', icon: 'advice' },
    { label: 'Fertilizer advice', to: '/fertilizer-recommendation', icon: 'advice' },
    { label: 'My listings', to: '/marketplace/mine', icon: 'market' },
  ];
  const workspaceItems: NavigationItem[] = [
    { label: role === 'farmer' ? 'Farmer home' : 'Buyer home', to: homePath, icon: 'home', end: true },
    ...(role === 'farmer' ? farmerItems : []),
    { label: 'Marketplace', to: '/marketplace', icon: 'market', end: true },
    { label: 'Inquiries', to: '/inquiries', icon: 'inquiries' },
    { label: 'Mandi prices', to: '/mandi', icon: 'prices' },
    { label: 'Analytics', to: '/analytics', icon: 'analytics' },
  ];
  const adminItems: NavigationItem[] = [
    { label: 'Administration', to: '/admin', icon: 'admin', end: true },
    { label: 'Marketplace', to: '/marketplace', icon: 'market', end: true },
    { label: 'Mandi prices', to: '/mandi', icon: 'prices' },
  ];
  const items: NavigationItem[] = [
    ...(role === 'admin' ? adminItems : workspaceItems),
    { label: 'Knowledge', to: '/knowledge', icon: 'knowledge' },
    { label: 'Messages', to: '/messages', icon: 'messages' },
    { label: 'Notifications', to: '/notifications', icon: 'notifications' },
    { label: 'Profile', to: '/profile', icon: 'profile' },
  ];
  const workspaceName = role === 'admin' ? 'ADMIN WORKSPACE' : role === 'farmer' ? 'FARMER WORKSPACE' : 'BUYER WORKSPACE';

  const initials = user?.email.slice(0, 1).toUpperCase() ?? 'K';

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">Skip to main content</a>
      {menuOpen && <button type="button" className="sidebar-scrim" aria-label="Close navigation" onClick={closeMenu} />}
      <aside id="primary-navigation" ref={sidebarRef} className={`app-sidebar${menuOpen ? ' is-open' : ''}`} aria-label="Primary navigation">
        <Link to={homePath} className="brand-lockup" aria-label="KrishiNect home" onClick={closeMenu}>
          <span className="brand-mark" aria-hidden="true"><span /></span>
          <span className="brand-wordmark">Krishi<span>Nect</span><small>GROW WITH CLARITY</small></span>
        </Link>

        <div className="workspace-label">YOUR WORKSPACE</div>
        <nav className="sidebar-nav">
          {items.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              onClick={closeMenu}
              className={({ isActive }) => `sidebar-link${isActive ? ' is-active' : ''}`}
            >
              <NavigationIcon name={item.icon} />
              <span>{item.label}</span>
              {item.to === '/messages' && unreadCount > 0 && (
                <span className="sidebar-badge" aria-label={`${unreadCount} unread messages`}>{unreadCount > 99 ? '99+' : unreadCount}</span>
              )}
              {item.to === '/notifications' && unreadNotificationCount > 0 && (
                <span className="sidebar-badge" aria-label={`${unreadNotificationCount} unread notifications`}>{unreadNotificationCount > 99 ? '99+' : unreadNotificationCount}</span>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          {logoutError && <p className="form-error" role="alert">{logoutError}</p>}
          <div className="account-summary">
            <span className="account-avatar" aria-hidden="true">{initials}</span>
            <span className="account-copy"><strong>{user?.email ?? 'Account'}</strong><small>{user?.role ?? 'Member'}</small></span>
          </div>
          <button type="button" className="signout-button" onClick={handleLogout}>
            <span aria-hidden="true">↗</span> Sign out
          </button>
        </div>
      </aside>

      <div className="app-frame">
        <header className="app-topbar">
          <button
            type="button"
            className="menu-toggle"
            ref={menuToggleRef}
            aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-controls="primary-navigation"
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((open) => !open)}
          >
            <span /><span /><span />
          </button>
          <div className="topbar-context"><span className="context-dot" /> {workspaceName}</div>
          <div className="topbar-account"><span className="account-avatar small" aria-hidden="true">{initials}</span><span>{user?.email}</span></div>
        </header>
        <main id="main-content" className="dashboard-main" tabIndex={-1}>
          <Outlet />
        </main>
      </div>
    </div>
  );
}
