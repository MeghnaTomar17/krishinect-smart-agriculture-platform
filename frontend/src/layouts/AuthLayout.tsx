/**
 * KrishiNect - layouts/AuthLayout.tsx
 *
 * Purpose: Auth pages layout
 * Responsibilities: Layout wrapper
 * Future Dependencies: react-router
 * TODO: Add navigation
 */


import React from 'react';
import { Outlet } from 'react-router-dom';

export default function AuthLayout(): React.ReactElement {
  return (
    <div className="layout-authlayout">
      <header>KrishiNect</header>
      <main><Outlet /></main>
    </div>
  );
}
