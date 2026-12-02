import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useAssistant } from '../../context/AssistantContext';
import { useLanguage } from '../../i18n';
import api from '../../services/api';
import { authService } from '../../services/authService';
import socketService from '../../services/socketService';
import VoiceFieldButton from '../../components/voice/VoiceFieldButton';
import DocumentVerificationCard from '../../components/verification/DocumentVerificationCard';
import BuyerPurchasesSection from '../../components/orders/BuyerPurchasesSection';
import {
  ShoppingBag,
  CreditCard,
  Gavel,
  CheckCircle2,
  Package,
  ArrowRight,
  TrendingUp,
  Receipt,
  PlusCircle,
  Building,
  Mic,
  Save,
  BarChart3
} from 'lucide-react';

const BuyerDashboard = () => {
  const { user, updateUser, isBuyer } = useAuth();
  const { openVoiceProfileBuilder } = useAssistant();
  const { t } = useLanguage();

  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showDemandForm, setShowDemandForm] = useState(false);
  const [demandSaving, setDemandSaving] = useState(false);
  const [demandMsg, setDemandMsg] = useState('');
  const [demandForm, setDemandForm] = useState({
    preferred_crops: '',
    required_quantities: '',
    purchasing_capacity: '',
    delivery_locations: ''
  });

  useEffect(() => {
    fetchBuyerDashboard();

    socketService.onBidAccepted(() => {
      fetchBuyerDashboard();
    });

    return () => {
      socketService.off('bid_accepted');
    };
  }, []);

  const fetchBuyerDashboard = async () => {
    try {
      const res = await api.get('/buyers/dashboard');
      setDashboard(res.data);
      const b = res.data?.buyer;
      if (b) {
        setDemandForm({
          preferred_crops: b.preferred_crops || '',
          required_quantities: b.required_quantities || '',
          purchasing_capacity: b.purchasing_capacity || '',
          delivery_locations: b.delivery_locations || ''
        });
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveDemands = async (e) => {
    e.preventDefault();
    setDemandSaving(true);
    setDemandMsg('');
    try {
      const updated = await authService.updateProfile(demandForm);
      updateUser(updated);
      setDemandMsg('Buying demands saved successfully!');
      setShowDemandForm(false);
      await fetchBuyerDashboard();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to update buying demands');
    } finally {
      setDemandSaving(false);
    }
  };

  const launchBuyerVoiceUpdate = async () => {
    try {
      const prof = await authService.getProfile();
      const merged = {
        name: prof.name,
        preferred_language: prof.preferred_language,
        location: prof.location,
        ...(prof.buyer_profile || {})
      };
      openVoiceProfileBuilder({
        role: 'BUYER',
        initialProfile: merged,
        isExistingProfile: true,
        mode: 'ask_intent',
        onComplete: async (updated) => {
          const p = { ...updated };
          delete p.role;
          const res = await authService.updateProfile(p);
          updateUser(res);
          setDemandMsg('Buyer profile and procurement demands updated via voice!');
          fetchBuyerDashboard();
        }
      });
    } catch {
      openVoiceProfileBuilder({ role: 'BUYER', isExistingProfile: true });
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64 text-sm text-gray-500">
        Loading buyer dashboard...
      </div>
    );
  }

  const { buyer, stats, recent_bids, recent_transactions } = dashboard || {};

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-forest to-forest-light text-white p-6 rounded-2xl shadow-lg flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-forest-900/60 text-leaf-light text-xs font-semibold mb-2">
            <Building className="w-3.5 h-3.5 text-harvest" />
            {buyer?.business_name || buyer?.name} {buyer?.gst_number ? `• GST: ${buyer.gst_number}` : ''}
          </div>
          <h1 className="text-2xl font-black">{t('dashboard.welcome')}, {buyer?.name}!</h1>
          <p className="text-xs text-gray-200 mt-0.5">{t('dashboard.buyer_sub')}</p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link
            to="/buyer/marketplace"
            className="px-5 py-2.5 rounded-xl bg-harvest text-forest font-bold text-xs hover:bg-harvest-light shadow-md flex items-center gap-1.5"
          >
            <Gavel className="w-4 h-4" />
            Browse Open Auctions
          </Link>
          <Link
            to="/marketplace"
            className="px-4 py-2.5 rounded-xl bg-forest-900 border border-forest-light text-white font-bold text-xs hover:bg-forest-light flex items-center gap-1.5"
          >
            <ShoppingBag className="w-4 h-4 text-harvest" />
            Buy Crops Directly
          </Link>
          {isBuyer && (
            <Link
              to="/buyer/analytics"
              className="px-4 py-2.5 rounded-xl bg-forest-900 border border-forest-light text-white font-bold text-xs hover:bg-forest-light flex items-center gap-1.5"
            >
              <BarChart3 className="w-4 h-4 text-harvest" />
              {t('nav.analysis')}
            </Link>
          )}
        </div>
      </div>

      {/* 4 Stats Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Direct & Verified Purchases */}
        <div className="bg-white p-5 rounded-2xl border-2 border-forest shadow-sm">
          <div className="flex justify-between items-center text-gray-500 mb-2">
            <span className="text-xs font-bold uppercase">Cashfree Orders</span>
            <CreditCard className="w-4 h-4 text-forest" />
          </div>
          <div className="text-2xl font-black text-forest">
            {stats?.accepted_bids || 0} Deals
          </div>
          <a href="#my-purchases" className="text-[11px] text-leaf-dark font-bold hover:underline mt-1 inline-block">
            View Purchases History →
          </a>
        </div>

        {/* Total Bids */}
        <div className="bg-white p-5 rounded-2xl border border-earth-border shadow-sm">
          <div className="flex justify-between items-center text-gray-500 mb-2">
            <span className="text-xs font-bold uppercase">Total Bids Placed</span>
            <Gavel className="w-4 h-4 text-amber-600" />
          </div>
          <div className="text-2xl font-black text-gray-900">{stats?.total_bids || 0}</div>
          <p className="text-[11px] text-gray-500 mt-1">Across all mandi harvests</p>
        </div>

        {/* Active Bids */}
        <div className="bg-white p-5 rounded-2xl border border-earth-border shadow-sm">
          <div className="flex justify-between items-center text-gray-500 mb-2">
            <span className="text-xs font-bold uppercase">Active Live Bids</span>
            <span className="w-2.5 h-2.5 rounded-full bg-green-500 animate-ping"></span>
          </div>
          <div className="text-2xl font-black text-emerald-700">{stats?.active_bids || 0}</div>
          <p className="text-[11px] text-gray-500 mt-1">Competing in open auctions</p>
        </div>

        {/* Won Deals */}
        <div className="bg-white p-5 rounded-2xl border border-earth-border shadow-sm">
          <div className="flex justify-between items-center text-gray-500 mb-2">
            <span className="text-xs font-bold uppercase">Deals Won</span>
            <CheckCircle2 className="w-4 h-4 text-blue-600" />
          </div>
          <div className="text-2xl font-black text-gray-900">{stats?.accepted_bids || 0}</div>
          <Link to="/buyer/transactions" className="text-[11px] text-forest font-bold hover:underline mt-1 inline-block">
            Accepted orders & Pay Now →
          </Link>
        </div>
      </div>

      {/* Voice Procurement Demands Quick Card + Inline Demand Form */}
      <div className="bg-gradient-to-r from-forest-50 via-leaf/20 to-harvest/20 p-4 rounded-2xl border border-forest-100 space-y-4 shadow-sm">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-forest text-harvest flex items-center justify-center shadow-sm flex-shrink-0">
              <Mic className="w-5 h-5 animate-pulse" />
            </div>
            <div>
              <h4 className="font-bold text-gray-900 text-xs sm:text-sm flex flex-wrap items-center gap-2">
                🎙️ AI Voice Procurement & Buying Demands
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-forest text-white font-medium">Voice Enabled</span>
                <span className={`text-[10px] px-2 py-0.5 rounded-full font-bold ${
                  buyer?.verification_status === 'VERIFIED' ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-800'
                }`}>
                  {buyer?.verification_status === 'VERIFIED' ? '✓ Verified Buyer' : 'Verification: Pending'}
                </span>
              </h4>
              <p className="text-[11px] text-gray-600 mt-0.5">
                {buyer?.preferred_crops
                  ? `Crops: ${buyer.preferred_crops} • Qty: ${buyer.required_quantities || 'Flexible'} • Capacity: ${buyer.purchasing_capacity || '—'}`
                  : 'Dictate preferred crops, required quantities, purchasing capacity, and delivery destinations.'}
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={launchBuyerVoiceUpdate}
              className="px-4 py-2 bg-forest hover:bg-forest-light text-white font-bold rounded-xl text-xs flex items-center gap-1.5 shadow-sm whitespace-nowrap"
            >
              <Mic className="w-3.5 h-3.5 text-harvest" />
              <span>Voice Demand Setup</span>
            </button>
            <button
              type="button"
              onClick={() => setShowDemandForm((s) => !s)}
              className="px-3.5 py-2 bg-white border border-forest/30 hover:bg-forest-50 text-forest font-bold rounded-xl text-xs whitespace-nowrap"
            >
              {showDemandForm ? 'Hide Demand Form' : 'Quick Edit Demands'}
            </button>
            <Link
              to="/profile"
              className="px-3 py-2 bg-white border border-gray-300 hover:bg-gray-50 text-gray-700 font-semibold rounded-xl text-xs whitespace-nowrap"
            >
              Full Profile
            </Link>
          </div>
        </div>

        {demandMsg && (
          <div className="p-2.5 rounded-xl bg-green-50 border border-green-200 text-green-800 text-xs font-bold flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-green-600" />
            <span>{demandMsg}</span>
          </div>
        )}

        {showDemandForm && (
          <form onSubmit={handleSaveDemands} className="bg-white p-4 rounded-xl border border-earth-border grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="font-bold text-gray-700">Preferred Crops to Buy</label>
                <VoiceFieldButton
                  label="Preferred Crops"
                  onTranscript={(txt) => setDemandForm((f) => ({ ...f, preferred_crops: txt }))}
                />
              </div>
              <input
                type="text"
                value={demandForm.preferred_crops}
                onChange={(e) => setDemandForm((f) => ({ ...f, preferred_crops: e.target.value }))}
                placeholder="e.g. Tomato, Onion, Basmati Rice"
                className="w-full px-3 py-1.5 rounded-lg border border-gray-300"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="font-bold text-gray-700">Required Quantities</label>
                <VoiceFieldButton
                  label="Required Quantities"
                  onTranscript={(txt) => setDemandForm((f) => ({ ...f, required_quantities: txt }))}
                />
              </div>
              <input
                type="text"
                value={demandForm.required_quantities}
                onChange={(e) => setDemandForm((f) => ({ ...f, required_quantities: e.target.value }))}
                placeholder="e.g. 100 Quintals / week"
                className="w-full px-3 py-1.5 rounded-lg border border-gray-300"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="font-bold text-gray-700">Purchasing Capacity</label>
                <VoiceFieldButton
                  label="Purchasing Capacity"
                  onTranscript={(txt) => setDemandForm((f) => ({ ...f, purchasing_capacity: txt }))}
                />
              </div>
              <input
                type="text"
                value={demandForm.purchasing_capacity}
                onChange={(e) => setDemandForm((f) => ({ ...f, purchasing_capacity: e.target.value }))}
                placeholder="e.g. ₹15 Lakhs / month"
                className="w-full px-3 py-1.5 rounded-lg border border-gray-300"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="font-bold text-gray-700">Delivery Destinations</label>
                <VoiceFieldButton
                  label="Delivery Locations"
                  onTranscript={(txt) => setDemandForm((f) => ({ ...f, delivery_locations: txt }))}
                />
              </div>
              <input
                type="text"
                value={demandForm.delivery_locations}
                onChange={(e) => setDemandForm((f) => ({ ...f, delivery_locations: e.target.value }))}
                placeholder="e.g. Bengaluru APMC, Mysuru"
                className="w-full px-3 py-1.5 rounded-lg border border-gray-300"
              />
            </div>

            <div className="sm:col-span-2 flex justify-end gap-2 pt-1">
              <button
                type="submit"
                disabled={demandSaving}
                className="px-4 py-2 rounded-xl bg-forest text-white font-bold text-xs hover:bg-forest-light flex items-center gap-1.5"
              >
                <Save className="w-3.5 h-3.5" />
                <span>{demandSaving ? 'Saving...' : 'Save Buying Demands'}</span>
              </button>
            </div>
          </form>
        )}
      </div>

      {/* My Purchases Section via Cashfree */}
      <div id="my-purchases">
        <BuyerPurchasesSection />
      </div>

      {/* Document Verification Section */}
      <DocumentVerificationCard />

      {/* Recent Bids Table */}
      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        <div className="p-4 border-b border-earth-border flex items-center justify-between">
          <h3 className="text-sm font-bold text-gray-900 flex items-center gap-1.5">
            <Gavel className="w-4 h-4 text-forest" />
            Your Recent Bids
          </h3>
          <Link to="/buyer/bids" className="text-xs font-bold text-forest hover:underline">
            View All Bids →
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
              <tr>
                <th className="py-2.5 px-4 font-bold">Produce</th>
                <th className="py-2.5 px-4 font-bold">Farmer</th>
                <th className="py-2.5 px-4 font-bold text-forest">Your Bid</th>
                <th className="py-2.5 px-4 font-bold">Total Commitment</th>
                <th className="py-2.5 px-4 font-bold">Status</th>
                <th className="py-2.5 px-4 font-bold text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {recent_bids?.map((b) => (
                <tr key={b.id} className="hover:bg-earth-subtle/30 transition-colors">
                  <td className="py-3 px-4 font-bold text-gray-900">{b.crop_name}</td>
                  <td className="py-3 px-4 text-gray-600">{b.farmer_name}</td>
                  <td className="py-3 px-4 font-black text-forest">₹{b.bid_amount.toLocaleString()}</td>
                  <td className="py-3 px-4 font-semibold text-gray-800">₹{b.total_bid_amount.toLocaleString()}</td>
                  <td className="py-3 px-4">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        b.status === 'ACCEPTED'
                          ? 'bg-green-100 text-green-800'
                          : b.status === 'REJECTED'
                          ? 'bg-red-100 text-red-800'
                          : 'bg-emerald-100 text-emerald-800'
                      }`}
                    >
                      {b.status}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-right">
                    <Link
                      to={`/buyer/listings/${b.listing_id}`}
                      className="text-xs text-forest font-bold hover:underline"
                    >
                      View Auction Room →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default BuyerDashboard;
