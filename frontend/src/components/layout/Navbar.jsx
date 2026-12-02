import React, { useState, useEffect } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import api from '../../services/api';
import socketService from '../../services/socketService';
import {
  Sprout,
  Gavel,
  TrendingUp,
  Wrench,
  Bot,
  User,
  LogOut,
  Bell,
  Menu,
  X,
  Languages,
  ShoppingBag,
  ShieldCheck,
  ChevronDown,
  Globe,
  BarChart3
} from 'lucide-react';
import { getDashboardRouteForRole, getAnalyticsRouteForRole } from '../../utils/roleRouting';

const Navbar = () => {
  const { user, isAuthenticated, logout, isBuyer } = useAuth();
  const { currentLang, changeLanguage, t, languages } = useLanguage();
  const navigate = useNavigate();
  const location = useLocation();
  const dashboardRoute = isAuthenticated ? getDashboardRouteForRole(user?.role) : null;
  const analyticsRoute = isAuthenticated ? getAnalyticsRouteForRole(user?.role) : null;

  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [langDropdownOpen, setLangDropdownOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [showNotifications, setShowNotifications] = useState(false);

  useEffect(() => {
    if (isAuthenticated) {
      fetchNotifications();

      // Listen for live socket notifications
      socketService.onNotification((newNote) => {
        setNotifications((prev) => [newNote, ...prev]);
        setUnreadCount((c) => c + 1);
      });
    }
    return () => {
      socketService.off('notification');
    };
  }, [isAuthenticated]);

  const fetchNotifications = async () => {
    try {
      const res = await api.get('/notifications');
      setNotifications(res.data);
      setUnreadCount(res.data.filter((n) => !n.is_read).length);
    } catch (err) {
      console.error('Failed to fetch notifications', err);
    }
  };

  const markAllRead = async () => {
    try {
      await api.put('/notifications/read-all');
      setUnreadCount(0);
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    } catch (err) {
      console.error(err);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const isActive = (path) => location.pathname === path;

  return (
    <nav className="sticky top-0 z-40 bg-forest text-white shadow-md border-b border-forest-light">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16 items-center">
          {/* Logo & Brand */}
          <Link to="/" className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-leaf flex items-center justify-center text-forest shadow-sm">
              <Sprout className="w-6 h-6 stroke-[2.5]" />
            </div>
            <div>
              <span className="font-bold text-xl tracking-tight text-white flex items-center gap-1.5">
                AgriConnect <span className="text-harvest font-extrabold text-sm px-1.5 py-0.5 rounded bg-forest-900 border border-harvest/30">AI</span>
              </span>
              <p className="text-[10px] text-leaf-light leading-none hidden sm:block">Farmer Direct Market & Bidding</p>
            </div>
          </Link>

          {/* Desktop Navigation Links */}
          <div className="hidden md:flex items-center space-x-1 lg:space-x-3 text-sm font-medium">
            <Link
              to="/buyer/marketplace"
              className={`px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5 ${
                isActive('/buyer/marketplace') ? 'bg-forest-light text-white font-semibold' : 'text-gray-200 hover:text-white hover:bg-forest-light/60'
              }`}
            >
              <Gavel className="w-4 h-4 text-harvest" />
              {t('nav.marketplace')}
            </Link>

            <Link
              to="/farmer/market-intelligence"
              className={`px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5 ${
                isActive('/farmer/market-intelligence') ? 'bg-forest-light text-white font-semibold' : 'text-gray-200 hover:text-white hover:bg-forest-light/60'
              }`}
            >
              <TrendingUp className="w-4 h-4 text-leaf" />
              {t('nav.market_prices')}
            </Link>

            <Link
              to="/live-crop-prices"
              className={`px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5 ${
                isActive('/live-crop-prices') ? 'bg-forest-light text-white font-semibold' : 'text-gray-200 hover:text-white hover:bg-forest-light/60'
              }`}
            >
              <Globe className="w-4 h-4 text-emerald-300" />
              {t('nav.live_crop_prices')}
            </Link>

            <Link
              to="/equipment"
              className={`px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5 ${
                isActive('/equipment') ? 'bg-forest-light text-white font-semibold' : 'text-gray-200 hover:text-white hover:bg-forest-light/60'
              }`}
            >
              <Wrench className="w-4 h-4 text-harvest" />
              {t('nav.equipment')}
            </Link>

            <Link
              to="/assistant"
              className={`px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5 ${
                isActive('/assistant') ? 'bg-forest-light text-white font-semibold' : 'text-gray-200 hover:text-white hover:bg-forest-light/60'
              }`}
            >
              <Bot className="w-4 h-4 text-leaf-light" />
              {t('nav.assistant')}
            </Link>

            <Link
              to="/transport"
              className={`px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5 ${
                isActive('/transport') ? 'bg-forest-light text-white font-semibold' : 'text-gray-200 hover:text-white hover:bg-forest-light/60'
              }`}
            >
              Logistics
            </Link>

            <Link
              to="/storage"
              className={`px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5 ${
                isActive('/storage') ? 'bg-forest-light text-white font-semibold' : 'text-gray-200 hover:text-white hover:bg-forest-light/60'
              }`}
            >
              Cold Storage
            </Link>

            {isAuthenticated && (
              <>
                <Link
                  to={dashboardRoute}
                  className={`px-3 py-1.5 rounded-lg transition-colors font-semibold ${
                    location.pathname.includes('/dashboard') || location.pathname === '/equipment/owner' ? 'bg-leaf text-forest font-bold' : 'bg-forest-900 text-leaf-light hover:bg-forest-light'
                  }`}
                >
                  {t('nav.dashboard')}
                </Link>
                {analyticsRoute && (
                  <Link
                    to={analyticsRoute}
                    className={`px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5 font-semibold ${
                      isActive(analyticsRoute) ? 'bg-leaf text-forest font-bold' : 'bg-forest-900 text-leaf-light hover:bg-forest-light'
                    }`}
                  >
                    <BarChart3 className="w-4 h-4" />
                    {t('nav.analysis')}
                  </Link>
                )}
              </>
            )}
          </div>

          {/* Right Area: Language, Notifications, Auth */}
          <div className="flex items-center space-x-2 sm:space-x-3">
            {/* Language Switcher */}
            <div className="relative">
              <button
                onClick={() => setLangDropdownOpen(!langDropdownOpen)}
                className="flex items-center space-x-1.5 px-2.5 py-1.5 rounded-lg bg-forest-900/80 hover:bg-forest-light text-xs font-semibold border border-forest-light transition-all"
                title="Select Interface Language"
              >
                <Languages className="w-3.5 h-3.5 text-harvest" />
                <span className="uppercase">{currentLang}</span>
                <ChevronDown className="w-3 h-3 text-gray-300" />
              </button>

              {langDropdownOpen && (
                <div className="absolute right-0 mt-2 w-48 bg-white text-gray-800 rounded-xl shadow-xl py-2 z-50 border border-gray-100 text-xs">
                  <div className="px-3 py-1.5 border-b border-gray-100 font-semibold text-gray-500">
                    Primary Scheduled Languages
                  </div>
                  {languages.slice(0, 3).map((lang) => (
                    <button
                      key={lang.code}
                      onClick={() => {
                        changeLanguage(lang.code);
                        setLangDropdownOpen(false);
                      }}
                      className={`w-full text-left px-3 py-2 flex items-center justify-between hover:bg-forest-50 ${
                        currentLang === lang.code ? 'font-bold text-forest bg-forest-50' : 'text-gray-700'
                      }`}
                    >
                      <span>{lang.name}</span>
                      <span className="text-[11px] text-gray-500">{lang.native}</span>
                    </button>
                  ))}
                  <div className="px-3 py-1.5 mt-1 border-t border-gray-100 font-semibold text-gray-400 text-[10px]">
                    22 Languages Architecture Active
                  </div>
                </div>
              )}
            </div>

            {/* Notifications Icon */}
            {isAuthenticated && (
              <div className="relative">
                <button
                  onClick={() => setShowNotifications(!showNotifications)}
                  className="p-2 rounded-lg hover:bg-forest-light transition-colors relative"
                  title="Notifications"
                >
                  <Bell className="w-5 h-5 text-gray-200" />
                  {unreadCount > 0 && (
                    <span className="absolute top-1 right-1 w-4 h-4 bg-red-500 text-white rounded-full text-[10px] font-bold flex items-center justify-center animate-pulse">
                      {unreadCount}
                    </span>
                  )}
                </button>

                {/* Notifications Dropdown */}
                {showNotifications && (
                  <div className="absolute right-0 mt-2 w-80 sm:w-96 bg-white text-gray-800 rounded-xl shadow-2xl py-2 z-50 border border-gray-200 text-xs">
                    <div className="px-4 py-2 border-b border-gray-100 flex items-center justify-between">
                      <span className="font-bold text-sm text-forest">Live Notifications</span>
                      {unreadCount > 0 && (
                        <button
                          onClick={markAllRead}
                          className="text-[11px] text-leaf-dark hover:underline font-medium"
                        >
                          Mark all as read
                        </button>
                      )}
                    </div>
                    <div className="max-h-72 overflow-y-auto divide-y divide-gray-100">
                      {notifications.length === 0 ? (
                        <div className="p-4 text-center text-gray-500">No notifications yet</div>
                      ) : (
                        notifications.slice(0, 6).map((n) => (
                          <div
                            key={n.id}
                            className={`p-3 hover:bg-forest-50 transition-colors ${!n.is_read ? 'bg-forest-50/50' : ''}`}
                          >
                            <p className="font-semibold text-gray-900">{n.title}</p>
                            <p className="text-gray-600 mt-0.5 leading-relaxed">{n.message}</p>
                            <span className="text-[10px] text-gray-400 mt-1 block">
                              {new Date(n.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                            </span>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* User Profile / Auth Button */}
            {isAuthenticated ? (
              <div className="relative">
                <button
                  onClick={() => setUserMenuOpen(!userMenuOpen)}
                  className="flex items-center space-x-2 p-1.5 rounded-lg bg-forest-light/60 hover:bg-forest-light transition-colors"
                >
                  <div className="w-7 h-7 rounded-full bg-leaf text-forest font-bold text-xs flex items-center justify-center">
                    {user?.name?.charAt(0) || 'U'}
                  </div>
                  <span className="text-xs font-semibold hidden sm:inline max-w-[100px] truncate">
                    {user?.name}
                  </span>
                  <ChevronDown className="w-3 h-3 text-gray-300" />
                </button>

                {userMenuOpen && (
                  <div className="absolute right-0 mt-2 w-56 bg-white text-gray-800 rounded-xl shadow-xl py-2 z-50 border border-gray-100 text-xs">
                    <div className="px-4 py-2 border-b border-gray-100">
                      <p className="font-bold text-gray-900">{user?.name}</p>
                      <p className="text-gray-500 text-[11px] truncate">{user?.mobile || user?.email}</p>
                      <span className="inline-block mt-1 px-2 py-0.5 text-[10px] font-bold uppercase rounded bg-forest-100 text-forest">
                        {user?.role}
                      </span>
                    </div>

                    <Link
                      to="/profile"
                      onClick={() => setUserMenuOpen(false)}
                      className="w-full text-left px-4 py-2 hover:bg-gray-50 flex items-center gap-2 text-gray-700"
                    >
                      <User className="w-4 h-4 text-gray-400" />
                      {t('nav.profile')}
                    </Link>

                    {isBuyer && (
                      <Link
                        to="/buyer/dashboard#my-purchases"
                        onClick={() => setUserMenuOpen(false)}
                        className="w-full text-left px-4 py-2 hover:bg-gray-50 flex items-center gap-2 text-gray-700"
                      >
                        <ShoppingBag className="w-4 h-4 text-forest" />
                        My Purchases
                      </Link>
                    )}

                    <button
                      onClick={() => {
                        setUserMenuOpen(false);
                        handleLogout();
                      }}
                      className="w-full text-left px-4 py-2 hover:bg-red-50 text-red-600 flex items-center gap-2 border-t border-gray-100 mt-1"
                    >
                      <LogOut className="w-4 h-4" />
                      {t('nav.logout')}
                    </button>
                  </div>
                )}
              </div>
            ) : (
              <div className="flex items-center space-x-2">
                <Link
                  to="/login"
                  className="px-3 py-1.5 text-xs font-semibold rounded-lg text-white hover:bg-forest-light transition-colors"
                >
                  {t('nav.login')}
                </Link>
                <Link
                  to="/register"
                  className="px-3.5 py-1.5 text-xs font-bold rounded-lg bg-harvest text-forest hover:bg-harvest-light transition-colors shadow-sm"
                >
                  {t('nav.register')}
                </Link>
              </div>
            )}

            {/* Mobile Menu Button */}
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="md:hidden p-2 rounded-lg text-gray-200 hover:text-white hover:bg-forest-light"
            >
              {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
            </button>
          </div>
        </div>
      </div>

      {/* Mobile Drawer Menu */}
      {mobileMenuOpen && (
        <div className="md:hidden px-4 pt-2 pb-6 space-y-2 bg-forest-900 border-t border-forest-light text-sm">
          <Link
            to="/buyer/marketplace"
            onClick={() => setMobileMenuOpen(false)}
            className="block px-3 py-2 rounded-md hover:bg-forest-light"
          >
            {t('nav.marketplace')}
          </Link>
          <Link
            to="/farmer/market-intelligence"
            onClick={() => setMobileMenuOpen(false)}
            className="block px-3 py-2 rounded-md hover:bg-forest-light"
          >
            {t('nav.market_prices')}
          </Link>
          <Link
            to="/live-crop-prices"
            onClick={() => setMobileMenuOpen(false)}
            className="block px-3 py-2 rounded-md hover:bg-forest-light text-emerald-200 font-semibold"
          >
            {t('nav.live_crop_prices')}
          </Link>
          <Link
            to="/equipment"
            onClick={() => setMobileMenuOpen(false)}
            className="block px-3 py-2 rounded-md hover:bg-forest-light"
          >
            {t('nav.equipment')}
          </Link>
          <Link
            to="/assistant"
            onClick={() => setMobileMenuOpen(false)}
            className="block px-3 py-2 rounded-md hover:bg-forest-light"
          >
            {t('nav.assistant')}
          </Link>
          <Link
            to="/transport"
            onClick={() => setMobileMenuOpen(false)}
            className="block px-3 py-2 rounded-md hover:bg-forest-light"
          >
            Logistics
          </Link>
          <Link
            to="/storage"
            onClick={() => setMobileMenuOpen(false)}
            className="block px-3 py-2 rounded-md hover:bg-forest-light"
          >
            Cold Storage
          </Link>

          {isAuthenticated ? (
            <>
              <Link
                to={dashboardRoute}
                onClick={() => setMobileMenuOpen(false)}
                className="block px-3 py-2 rounded-md font-bold text-harvest bg-forest-light/60"
              >
                {t('nav.dashboard')}
              </Link>
              {analyticsRoute && (
                <Link
                  to={analyticsRoute}
                  onClick={() => setMobileMenuOpen(false)}
                  className={`flex items-center gap-2 px-3 py-2 rounded-md font-bold ${
                    isActive(analyticsRoute) ? 'bg-leaf text-forest' : 'text-leaf-light bg-forest-light/40 hover:bg-forest-light'
                  }`}
                >
                  <BarChart3 className="w-4 h-4" />
                  <span>{t('nav.analysis')}</span>
                </Link>
              )}
              <button
                onClick={() => {
                  setMobileMenuOpen(false);
                  handleLogout();
                }}
                className="w-full text-left px-3 py-2 rounded-md text-red-400 hover:bg-forest-light"
              >
                {t('nav.logout')}
              </button>
            </>
          ) : (
            <div className="pt-2 border-t border-forest-light flex gap-2">
              <Link
                to="/login"
                onClick={() => setMobileMenuOpen(false)}
                className="w-1/2 text-center py-2 bg-forest-light rounded-lg text-white font-semibold"
              >
                {t('nav.login')}
              </Link>
              <Link
                to="/register"
                onClick={() => setMobileMenuOpen(false)}
                className="w-1/2 text-center py-2 bg-harvest text-forest rounded-lg font-bold"
              >
                {t('nav.register')}
              </Link>
            </div>
          )}
        </div>
      )}
    </nav>
  );
};

export default Navbar;
