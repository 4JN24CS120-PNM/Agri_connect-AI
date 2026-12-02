import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import api from '../../services/api';
import {
  Award,
  Gift,
  CheckCircle2,
  Sparkles,
  ArrowRight,
  TrendingUp,
  ShieldCheck,
  History,
  Wrench
} from 'lucide-react';

const FarmerRewards = () => {
  const { user } = useAuth();
  const { t } = useLanguage();

  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchRewards();
  }, []);

  const fetchRewards = async () => {
    try {
      const res = await api.get('/rewards/summary');
      setSummary(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64 text-sm text-gray-500">
        Loading rewards balance...
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="bg-gradient-to-r from-forest to-forest-light text-white p-6 sm:p-8 rounded-2xl shadow-lg relative overflow-hidden">
        <div className="max-w-xl relative z-10">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-forest-900 text-harvest text-xs font-bold mb-3">
            <Award className="w-4 h-4 text-harvest" />
            AgriConnect Loyalty Rewards Program
          </div>
          <h1 className="text-2xl sm:text-3xl font-black tracking-tight">
            {t('rewards.title')}
          </h1>
          <p className="text-xs sm:text-sm text-gray-200 mt-1 leading-relaxed">
            Earn loyalty points for every published crop listing and completed buyer trade. Redeem for equipment discounts, high-yield seeds and fertilizer supplies.
          </p>
        </div>
      </div>

      {/* Points Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {/* Available Points */}
        <div className="bg-white p-5 rounded-2xl border-2 border-forest shadow-sm text-center">
          <span className="text-xs font-bold text-gray-500 uppercase">{t('rewards.available')}</span>
          <div className="text-4xl font-black text-forest mt-2">
            {summary?.available_points || 0}
            <span className="text-sm font-semibold text-gray-400 ml-1">pts</span>
          </div>
          <p className="text-[11px] text-emerald-700 font-bold mt-1">Ready to redeem at equipment store</p>
          <Link
            to="/equipment"
            className="mt-3 inline-flex items-center gap-1 px-4 py-1.5 bg-forest text-white rounded-xl text-xs font-bold hover:bg-forest-light"
          >
            Redeem Now <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        {/* Total Earned */}
        <div className="bg-white p-5 rounded-2xl border border-earth-border shadow-sm text-center">
          <span className="text-xs font-bold text-gray-500 uppercase">{t('rewards.total_earned')}</span>
          <div className="text-3xl font-black text-gray-900 mt-2">
            {summary?.total_points || 0}
          </div>
          <p className="text-[11px] text-gray-500 mt-1">Lifetime loyalty points issued</p>
        </div>

        {/* Total Redeemed */}
        <div className="bg-white p-5 rounded-2xl border border-earth-border shadow-sm text-center">
          <span className="text-xs font-bold text-gray-500 uppercase">{t('rewards.redeemed')}</span>
          <div className="text-3xl font-black text-amber-700 mt-2">
            {summary?.redeemed_points || 0}
          </div>
          <p className="text-[11px] text-gray-500 mt-1">Points redeemed on equipment savings</p>
        </div>
      </div>

      {/* How to Earn Points Section */}
      <div className="bg-white p-6 rounded-2xl border border-earth-border shadow-sm space-y-4">
        <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-forest" />
          {t('rewards.how_it_works')}
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div className="p-4 rounded-xl bg-forest-50/70 border border-forest-100 space-y-1.5">
            <div className="w-8 h-8 rounded-lg bg-forest text-white font-bold flex items-center justify-center text-xs">
              +50
            </div>
            <h4 className="font-bold text-gray-900">Profile Completion</h4>
            <p className="text-gray-600 text-[11px] leading-relaxed">
              Awarded once upon verifying your farmer profile, crop preferences and location.
            </p>
          </div>

          <div className="p-4 rounded-xl bg-forest-50/70 border border-forest-100 space-y-1.5">
            <div className="w-8 h-8 rounded-lg bg-leaf text-forest font-bold flex items-center justify-center text-xs">
              +20
            </div>
            <h4 className="font-bold text-gray-900">Publish Produce Listing</h4>
            <p className="text-gray-600 text-[11px] leading-relaxed">
              Awarded each time you publish an accurate crop harvest listing for buyer bidding.
            </p>
          </div>

          <div className="p-4 rounded-xl bg-forest-50/70 border border-forest-100 space-y-1.5">
            <div className="w-8 h-8 rounded-lg bg-harvest text-forest font-bold flex items-center justify-center text-xs">
              +100
            </div>
            <h4 className="font-bold text-gray-900">Completed Direct Trade</h4>
            <p className="text-gray-600 text-[11px] leading-relaxed">
              Awarded upon successfully accepting a winning bid and generating an official receipt.
            </p>
          </div>
        </div>

        <div className="p-3 bg-amber-50 rounded-xl border border-amber-200 text-amber-900 text-xs flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-amber-700 flex-shrink-0" />
          <span>
            <strong>Important Policy:</strong> Reward points are platform loyalty credits, not loans or financial cash credit. Points hold value strictly for equipment store discount redemptions.
          </span>
        </div>
      </div>

      {/* Rewards Ledger History */}
      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        <div className="p-4 border-b border-earth-border flex items-center justify-between">
          <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2">
            <History className="w-4 h-4 text-forest" />
            Reward Points Ledger
          </h3>
          <span className="text-xs text-gray-500 font-semibold">{summary?.history?.length || 0} Transactions</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
              <tr>
                <th className="py-2.5 px-4 font-bold">Activity Type</th>
                <th className="py-2.5 px-4 font-bold">Description</th>
                <th className="py-2.5 px-4 font-bold text-right">Points</th>
                <th className="py-2.5 px-4 font-bold text-center">Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {summary?.history?.length === 0 ? (
                <tr>
                  <td colSpan="4" className="py-8 text-center text-gray-500">
                    No reward points recorded yet.
                  </td>
                </tr>
              ) : (
                summary?.history?.map((entry) => (
                  <tr key={entry.id} className="hover:bg-earth-subtle/30 transition-colors">
                    <td className="py-3 px-4 font-bold text-gray-900">
                      <span className="px-2 py-0.5 rounded bg-gray-100 text-[10px]">
                        {entry.activity_type}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-gray-700">
                      {entry.description}
                    </td>
                    <td
                      className={`py-3 px-4 font-black text-right ${
                        entry.points > 0 ? 'text-green-700' : 'text-red-700'
                      }`}
                    >
                      {entry.points > 0 ? `+${entry.points}` : entry.points} pts
                    </td>
                    <td className="py-3 px-4 text-center text-gray-500 text-[11px]">
                      {new Date(entry.created_at).toLocaleDateString()}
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

export default FarmerRewards;
