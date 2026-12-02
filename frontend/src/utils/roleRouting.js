export const ROLE_DASHBOARD_ROUTES = {
  FARMER: '/farmer/dashboard',
  BUYER: '/buyer/dashboard',
  STORAGE: '/storage/dashboard',
  TRANSPORT: '/transport/dashboard',
  EQUIPMENT_OWNER: '/equipment/owner',
  ADMIN: '/admin/dashboard',
};

export const ROLE_ANALYTICS_ROUTES = {
  FARMER: '/farmer/analytics',
  BUYER: '/buyer/analytics',
  STORAGE: '/warehouse/analytics',
  TRANSPORT: '/transport/analytics',
};

export function getDashboardRouteForRole(role) {
  const normalized = role?.toUpperCase();
  return ROLE_DASHBOARD_ROUTES[normalized] || '/';
}

export function getAnalyticsRouteForRole(role) {
  const normalized = role?.toUpperCase();
  return ROLE_ANALYTICS_ROUTES[normalized] || null;
}
