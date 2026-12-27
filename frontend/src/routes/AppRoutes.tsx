import React from 'react';
import { BrowserRouter, Link, Navigate, Outlet, Route, Routes } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import AuthLayout from '../layouts/AuthLayout';
import DashboardLayout from '../layouts/DashboardLayout';
import Login from '../pages/auth/Login';
import Register from '../pages/auth/Register';
import ForgotPassword from '../pages/auth/ForgotPassword';
import ResetPassword from '../pages/auth/ResetPassword';
import CheckEmail from '../pages/auth/CheckEmail';
import VerifyEmail from '../pages/auth/VerifyEmail';
import Analytics from '../pages/analytics/Analytics';
import BuyerDashboard from '../pages/dashboard/BuyerDashboard';
import FarmerDashboard from '../pages/dashboard/FarmerDashboard';
import MandiPrices from '../pages/mandi/MandiPrices';
import FarmMap from '../pages/maps/FarmMap';
import Chat from '../pages/messages/Chat';
import Notifications from '../pages/notifications/Notifications';
import CropDetails from '../pages/marketplace/CropDetails';
import CropListings from '../pages/marketplace/CropListings';
import CreateListing from '../pages/marketplace/CreateListing';
import MyListings from '../pages/marketplace/MyListings';
import Profile from '../pages/profile/Profile';
import CropRecommendation from '../pages/recommendation/CropRecommendation';
import FertilizerRecommendation from '../pages/recommendation/FertilizerRecommendation';
import Weather from '../pages/weather/Weather';
import { ProtectedRoute } from './ProtectedRoutes';
import { homePathFor } from './homePath';
import Admin from '../pages/admin/Admin';
import FieldDetail from '../pages/farms/FieldDetail';
import Farms from '../pages/farms/Farms';
import Inquiries from '../pages/inquiries/Inquiries';
import Knowledge from '../pages/knowledge/Knowledge';

function HomeRedirect(): React.ReactElement {
  const { isAuthenticated, isLoading, user } = useAuth();
  if (isLoading) return <div className="page-loading">Loading...</div>;
  if (!isAuthenticated || !user) return <Navigate to="/login" replace />;
  return <Navigate to={homePathFor(user.role)} replace />;
}

function MarketplaceLayout(): React.ReactElement {
  const { isAuthenticated, isLoading, user } = useAuth();
  if (isLoading) return <div className="page-loading">Loading...</div>;
  if (isAuthenticated && user) return <DashboardLayout />;
  return <><header className="app-topbar"><Link to="/marketplace">KrishiNect marketplace</Link><nav aria-label="Account"><Link to="/login">Sign in</Link> | <Link to="/register">Register</Link></nav></header><main className="dashboard-main"><Outlet /></main></>;
}

export default function AppRoutes(): React.ReactElement {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomeRedirect />} />
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/reset-password" element={<ResetPassword />} />
          <Route path="/check-email" element={<CheckEmail />} />
          <Route path="/verify-email" element={<VerifyEmail />} />
        </Route>
        <Route element={<MarketplaceLayout />}>
          <Route path="/marketplace" element={<CropListings />} />
          <Route path="/marketplace/:id" element={<CropDetails />} />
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
          <Route
            path="/marketplace/:id/edit"
            element={
              <ProtectedRoute allowedRoles={['farmer']}>
                <CreateListing />
              </ProtectedRoute>
            }
          />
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
          <Route path="/farms" element={<ProtectedRoute allowedRoles={['farmer']}><Farms /></ProtectedRoute>} />
          <Route path="/fields/:fieldId" element={<ProtectedRoute allowedRoles={['farmer']}><FieldDetail /></ProtectedRoute>} />
          <Route path="/inquiries" element={<ProtectedRoute allowedRoles={['farmer', 'buyer']}><Inquiries /></ProtectedRoute>} />
          <Route path="/admin" element={<ProtectedRoute allowedRoles={['admin']}><Admin /></ProtectedRoute>} />
          <Route path="/knowledge" element={<Knowledge />} />
          <Route path="/profile" element={<Profile />} />
          <Route path="/messages" element={<Chat />} />
          <Route path="/notifications" element={<Notifications />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/weather" element={<ProtectedRoute allowedRoles={['farmer']}><Weather /></ProtectedRoute>} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
