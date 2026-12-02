import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { getDashboardRouteForRole } from '../utils/roleRouting';

const ProtectedRoute = ({ children, allowedRoles }) => {
  const { user, isAuthenticated, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64 text-sm text-forest font-semibold">
        Verifying authentication...
      </div>
    );
  }

  if (!isAuthenticated) {
    return (
      <Navigate
        to="/login"
        state={{
          from: location,
          authNotice: 'Please sign in with an authorized account to view that page.',
        }}
        replace
      />
    );
  }

  const currentRole = user?.role?.toUpperCase();
  if (allowedRoles && !allowedRoles.map((r) => r.toUpperCase()).includes(currentRole)) {
    const targetDashboard = getDashboardRouteForRole(currentRole);
    return (
      <Navigate
        to={targetDashboard}
        state={{
          accessDenied: true,
          deniedMessage: `Access Denied: Your account role (${currentRole || 'UNKNOWN'}) is not permitted to access ${location.pathname}. Redirected to your dashboard.`,
          attemptedPath: location.pathname,
        }}
        replace
      />
    );
  }

  return children;
};

export default ProtectedRoute;
