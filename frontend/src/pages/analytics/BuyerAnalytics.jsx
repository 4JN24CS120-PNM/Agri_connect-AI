import React, { useState, useEffect } from 'react';
import { Gavel, IndianRupee, ShoppingBag, TrendingUp } from 'lucide-react';
import AnalyticsShell from '../../components/analytics/AnalyticsShell';
import { analyticsService } from '../../services/analyticsService';

export default function BuyerAnalytics() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadAnalytics = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await analyticsService.getBuyerAnalytics();
      setData(res);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load buyer analytics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics();
  }, []);

  const summary = data?.summary || {};
  const cropBreakdown = data?.crop_breakdown || [];
  const recentOrders = data?.recent_orders || [];

  const kpis = [
    {
      label: 'Total Bids Placed',
      value: summary.total_bids_placed ?? 0,
      hint: `${summary.active_bids ?? 0} Active • ${summary.accepted_bids ?? 0} Won`,
      icon: Gavel,
      iconClass: 'bg-amber-50 text-amber-700',
    },
    {
      label: 'Auction Win Rate',
      value: `${summary.win_rate_percent ?? 0}%`,
      hint: `Active commitment: ₹${Number(summary.active_bid_commitment || 0).toLocaleString()}`,
      icon: TrendingUp,
      iconClass: 'bg-emerald-50 text-emerald-700',
    },
    {
      label: 'Total Procurement Spend',
      value: `₹${Number(summary.total_spend || 0).toLocaleString()}`,
      hint: `Paid: ₹${Number(summary.paid_spend || 0).toLocaleString()}`,
      icon: IndianRupee,
      iconClass: 'bg-green-50 text-green-700',
    },
    {
      label: 'Volume Purchased',
      value: summary.total_quantity_purchased ?? 0,
      hint: `${summary.total_orders ?? 0} Orders • Avg ₹${Number(summary.avg_purchase_price || 0).toLocaleString()}/unit`,
      icon: ShoppingBag,
      iconClass: 'bg-blue-50 text-blue-700',
    },
  ];

  return (
    <AnalyticsShell
      badge="BUYER ANALYTICS"
      title="Buyer Procurement & Bidding Analysis"
      subtitle="Track your auction win rate, active bid commitments, crop-wise spend, and order fulfillment."
      dashboardPath="/buyer/dashboard"
      loading={loading}
      error={error}
      onRetry={loadAnalytics}
      kpis={kpis}
      chartTitle="Spend & Average Bid Price by Crop"
      chartData={cropBreakdown}
      chartXKey="crop_name"
      chartBars={[
        { dataKey: 'total_spend', name: 'Total Spend (₹)', fill: '#1b4332' },
        { dataKey: 'avg_bid_price', name: 'Avg Bid / Unit (₹)', fill: '#0284c7' },
      ]}
      emptyChartText="No bids or crop purchases recorded yet. Place a bid in the marketplace to see live procurement analytics."
    >
      {/* Crop Breakdown Table */}
      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        <div className="p-4 border-b border-earth-border">
          <h3 className="text-sm font-bold text-gray-900">Procurement Breakdown by Crop</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
              <tr>
                <th className="py-2.5 px-4 font-bold">Crop</th>
                <th className="py-2.5 px-4 font-bold">Bids Placed</th>
                <th className="py-2.5 px-4 font-bold">Accepted</th>
                <th className="py-2.5 px-4 font-bold">Avg Bid / Unit</th>
                <th className="py-2.5 px-4 font-bold">Orders</th>
                <th className="py-2.5 px-4 font-bold">Qty Purchased</th>
                <th className="py-2.5 px-4 font-bold text-right">Total Spend</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {cropBreakdown.length === 0 ? (
                <tr>
                  <td colSpan="7" className="py-8 text-center text-gray-500">
                    No crop procurement data available yet.
                  </td>
                </tr>
              ) : (
                cropBreakdown.map((c) => (
                  <tr key={c.crop_name} className="hover:bg-earth-subtle/30">
                    <td className="py-3 px-4 font-bold text-gray-900">{c.crop_name}</td>
                    <td className="py-3 px-4">{c.bids_placed}</td>
                    <td className="py-3 px-4">{c.accepted_bids}</td>
                    <td className="py-3 px-4">₹{Number(c.avg_bid_price).toLocaleString()}</td>
                    <td className="py-3 px-4">{c.orders_count}</td>
                    <td className="py-3 px-4">{c.quantity_purchased}</td>
                    <td className="py-3 px-4 text-right font-black text-forest">
                      ₹{Number(c.total_spend).toLocaleString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recent Orders */}
      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        <div className="p-4 border-b border-earth-border">
          <h3 className="text-sm font-bold text-gray-900">Recent Procurement Orders</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
              <tr>
                <th className="py-2.5 px-4 font-bold">Order / Receipt</th>
                <th className="py-2.5 px-4 font-bold">Crop</th>
                <th className="py-2.5 px-4 font-bold">Quantity</th>
                <th className="py-2.5 px-4 font-bold">Total Amount</th>
                <th className="py-2.5 px-4 font-bold">Payment</th>
                <th className="py-2.5 px-4 font-bold">Delivery</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {recentOrders.length === 0 ? (
                <tr>
                  <td colSpan="6" className="py-8 text-center text-gray-500">
                    No procurement orders recorded yet.
                  </td>
                </tr>
              ) : (
                recentOrders.map((o) => (
                  <tr key={o.id} className="hover:bg-earth-subtle/30">
                    <td className="py-3 px-4 font-mono font-bold text-gray-800">{o.order_number}</td>
                    <td className="py-3 px-4 font-semibold">{o.crop_name}</td>
                    <td className="py-3 px-4">{o.quantity} {o.unit}</td>
                    <td className="py-3 px-4 font-bold text-forest">₹{Number(o.total_amount).toLocaleString()}</td>
                    <td className="py-3 px-4">{o.payment_status}</td>
                    <td className="py-3 px-4">{o.delivery_status}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </AnalyticsShell>
  );
}
