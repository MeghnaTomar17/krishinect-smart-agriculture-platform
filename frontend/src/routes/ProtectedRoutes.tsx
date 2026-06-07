/**
 * KrishiNect - routes/ProtectedRoutes.tsx
 *
 * Purpose: Auth guard wrapper
 * Responsibilities: Redirect unauthenticated users
 * Future Dependencies: AuthContext
 * TODO: Check JWT
 */


import React from 'react';
import { Navigate } from 'react-router-dom';

export function ProtectedRoute({ children }: React.PropsWithChildren): React.ReactElement {
  const isAuthenticated = false; // TODO: read from AuthContext
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
}
