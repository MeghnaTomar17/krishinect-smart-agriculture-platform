import React from 'react';
import { Link, Outlet } from 'react-router-dom';

export default function AuthLayout(): React.ReactElement {
  return (
    <div className="auth-experience">
      <aside className="auth-story" aria-labelledby="auth-story-title">
        <Link to="/login" className="brand-lockup auth-brand">
          <span className="brand-mark" aria-hidden="true"><span /></span>
          <span className="brand-wordmark">Krishi<span>Nect</span><small>GROW WITH CLARITY</small></span>
        </Link>
        <div className="auth-story-copy">
          <p className="auth-kicker"><span /> AGRICULTURE, CONNECTED</p>
          <h2 id="auth-story-title">A clearer path from field to market.</h2>
          <p>Bring your farm tools, crop guidance, and marketplace into one considered workspace.</p>
          <div className="auth-capabilities" aria-label="KrishiNect features">
            <span>Farm management</span><span>Market access</span><span>Crop guidance</span>
          </div>
        </div>
        <div className="auth-landscape" aria-hidden="true">
          <span className="landscape-sun" />
          <span className="landscape-hill landscape-hill--back" />
          <span className="landscape-hill landscape-hill--front" />
          <span className="landscape-row landscape-row--one" />
          <span className="landscape-row landscape-row--two" />
          <span className="landscape-row landscape-row--three" />
        </div>
        <p className="auth-story-footnote">Tools for the people who grow our future.</p>
      </aside>
      <main className="auth-panel">
        <div className="auth-panel-mobile-brand">
          <Link to="/login" className="brand-lockup">
            <span className="brand-mark" aria-hidden="true"><span /></span>
            <span className="brand-wordmark">Krishi<span>Nect</span><small>GROW WITH CLARITY</small></span>
          </Link>
        </div>
        <Outlet />
        <p className="auth-privacy-note">Your account details are used to provide your KrishiNect workspace.</p>
      </main>
    </div>
  );
}
