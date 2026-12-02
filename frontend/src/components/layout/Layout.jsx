import React from 'react';
import { Outlet, useLocation, useNavigate } from 'react-router-dom';
import { ShieldAlert, X } from 'lucide-react';
import Navbar from './Navbar';
import Sidebar from './Sidebar';
import Footer from './Footer';
import FloatingAssistantWidget from '../assistant/FloatingAssistantWidget';
import ErrorBoundary from '../common/ErrorBoundary';
import { useAuth } from '../../context/AuthContext';

const Layout = () => {
  const { isAuthenticated } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  // Show sidebar on all role dashboards and role analytics sections
  const isDashboardRoute =
    location.pathname.startsWith('/farmer') ||
    location.pathname.startsWith('/buyer') ||
    location.pathname.startsWith('/admin') ||
    location.pathname.startsWith('/warehouse') ||
    location.pathname.startsWith('/storage/dashboard') ||
    location.pathname.startsWith('/transport/dashboard') ||
    location.pathname.startsWith('/transport/analytics') ||
    location.pathname.startsWith('/equipment/owner');

  const accessDeniedMsg = location.state?.accessDenied ? location.state.deniedMessage : null;
  const authNoticeMsg = !accessDeniedMsg ? location.state?.authNotice : null;

  const dismissNotice = () => {
    navigate(location.pathname, { replace: true, state: {} });
  };

  return (
    <div className="min-h-screen flex flex-col bg-earth-bg">
      <Navbar />

      <div className="flex-1 flex w-full">
        {isAuthenticated && isDashboardRoute && <Sidebar />}

        <main className="flex-1 overflow-x-hidden p-4 sm:p-6 lg:p-8 max-w-7xl mx-auto w-full">
          {accessDeniedMsg && (
            <div
              role="alert"
              className="mb-5 p-4 rounded-2xl bg-red-50 border border-red-200 text-red-800 text-xs flex items-start justify-between gap-3 shadow-sm"
            >
              <div className="flex items-start gap-2.5">
                <ShieldAlert className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
                <div>
                  <div className="font-bold text-red-900">Access Denied</div>
                  <p className="mt-0.5">{accessDeniedMsg}</p>
                </div>
              </div>
              <button
                type="button"
                onClick={dismissNotice}
                aria-label="Dismiss access denied message"
                className="p-1 rounded-lg hover:bg-red-100 text-red-700"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          )}

          {authNoticeMsg && (
            <div
              role="status"
              className="mb-5 p-3.5 rounded-2xl bg-amber-50 border border-amber-200 text-amber-900 text-xs flex items-center justify-between gap-3 shadow-sm"
            >
              <div className="flex items-center gap-2 font-semibold">
                <ShieldAlert className="w-4 h-4 text-amber-700 flex-shrink-0" />
                <span>{authNoticeMsg}</span>
              </div>
              <button
                type="button"
                onClick={dismissNotice}
                aria-label="Dismiss authentication notice"
                className="p-1 rounded-lg hover:bg-amber-100 text-amber-800"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          )}

          <ErrorBoundary resetKey={location.pathname}>
            <Outlet />
          </ErrorBoundary>
        </main>
      </div>

      <FloatingAssistantWidget />
      <Footer />
    </div>
  );
};

export default Layout;
