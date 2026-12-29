import React from 'react';
import { Link, Outlet } from 'react-router-dom';
import BrandLogo from '../components/common/BrandLogo';

export default function AuthLayout(): React.ReactElement {
  return (
    <div className="auth-experience">
      <aside className="auth-story" aria-labelledby="auth-story-title">
        <BrandLogo to="/" variant="dark" />
        <div className="auth-story-copy">
          <p className="auth-kicker"><span /> AGRICULTURE, CONNECTED</p>
          <h2 id="auth-story-title">A clearer path from field to market.</h2>
          <p>Bring your farm tools, crop guidance, and marketplace into one considered workspace.</p>
          <div className="auth-capabilities" aria-label="KrishiNect features">
            <span>Farm management</span><span>Market access</span><span>Crop guidance</span>
          </div>
        </div>
        <p className="auth-story-footnote">Tools for the people who grow our future.</p>
      </aside>
      <main className="auth-panel">
        <div className="auth-panel-mobile-brand">
          <BrandLogo to="/" variant="light" />
        </div>
        <Outlet />
        <p className="auth-privacy-note">Your account details are used to provide your KrishiNect workspace. <Link to="/privacy">Privacy policy</Link></p>
      </main>
    </div>
  );
}
