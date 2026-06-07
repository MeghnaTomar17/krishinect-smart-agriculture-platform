/**
 * KrishiNect - routes/AppRoutes.tsx
 *
 * Purpose: Application route tree
 * Responsibilities: Define all routes
 * Future Dependencies: pages, layouts
 * TODO: Lazy load pages
 */


import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import AuthLayout from '../layouts/AuthLayout';
import DashboardLayout from '../layouts/DashboardLayout';
import Login from '../pages/auth/Login';
import Register from '../pages/auth/Register';
import FarmerDashboard from '../pages/dashboard/FarmerDashboard';
import BuyerDashboard from '../pages/dashboard/BuyerDashboard';
import CropListings from '../pages/marketplace/CropListings';
import CropDetails from '../pages/marketplace/CropDetails';
import CreateListing from '../pages/marketplace/CreateListing';
import MandiPrices from '../pages/mandi/MandiPrices';
import FarmMap from '../pages/maps/FarmMap';
import Profile from '../pages/profile/Profile';
import Chat from '../pages/messages/Chat';
import Analytics from '../pages/analytics/Analytics';

export default function AppRoutes(): React.ReactElement {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
        </Route>
        <Route element={<DashboardLayout />}>
          <Route path="/farmer" element={<FarmerDashboard />} />
          <Route path="/buyer" element={<BuyerDashboard />} />
          <Route path="/marketplace" element={<CropListings />} />
          <Route path="/marketplace/:id" element={<CropDetails />} />
          <Route path="/marketplace/create" element={<CreateListing />} />
          <Route path="/mandi" element={<MandiPrices />} />
          <Route path="/maps" element={<FarmMap />} />
          <Route path="/profile" element={<Profile />} />
          <Route path="/messages" element={<Chat />} />
          <Route path="/analytics" element={<Analytics />} />
        </Route>
        <Route path="/" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
