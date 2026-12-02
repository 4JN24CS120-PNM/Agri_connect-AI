import React, { useState, useEffect } from 'react';
import { Package, Gavel, IndianRupee, Award, Warehouse, Truck } from 'lucide-react';
import AnalyticsShell from '../../components/analytics/AnalyticsShell';
import { analyticsService } from '../../services/analyticsService';

export default function FarmerAnalytics() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadAnalytics = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await analyticsService.getFarmerAnalytics();
      setData(res);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load farmer analytics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics();
  }, []);

  const summary = data?.summary || {};
  const cropBreakdown = data?.crop_breakdown || [];
  const recentTx = data?.recent_transactions || [];

  const kpis = [
    {
      label: 'Total Crop Listings',
      value: summary.total_listings ?? 0,
      hint: `${summary.open_listings ?? 0} Open • ${summary.closed_listings ?? 0} Closed`,
      icon: Package,
      iconClass: 'bg-green-50 text-green-700',
    },
    {
      label: 'Bids Received',
      value: summary.total_bids_received ?? 0,
      hint: `${summary.active_bids ?? 0} Active • ${summary.accepted_bids ?? 0} Accepted`,
      icon: Gavel,
      iconClass: 'bg-amber-50 text-amber-700',
    },
    {
      label: 'Realized Sales Revenue',
      value: `₹${Number(summary.total_revenue || 0).toLocaleString()}`,
      hint: `Paid: ₹${Number(summary.paid_revenue || 0).toLocaleString()} • Qty Sold: ${summary.total_quantity_sold ?? 0}`,
      icon: IndianRupee,
      iconClass: 'bg-emerald-50 text-emerald-700',
    },
    {
      label: 'Loyalty Points Balance',
      value: `${summary.reward_points_balance ?? 0} pts`,
      hint: `Storage bookings: ${summary.storage_bookings_count ?? 0} • Freight reqs: ${summary.transport_requests_count ?? 0}`,
      icon: Award,
      iconClass: 'bg-yellow-50 text-yellow-700',
    },
  ];

  return (
    <AnalyticsShell
      badge="FARMER ANALYTICS"
      title="Farmer Sales & Crop Performance Analysis"
      subtitle="Live performance across your crop listings, competitive buyer bids, sales revenue, and logistics usage."
      dashboardPath="/farmer/dashboard"
      loading={loading}
      error={error}
      onRetry={loadAnalytics}
      kpis={kpis}
      chartTitle="Revenue & Bid Volume by Crop"
      chartData={cropBreakdown}
      chartXKey="crop_name"
      chartBars={[
        { dataKey: 'revenue', name: 'Revenue (₹)', fill: '#1b4332' },
        { dataKey: 'highest_bid', name: 'Highest Bid / Unit (₹)', fill: '#d97706' },
      ]}
      emptyChartText="No crop listings recorded yet. Publish a crop listing to view live crop performance."
    >
      {/* Auxiliary Logistics & Storage Summary */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm flex items-center justify-between">
          <div>
            <span className="text-xs font-semibold text-gray-500">Cold Storage Bookings</span>
            <div className="text-xl font-black text-gray-900 mt-1">{summary.storage_bookings_count ?? 0}</div>
          </div>
          <Warehouse className="w-7 h-7 text-forest/70" />
        </div>
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm flex items-center justify-between">
          <div>
            <span className="text-xs font-semibold text-gray-500">Transport Requests Created</span>
            <div className="text-xl font-black text-gray-900 mt-1">{summary.transport_requests_count ?? 0}</div>
          </div>
          <Truck className="w-7 h-7 text-forest/70" />
        </div>
      </div>

      {/* Crop Breakdown Table */}
      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        <div className="p-4 border-b border-earth-border">
          <h3 className="text-sm font-bold text-gray-900">Per-Crop Listing & Sales Breakdown</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
              <tr>
                <th className="py-2.5 px-4 font-bold">Crop</th>
                <th className="py-2.5 px-4 font-bold">Listings</th>
                <th className="py-2.5 px-4 font-bold">Listed Qty</th>
                <th className="py-2.5 px-4 font-bold">Sold Qty</th>
                <th className="py-2.5 px-4 font-bold">Bids</th>
                <th className="py-2.5 px-4 font-bold">Avg Expected</th>
                <th className="py-2.5 px-4 font-bold">Highest Bid</th>
                <th className="py-2.5 px-4 font-bold text-right">Revenue</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {cropBreakdown.length === 0 ? (
                <tr>
                  <td colSpan="8" className="py-8 text-center text-gray-500">
                    No crop analytics data available yet.
                  </td>
                </tr>
              ) : (
                cropBreakdown.map((c) => (
                  <tr key={c.crop_name} className="hover:bg-earth-subtle/30">
                    <td className="py-3 px-4 font-bold text-gray-900">{c.crop_name}</td>
                    <td className="py-3 px-4">{c.listings_count}</td>
                    <td className="py-3 px-4">{c.listed_quantity}</td>
                    <td className="py-3 px-4">{c.sold_quantity}</td>
                    <td className="py-3 px-4">{c.bids_count}</td>
                    <td className="py-3 px-4">₹{Number(c.avg_expected_price).toLocaleString()}</td>
                    <td className="py-3 px-4 font-bold text-forest">
                      {c.highest_bid > 0 ? `₹${Number(c.highest_bid).toLocaleString()}` : '—'}
                    </td>
                    <td className="py-3 px-4 text-right font-black text-forest">
                      ₹{Number(c.revenue).toLocaleString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recent Sales Transactions */}
      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        <div className="p-4 border-b border-earth-border">
          <h3 className="text-sm font-bold text-gray-900">Recent Sale Transactions</h3>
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
              {recentTx.length === 0 ? (
                <tr>
                  <td colSpan="6" className="py-8 text-center text-gray-500">
                    No sales recorded yet.
                  </td>
                </tr>
              ) : (
                recentTx.map((t) => (
                  <tr key={t.id} className="hover:bg-earth-subtle/30">
                    <td className="py-3 px-4 font-mono font-bold text-gray-800">{t.order_number}</td>
                    <td className="py-3 px-4 font-semibold">{t.crop_name}</td>
                    <td className="py-3 px-4">{t.quantity} {t.unit}</td>
                    <td className="py-3 px-4 font-bold text-forest">₹{Number(t.total_amount).toLocaleString()}</td>
                    <td className="py-3 px-4">{t.payment_status}</td>
                    <td className="py-3 px-4">{t.delivery_status}</td>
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
