import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import AuthLayout from '../layouts/AuthLayout';
import DashboardLayout from '../layouts/DashboardLayout';
import Login from '../pages/auth/Login';
import Register from '../pages/auth/Register';
import Analytics from '../pages/analytics/Analytics';
import BuyerDashboard from '../pages/dashboard/BuyerDashboard';
import FarmerDashboard from '../pages/dashboard/FarmerDashboard';
import MandiPrices from '../pages/mandi/MandiPrices';
import FarmMap from '../pages/maps/FarmMap';
import Chat from '../pages/messages/Chat';
import CropDetails from '../pages/marketplace/CropDetails';
import CropListings from '../pages/marketplace/CropListings';
import CreateListing from '../pages/marketplace/CreateListing';
import MyListings from '../pages/marketplace/MyListings';
import Profile from '../pages/profile/Profile';
import CropRecommendation from '../pages/recommendation/CropRecommendation';
import FertilizerRecommendation from '../pages/recommendation/FertilizerRecommendation';
import { ProtectedRoute } from './ProtectedRoutes';

function HomeRedirect(): React.ReactElement {
  const { isAuthenticated, isLoading, user } = useAuth();
  if (isLoading) return <div className="page-loading">Loading...</div>;
  if (!isAuthenticated || !user) return <Navigate to="/login" replace />;
  return <Navigate to={user.role === 'farmer' ? '/farmer' : '/buyer'} replace />;
}

export default function AppRoutes(): React.ReactElement {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomeRedirect />} />
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
        </Route>
        <Route
          element={
            <ProtectedRoute>
              <DashboardLayout />
            </ProtectedRoute>
          }
        >
          <Route
            path="/farmer"
            element={
              <ProtectedRoute allowedRoles={['farmer']}>
                <FarmerDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/buyer"
            element={
              <ProtectedRoute allowedRoles={['buyer']}>
                <BuyerDashboard />
              </ProtectedRoute>
            }
          />
          <Route path="/marketplace" element={<CropListings />} />
          <Route
            path="/marketplace/mine"
            element={
              <ProtectedRoute allowedRoles={['farmer']}>
                <MyListings />
              </ProtectedRoute>
            }
          />
          <Route
            path="/marketplace/create"
            element={
              <ProtectedRoute allowedRoles={['farmer']}>
                <CreateListing />
              </ProtectedRoute>
            }
          />
          <Route path="/marketplace/:id" element={<CropDetails />} />
          <Route path="/mandi" element={<MandiPrices />} />
          <Route
            path="/crop-recommendation"
            element={
              <ProtectedRoute allowedRoles={['farmer']}>
                <CropRecommendation />
              </ProtectedRoute>
            }
          />
          <Route
            path="/fertilizer-recommendation"
            element={
              <ProtectedRoute allowedRoles={['farmer']}>
                <FertilizerRecommendation />
              </ProtectedRoute>
            }
          />
          <Route
            path="/maps"
            element={
              <ProtectedRoute allowedRoles={['farmer']}>
                <FarmMap />
              </ProtectedRoute>
            }
          />
          <Route path="/profile" element={<Profile />} />
          <Route path="/messages" element={<Chat />} />
          <Route path="/analytics" element={<Analytics />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
