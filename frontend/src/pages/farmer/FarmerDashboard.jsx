import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useAssistant } from '../../context/AssistantContext';
import { useLanguage } from '../../i18n';
import api from '../../services/api';
import { authService } from '../../services/authService';
import socketService from '../../services/socketService';
import DocumentVerificationCard from '../../components/verification/DocumentVerificationCard';
import FarmerIncomingOrdersSection from '../../components/orders/FarmerIncomingOrdersSection';
import {
  Package,
  Gavel,
  CheckCircle2,
  Award,
  PlusCircle,
  TrendingUp,
  Bot,
  ArrowRight,
  Clock,
  MapPin,
  Sparkles,
  AlertCircle,
  Mic,
  BarChart3
} from 'lucide-react';

const FarmerDashboard = () => {
  const { user, isFarmer } = useAuth();
  const { openVoiceProfileBuilder } = useAssistant();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [liveAlert, setLiveAlert] = useState(null);

  useEffect(() => {
    fetchDashboard();

    // Listen to real-time new bids
    socketService.onNewBid((bid) => {
      setLiveAlert({
        message: `🔔 New bid of ₹${bid.bid_amount.toLocaleString()} received on ${bid.crop_name} from ${bid.buyer_name}!`,
        listingId: bid.listing_id
      });
      // Refresh dashboard data without page reload
      fetchDashboard(false);
    });

    socketService.onBidAccepted(() => {
      fetchDashboard(false);
    });

    return () => {
      socketService.off('new_bid');
      socketService.off('bid_accepted');
    };
  }, []);

  const fetchDashboard = async (showLoading = true) => {
    if (showLoading) setLoading(true);
    try {
      const res = await api.get('/farmers/dashboard');
      setDashboardData(res.data);
    } catch (err) {
      console.error('Failed to load farmer dashboard', err);
    } finally {
      if (showLoading) setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] text-gray-500 text-sm">
        <div className="w-8 h-8 border-4 border-forest border-t-transparent rounded-full animate-spin mb-3"></div>
        <span>{t('common.loading')}</span>
      </div>
    );
  }

  const { farmer, stats, recent_listings } = dashboardData || {};

  return (
    <div className="space-y-6">
      {/* Live Socket Bid Alert Banner */}
      {liveAlert && (
        <div className="p-4 rounded-2xl bg-harvest-light border border-harvest text-amber-900 shadow-md flex items-center justify-between animate-bounce">
          <div className="flex items-center gap-2 font-bold text-xs sm:text-sm">
            <Sparkles className="w-5 h-5 text-harvest-dark" />
            <span>{liveAlert.message}</span>
          </div>
          <Link
            to={`/farmer/bidding/${liveAlert.listingId}`}
            className="px-3 py-1 bg-forest text-white text-xs font-bold rounded-lg hover:bg-forest-light"
          >
            Review Bid Now
          </Link>
        </div>
      )}

      {/* Welcome & Farmer Header Card */}
      <div className="bg-gradient-to-r from-forest to-forest-light rounded-2xl p-6 text-white shadow-lg relative overflow-hidden">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-forest-900/60 text-leaf-light text-xs font-semibold mb-2">
              <MapPin className="w-3.5 h-3.5 text-harvest" />
              {farmer?.location || 'India'}
              {farmer?.farm_size_acres ? ` • ${farmer.farm_size_acres} ${farmer.land_unit || 'Acres'}` : ''}
            </div>
            <h1 className="text-2xl font-black tracking-tight">
              {t('dashboard.welcome')}, {farmer?.name}! 🌾
            </h1>
            <p className="text-xs text-gray-200 mt-1 max-w-xl">
              {t('dashboard.farmer_sub')}. Your produce is visible to verified buyers across India.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 self-start md:self-auto">
            {isFarmer && (
              <Link
                to="/farmer/analytics"
                className="px-4 py-2.5 rounded-xl bg-forest-900 border border-forest-light text-white font-bold text-xs hover:bg-forest-light shadow-md transition-all flex items-center gap-2"
              >
                <BarChart3 className="w-4 h-4 text-harvest" />
                {t('nav.analysis')}
              </Link>
            )}
            <Link
              to="/farmer/listings/create"
              className="px-5 py-2.5 rounded-xl bg-harvest text-forest font-bold text-xs hover:bg-harvest-light shadow-md transition-all flex items-center gap-2 transform hover:scale-105"
            >
              <PlusCircle className="w-4 h-4 stroke-[2.5]" />
              {t('dashboard.list_crop')}
            </Link>
          </div>
        </div>
      </div>

      {/* Stats Cards Grid (5 Key Metrics) */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Active Listings */}
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm">
          <div className="flex items-center justify-between text-gray-500 mb-2">
            <span className="text-xs font-medium">{t('dashboard.active_listings')}</span>
            <div className="w-8 h-8 rounded-lg bg-green-50 text-green-700 flex items-center justify-center">
              <Package className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-gray-900">{stats?.active_listings || 0}</div>
          <p className="text-[11px] text-gray-500 mt-1">Open for live buyer bids</p>
        </div>

        {/* Bids Received */}
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm">
          <div className="flex items-center justify-between text-gray-500 mb-2">
            <span className="text-xs font-medium">{t('dashboard.bids_received')}</span>
            <div className="w-8 h-8 rounded-lg bg-amber-50 text-amber-700 flex items-center justify-center">
              <Gavel className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-gray-900">{stats?.total_bids_received || 0}</div>
          <p className="text-[11px] text-emerald-600 font-semibold mt-1">Real-time socket active</p>
        </div>

        {/* Completed Trades */}
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm">
          <div className="flex items-center justify-between text-gray-500 mb-2">
            <span className="text-xs font-medium">{t('dashboard.completed_trades')}</span>
            <div className="w-8 h-8 rounded-lg bg-blue-50 text-blue-700 flex items-center justify-center">
              <CheckCircle2 className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-gray-900">{stats?.completed_transactions || 0}</div>
          <p className="text-[11px] text-gray-500 mt-1">Direct receipts generated</p>
        </div>

        {/* Reward Points */}
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm">
          <div className="flex items-center justify-between text-gray-500 mb-2">
            <span className="text-xs font-medium">{t('dashboard.reward_points')}</span>
            <div className="w-8 h-8 rounded-lg bg-yellow-50 text-yellow-600 flex items-center justify-center">
              <Award className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-forest flex items-center gap-1.5">
            {stats?.reward_points || 0}
            <span className="text-xs font-semibold text-gray-400">pts</span>
          </div>
          <Link to="/farmer/rewards" className="text-[11px] text-leaf-dark hover:underline font-bold mt-1 inline-block">
            Redeem on equipment →
          </Link>
        </div>
      </div>

      {/* Voice Profile & AI Assistant Quick Card */}
      <div className="bg-gradient-to-r from-forest-50 via-leaf/20 to-harvest/20 p-4 rounded-2xl border border-forest-100 flex flex-col sm:flex-row items-center justify-between gap-3 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-forest text-harvest flex items-center justify-center shadow-sm flex-shrink-0">
            <Mic className="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <h4 className="font-bold text-gray-900 text-xs sm:text-sm flex items-center gap-2">
              🎙️ AI Voice Profile Assistant
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-forest text-white font-medium">Kannada • Hindi • English</span>
            </h4>
            <p className="text-[11px] text-gray-600">
              Update your farm details, crops grown, and land records anytime using conversational voice recognition.
            </p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={async () => {
              try {
                const prof = await authService.getProfile();
                const merged = {
                  name: prof.name,
                  preferred_language: prof.preferred_language,
                  location: prof.location,
                  ...(prof.farmer_profile || {})
                };
                openVoiceProfileBuilder({
                  role: 'FARMER',
                  initialProfile: merged,
                  isExistingProfile: true,
                  mode: 'ask_intent',
                  onComplete: async (updated) => {
                    const p = { ...updated };
                    delete p.role;
                    await authService.updateProfile(p);
                    fetchDashboard(false);
                  }
                });
              } catch {
                navigate('/profile');
              }
            }}
            className="px-4 py-2 bg-forest hover:bg-forest-light text-white font-bold rounded-xl text-xs flex items-center gap-1.5 shadow-sm whitespace-nowrap"
          >
            <Mic className="w-3.5 h-3.5 text-harvest" />
            <span>Start Voice Update</span>
          </button>
          <Link
            to="/profile"
            className="px-3.5 py-2 bg-white border border-forest/30 hover:bg-forest-50 text-forest font-bold rounded-xl text-xs flex items-center gap-1.5 whitespace-nowrap"
          >
            <span>View Full Profile</span>
          </Link>
        </div>
      </div>

      {/* Quick Action Cards */}
      <div className="space-y-2">
        <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider">{t('dashboard.quick_actions')}</h3>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <Link
            to="/farmer/listings/create"
            className="p-3.5 bg-white rounded-xl border border-earth-border shadow-sm hover:border-forest transition-all flex items-center gap-3 group"
          >
            <div className="w-9 h-9 rounded-lg bg-forest-50 text-forest flex items-center justify-center group-hover:bg-forest group-hover:text-white transition-colors">
              <PlusCircle className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs font-bold text-gray-900">{t('dashboard.list_crop')}</p>
              <p className="text-[10px] text-gray-500">+20 reward points</p>
            </div>
          </Link>

          <Link
            to="/farmer/bids"
            className="p-3.5 bg-white rounded-xl border border-earth-border shadow-sm hover:border-forest transition-all flex items-center gap-3 group"
          >
            <div className="w-9 h-9 rounded-lg bg-amber-50 text-amber-700 flex items-center justify-center group-hover:bg-amber-600 group-hover:text-white transition-colors">
              <Gavel className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs font-bold text-gray-900">Compare Bids</p>
              <p className="text-[10px] text-gray-500">Live auction room</p>
            </div>
          </Link>

          <Link
            to="/farmer/market-intelligence"
            className="p-3.5 bg-white rounded-xl border border-earth-border shadow-sm hover:border-forest transition-all flex items-center gap-3 group"
          >
            <div className="w-9 h-9 rounded-lg bg-blue-50 text-blue-700 flex items-center justify-center group-hover:bg-blue-600 group-hover:text-white transition-colors">
              <TrendingUp className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs font-bold text-gray-900">{t('dashboard.compare_prices')}</p>
              <p className="text-[10px] text-gray-500">Agmarknet rates</p>
            </div>
          </Link>

          <Link
            to="/assistant"
            className="p-3.5 bg-white rounded-xl border border-earth-border shadow-sm hover:border-forest transition-all flex items-center gap-3 group"
          >
            <div className="w-9 h-9 rounded-lg bg-emerald-50 text-emerald-700 flex items-center justify-center group-hover:bg-emerald-600 group-hover:text-white transition-colors">
              <Bot className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs font-bold text-gray-900">{t('dashboard.ask_ai')}</p>
              <p className="text-[10px] text-gray-500">Multilingual audio</p>
            </div>
          </Link>
          <Link
            to="/farmer/transactions"
            className="p-3.5 bg-white rounded-xl border border-earth-border shadow-sm hover:border-forest transition-all flex items-center gap-3 group"
          >
            <div className="w-9 h-9 rounded-lg bg-emerald-50 text-emerald-700 flex items-center justify-center group-hover:bg-emerald-600 group-hover:text-white transition-colors">
              <CheckCircle2 className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs font-bold text-gray-900">Sale Payments & Payouts</p>
              <p className="text-[10px] text-gray-500">Cashfree buyer settlements</p>
            </div>
          </Link>

          <Link
            to="/equipment"
            className="p-3.5 bg-white rounded-xl border border-earth-border shadow-sm hover:border-forest transition-all flex items-center gap-3 group"
          >
            <div className="w-9 h-9 rounded-lg bg-amber-50 text-amber-700 flex items-center justify-center group-hover:bg-amber-600 group-hover:text-white transition-colors">
              <Package className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs font-bold text-gray-900">Buy Equipment & History</p>
              <p className="text-[10px] text-gray-500">Cashfree checkout & orders</p>
            </div>
          </Link>
        </div>
      </div>

      {/* Incoming Buyer Orders via Cashfree */}
      <FarmerIncomingOrdersSection />

      {/* Document Verification Section */}
      <DocumentVerificationCard />

      {/* Recent Produce Listings Table */}
      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        <div className="p-4 border-b border-earth-border flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-gray-900">{t('dashboard.recent_listings')}</h3>
            <p className="text-[11px] text-gray-500">Live auction status and bids received on your harvest</p>
          </div>
          <Link
            to="/farmer/listings"
            className="text-xs text-forest font-bold hover:underline flex items-center gap-1"
          >
            {t('dashboard.view_listings')}
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
              <tr>
                <th className="py-3 px-4 font-bold">{t('dashboard.crop')}</th>
                <th className="py-3 px-4 font-bold">{t('dashboard.quantity')}</th>
                <th className="py-3 px-4 font-bold">{t('dashboard.expected_price')}</th>
                <th className="py-3 px-4 font-bold text-forest">{t('dashboard.highest_bid')}</th>
                <th className="py-3 px-4 font-bold">{t('dashboard.bids_count')}</th>
                <th className="py-3 px-4 font-bold">{t('dashboard.status')}</th>
                <th className="py-3 px-4 font-bold text-right">{t('dashboard.actions')}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {recent_listings?.length === 0 ? (
                <tr>
                  <td colSpan="7" className="py-8 text-center text-gray-500">
                    No crop listings published yet.{' '}
                    <Link to="/farmer/listings/create" className="text-forest font-bold underline">
                      Publish your first crop
                    </Link>{' '}
                    to earn +20 loyalty points!
                  </td>
                </tr>
              ) : (
                recent_listings?.map((l) => (
                  <tr key={l.id} className="hover:bg-earth-subtle/30 transition-colors">
                    <td className="py-3.5 px-4 font-bold text-gray-900 flex items-center gap-2">
                      <span className="w-2 h-2 rounded-full bg-forest"></span>
                      {l.crop_name}
                      <span className="text-[10px] font-normal text-gray-500 px-1.5 py-0.2 bg-gray-100 rounded">
                        {l.quality}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 font-medium text-gray-700">
                      {l.quantity} {l.unit}
                    </td>
                    <td className="py-3.5 px-4 text-gray-600">
                      ₹{l.expected_price?.toLocaleString()} / {l.unit}
                    </td>
                    <td className="py-3.5 px-4">
                      {l.highest_bid > 0 ? (
                        <span className="font-extrabold text-forest bg-forest-50 px-2 py-0.5 rounded border border-forest-200">
                          ₹{l.highest_bid?.toLocaleString()} / {l.unit}
                        </span>
                      ) : (
                        <span className="text-gray-400 italic">No bids yet</span>
                      )}
                    </td>
                    <td className="py-3.5 px-4 font-semibold text-gray-700">
                      {l.bids_count} bids
                    </td>
                    <td className="py-3.5 px-4">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          l.status === 'OPEN'
                            ? 'bg-green-100 text-green-800'
                            : l.status === 'CLOSED'
                            ? 'bg-blue-100 text-blue-800'
                            : 'bg-gray-100 text-gray-800'
                        }`}
                      >
                        {l.status}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-right space-x-2">
                      <Link
                        to={`/farmer/bidding/${l.id}`}
                        className="px-2.5 py-1 rounded-lg bg-forest text-white font-bold text-[11px] hover:bg-forest-light inline-block"
                      >
                        {l.status === 'OPEN' && l.highest_bid > 0 ? 'Accept / View Bids' : 'View Details'}
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default FarmerDashboard;
