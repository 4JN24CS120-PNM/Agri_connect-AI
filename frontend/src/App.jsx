import React from 'react';
import { BrowserRouter, Routes, Route, Navigate, useParams } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { AssistantProvider } from './context/AssistantContext';
import { LanguageProvider } from './i18n';
import Layout from './components/layout/Layout';
import ProtectedRoute from './routes/ProtectedRoute';

// Public & Auth Pages
import Home from './pages/shared/Home';
import Login from './pages/auth/Login';
import Register from './pages/auth/Register';
import About from './pages/shared/About';

// Farmer Pages
import FarmerDashboard from './pages/farmer/FarmerDashboard';
import CreateListing from './pages/farmer/CreateListing';
import FarmerListings from './pages/farmer/FarmerListings';
import FarmerBids from './pages/farmer/FarmerBids';
import FarmerTransactions from './pages/farmer/FarmerTransactions';
import FarmerRewards from './pages/farmer/FarmerRewards';
import MarketIntelligence from './pages/farmer/MarketIntelligence';
import LiveCropPrices from './pages/market/LiveCropPrices';
import FarmerGroups from './pages/farmer/FarmerGroups';

// Buyer Pages
import BuyerDashboard from './pages/buyer/BuyerDashboard';
import Marketplace from './pages/marketplace/Marketplace';
import BuyerBids from './pages/buyer/BuyerBids';
import BuyerWallet from './pages/buyer/BuyerWallet';
import BuyerTransactions from './pages/buyer/BuyerTransactions';

// Transport & Storage Provider Dashboards & Hubs
import TransportDashboard from './pages/transport/TransportDashboard';
import StorageDashboard from './pages/storage/StorageDashboard';
import TransportMarketplace from './pages/transport/TransportMarketplace';
import StorageMarketplace from './pages/storage/StorageMarketplace';

// Role-Restricted Analytics Dashboards
import FarmerAnalytics from './pages/analytics/FarmerAnalytics';
import BuyerAnalytics from './pages/analytics/BuyerAnalytics';
import WarehouseAnalytics from './pages/analytics/WarehouseAnalytics';
import TransportAnalytics from './pages/analytics/TransportAnalytics';

// Traceability & Support
import TraceabilityPage from './pages/traceability/TraceabilityPage';
import SupportPage from './pages/shared/SupportPage';

// Shared Pages
import ListingDetail from './pages/shared/ListingDetail';
import AssistantPage from './pages/shared/AssistantPage';
import EquipmentMarketplace from './pages/equipment/EquipmentMarketplace';
import EquipmentOwnerDashboard from './pages/equipment/EquipmentOwnerDashboard';
import CashfreeReturnPage from './pages/payments/CashfreeReturnPage';
import Profile from './pages/shared/Profile';
import NotificationsPage from './pages/shared/NotificationsPage';

// Admin Pages
import AdminDashboard from './pages/admin/AdminDashboard';

const FarmerLegacyBiddingRedirect = () => {
  const { id } = useParams();
  return <Navigate to={`/farmer/bidding/${id}`} replace />;
};

function App() {
  return (
    <LanguageProvider>
      <AuthProvider>
        <AssistantProvider>
          <BrowserRouter>
            <Routes>
            <Route path="/" element={<Layout />}>
              {/* Public Routes */}
              <Route index element={<Home />} />
              <Route path="login" element={<Login />} />
              <Route path="register" element={<Register />} />
              <Route path="about" element={<About />} />

              {/* Shared Marketplace & Assistant Routes */}
              <Route path="buyer/marketplace" element={<Marketplace />} />
              <Route path="buyer/listings/:id" element={<ListingDetail />} />
              <Route path="assistant" element={<AssistantPage />} />
              <Route path="equipment" element={<EquipmentMarketplace />} />
              <Route path="equipment/:id" element={<EquipmentMarketplace />} />
              <Route
                path="equipment/owner"
                element={
                  <ProtectedRoute allowedRoles={['EQUIPMENT_OWNER', 'ADMIN']}>
                    <EquipmentOwnerDashboard />
                  </ProtectedRoute>
                }
              />
              <Route path="farmer/market-intelligence" element={<MarketIntelligence />} />
              <Route path="live-crop-prices" element={<LiveCropPrices />} />
              <Route path="payments/cashfree-return" element={<CashfreeReturnPage />} />
              <Route path="traceability/:token" element={<TraceabilityPage />} />
              <Route path="transport" element={<TransportMarketplace />} />
              <Route path="storage" element={<StorageMarketplace />} />
              <Route path="support" element={<SupportPage />} />

              {/* Farmer Protected Routes */}
              <Route
                path="farmer/dashboard"
                element={
                  <ProtectedRoute allowedRoles={['FARMER', 'ADMIN']}>
                    <FarmerDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="farmer/groups"
                element={
                  <ProtectedRoute allowedRoles={['FARMER', 'ADMIN']}>
                    <FarmerGroups />
                  </ProtectedRoute>
                }
              />
              <Route
                path="farmer/profile"
                element={
                  <ProtectedRoute allowedRoles={['FARMER', 'ADMIN']}>
                    <Profile />
                  </ProtectedRoute>
                }
              />
              <Route
                path="farmer/listings"
                element={
                  <ProtectedRoute allowedRoles={['FARMER', 'ADMIN']}>
                    <FarmerListings />
                  </ProtectedRoute>
                }
              />
              <Route
                path="farmer/listings/create"
                element={
                  <ProtectedRoute allowedRoles={['FARMER', 'ADMIN']}>
                    <CreateListing />
                  </ProtectedRoute>
                }
              />
              <Route
                path="farmer/bidding/:id"
                element={
                  <ProtectedRoute>
                    <ListingDetail farmerAuctionOnly />
                  </ProtectedRoute>
                }
              />
              <Route path="farmer/listings/:id" element={<FarmerLegacyBiddingRedirect />} />
              <Route
                path="farmer/bids"
                element={
                  <ProtectedRoute allowedRoles={['FARMER', 'ADMIN']}>
                    <FarmerBids />
                  </ProtectedRoute>
                }
              />
              <Route
                path="farmer/transactions"
                element={
                  <ProtectedRoute allowedRoles={['FARMER', 'ADMIN']}>
                    <FarmerTransactions />
                  </ProtectedRoute>
                }
              />
              <Route
                path="farmer/rewards"
                element={
                  <ProtectedRoute allowedRoles={['FARMER', 'ADMIN']}>
                    <FarmerRewards />
                  </ProtectedRoute>
                }
              />
              <Route
                path="farmer/analytics"
                element={
                  <ProtectedRoute allowedRoles={['FARMER']}>
                    <FarmerAnalytics />
                  </ProtectedRoute>
                }
              />

              {/* Buyer Protected Routes */}
              <Route
                path="buyer/dashboard"
                element={
                  <ProtectedRoute allowedRoles={['BUYER', 'ADMIN']}>
                    <BuyerDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="buyer/bids"
                element={
                  <ProtectedRoute allowedRoles={['BUYER', 'ADMIN']}>
                    <BuyerBids />
                  </ProtectedRoute>
                }
              />
              <Route
                path="buyer/wallet"
                element={<Navigate to="/buyer/dashboard" replace />}
              />
              <Route
                path="buyer/transactions"
                element={
                  <ProtectedRoute allowedRoles={['BUYER', 'ADMIN']}>
                    <BuyerTransactions />
                  </ProtectedRoute>
                }
              />
              <Route
                path="buyer/analytics"
                element={
                  <ProtectedRoute allowedRoles={['BUYER']}>
                    <BuyerAnalytics />
                  </ProtectedRoute>
                }
              />

              {/* Transport Provider Routes */}
              <Route
                path="transport/dashboard"
                element={
                  <ProtectedRoute allowedRoles={['TRANSPORT', 'ADMIN']}>
                    <TransportDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="transport/analytics"
                element={
                  <ProtectedRoute allowedRoles={['TRANSPORT']}>
                    <TransportAnalytics />
                  </ProtectedRoute>
                }
              />

              {/* Storage / Warehouse Provider Routes */}
              <Route
                path="storage/dashboard"
                element={
                  <ProtectedRoute allowedRoles={['STORAGE', 'ADMIN']}>
                    <StorageDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="warehouse/analytics"
                element={
                  <ProtectedRoute allowedRoles={['STORAGE']}>
                    <WarehouseAnalytics />
                  </ProtectedRoute>
                }
              />

              {/* Shared Authenticated Routes */}
              <Route
                path="profile"
                element={
                  <ProtectedRoute>
                    <Profile />
                  </ProtectedRoute>
                }
              />
              <Route
                path="buyer/profile"
                element={
                  <ProtectedRoute allowedRoles={['BUYER', 'ADMIN']}>
                    <Profile />
                  </ProtectedRoute>
                }
              />
              <Route
                path="notifications"
                element={
                  <ProtectedRoute>
                    <NotificationsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="settings"
                element={
                  <ProtectedRoute>
                    <Profile />
                  </ProtectedRoute>
                }
              />

              {/* Admin Routes */}
              <Route
                path="admin/dashboard"
                element={
                  <ProtectedRoute allowedRoles={['ADMIN']}>
                    <AdminDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="admin/users"
                element={
                  <ProtectedRoute allowedRoles={['ADMIN']}>
                    <AdminDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="admin/listings"
                element={
                  <ProtectedRoute allowedRoles={['ADMIN']}>
                    <Marketplace />
                  </ProtectedRoute>
                }
              />
              <Route
                path="admin/transactions"
                element={
                  <ProtectedRoute allowedRoles={['ADMIN']}>
                    <AdminDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="admin/equipment"
                element={
                  <ProtectedRoute allowedRoles={['ADMIN']}>
                    <EquipmentMarketplace />
                  </ProtectedRoute>
                }
              />
              <Route
                path="admin/market-data"
                element={
                  <ProtectedRoute allowedRoles={['ADMIN']}>
                    <MarketIntelligence />
                  </ProtectedRoute>
                }
              />
              <Route
                path="admin/rewards"
                element={
                  <ProtectedRoute allowedRoles={['ADMIN']}>
                    <FarmerRewards />
                  </ProtectedRoute>
                }
              />

              {/* Catch all fallback */}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
        </AssistantProvider>
      </AuthProvider>
    </LanguageProvider>
  );
}

export default App;
