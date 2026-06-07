/**
 * KrishiNect - App.tsx
 *
 * Purpose: Root component
 * Responsibilities: Compose providers and routes
 * Future Dependencies: AppRoutes
 * TODO: Wrap AuthProvider
 */


import React from 'react';
import AppRoutes from './routes/AppRoutes';

export default function App(): React.ReactElement {
  return <AppRoutes />;
}
