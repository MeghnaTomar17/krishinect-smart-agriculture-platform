import React, { lazy, Suspense } from 'react';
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
import GoogleAuth from '../pages/auth/GoogleAuth';
import BuyerDashboard from '../pages/dashboard/BuyerDashboard';
import FarmerDashboard from '../pages/dashboard/FarmerDashboard';
import Notifications from '../pages/notifications/Notifications';
import Profile from '../pages/profile/Profile';
import Landing from '../pages/Landing';
import PrivacyPolicy from '../pages/PrivacyPolicy';
import BrandLogo from '../components/common/BrandLogo';
import { RouteLoading } from '../components/common/States';
import { ProtectedRoute } from './ProtectedRoutes';
import { homePathFor } from './homePath';

// Keep login and navigation eager; fetch feature code only when its route renders.
const Analytics = lazy(() => import('../pages/analytics/Analytics'));
const MandiPrices = lazy(() => import('../pages/mandi/MandiPrices'));
const FarmMap = lazy(() => import('../pages/maps/FarmMap'));
const Chat = lazy(() => import('../pages/messages/Chat'));
const CropDetails = lazy(() => import('../pages/marketplace/CropDetails'));
const CropListings = lazy(() => import('../pages/marketplace/CropListings'));
const CreateListing = lazy(() => import('../pages/marketplace/CreateListing'));
const MyListings = lazy(() => import('../pages/marketplace/MyListings'));
const CropRecommendation = lazy(() => import('../pages/recommendation/CropRecommendation'));
const FertilizerRecommendation = lazy(() => import('../pages/recommendation/FertilizerRecommendation'));
const DiseaseDetection = lazy(() => import('../pages/recommendation/DiseaseDetection'));
const YieldPrediction = lazy(() => import('../pages/recommendation/YieldPrediction'));
const MoisturePrediction = lazy(() => import('../pages/recommendation/MoisturePrediction'));
const PriceForecasting = lazy(() => import('../pages/recommendation/PriceForecasting'));
const Weather = lazy(() => import('../pages/weather/Weather'));
const Admin = lazy(() => import('../pages/admin/Admin'));
const FieldDetail = lazy(() => import('../pages/farms/FieldDetail'));
const Farms = lazy(() => import('../pages/farms/Farms'));
const Inquiries = lazy(() => import('../pages/inquiries/Inquiries'));
const Knowledge = lazy(() => import('../pages/knowledge/Knowledge'));

function HomeRedirect(): React.ReactElement {
  const { isAuthenticated, isLoading, user } = useAuth();
  if (isLoading) return <RouteLoading />;
  if (!isAuthenticated || !user) return <Landing />;
  return <Navigate to={homePathFor(user.role)} replace />;
}

function NotFound(): React.ReactElement {
  const { user } = useAuth();
  return <main className="not-found-page"><section className="panel">
    <BrandLogo to="/" size="sm" />
    <h1>Page not found</h1><p>The address may have changed or the page may no longer be available.</p>
    <Link className="ui-button ui-button--primary" to={user ? homePathFor(user.role) : '/login'}>{user ? 'Back to your workspace' : 'Go to sign in'}</Link>
  </section></main>;
}

function MarketplaceLayout(): React.ReactElement {
  const { isAuthenticated, isLoading, user } = useAuth();
  if (isLoading) return <RouteLoading />;
  if (isAuthenticated && user) return <DashboardLayout />;
  return <><header className="terrain-public-market"><BrandLogo to="/" variant="dark"/><nav aria-label="Account"><Link to="/marketplace">Marketplace</Link><Link to="/login">Sign in</Link><Link to="/register">Register</Link></nav></header><main className="dashboard-main terrain-public-market-main"><Suspense fallback={<RouteLoading what="page" />}><Outlet /></Suspense></main></>;
}

export default function AppRoutes(): React.ReactElement {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomeRedirect />} />
        <Route path="/privacy" element={<PrivacyPolicy />} />
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/reset-password" element={<ResetPassword />} />
          <Route path="/check-email" element={<CheckEmail />} />
          <Route path="/verify-email" element={<VerifyEmail />} />
          <Route path="/google-auth" element={<GoogleAuth />} />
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
          <Route path="/disease-detection" element={<ProtectedRoute allowedRoles={['farmer']}><DiseaseDetection /></ProtectedRoute>} />
          <Route path="/yield-prediction" element={<ProtectedRoute allowedRoles={['farmer']}><YieldPrediction /></ProtectedRoute>} />
          <Route path="/irrigation-intelligence" element={<ProtectedRoute allowedRoles={['farmer']}><MoisturePrediction /></ProtectedRoute>} />
          <Route path="/price-forecasting" element={<ProtectedRoute allowedRoles={['farmer']}><PriceForecasting /></ProtectedRoute>} />
          <Route path="/farms" element={<ProtectedRoute allowedRoles={['farmer']}><Farms /></ProtectedRoute>} />
          <Route path="/fields/:fieldId" element={<ProtectedRoute allowedRoles={['farmer']}><FieldDetail /></ProtectedRoute>} />
          <Route path="/inquiries" element={<ProtectedRoute allowedRoles={['farmer', 'buyer']}><Inquiries /></ProtectedRoute>} />
          <Route path="/admin" element={<ProtectedRoute allowedRoles={['admin']}><Admin /></ProtectedRoute>} />
          <Route path="/knowledge" element={<Knowledge />} />
          <Route path="/knowledge/:sourceKey" element={<Knowledge />} />
          <Route path="/profile" element={<Profile />} />
          <Route path="/messages" element={<Chat />} />
          <Route path="/notifications" element={<Notifications />} />
          <Route path="/analytics" element={<ProtectedRoute allowedRoles={['farmer', 'buyer']}><Analytics /></ProtectedRoute>} />
          <Route path="/weather" element={<ProtectedRoute allowedRoles={['farmer']}><Weather /></ProtectedRoute>} />
        </Route>
        <Route path="*" element={<NotFound />} />
      </Routes>
    </BrowserRouter>
  );
}
