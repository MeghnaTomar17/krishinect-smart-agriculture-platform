/**
 * KrishiNect - layouts/DashboardLayout.tsx
 *
 * Purpose: Dashboard shell with nav
 * Responsibilities: Layout wrapper
 * Future Dependencies: react-router
 * TODO: Add navigation
 */


import React from 'react';
import { Outlet } from 'react-router-dom';

export default function DashboardLayout(): React.ReactElement {
  return (
    <div className="layout-dashboardlayout">
      <header>KrishiNect</header>
      <main><Outlet /></main>
    </div>
  );
}
