import React, { useState, useEffect } from 'react';
import { Truck, CheckCircle2, IndianRupee, Route } from 'lucide-react';
import AnalyticsShell from '../../components/analytics/AnalyticsShell';
import { analyticsService } from '../../services/analyticsService';

export default function TransportAnalytics() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadAnalytics = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await analyticsService.getTransportAnalytics();
      setData(res);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load transport analytics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics();
  }, []);

  const summary = data?.summary || {};
  const routeBreakdown = data?.route_breakdown || [];
  const recentOffers = data?.recent_offers || [];

  const kpis = [
    {
      label: 'Freight Quotes Submitted',
      value: summary.total_offers_submitted ?? 0,
      hint: `${summary.accepted_offers ?? 0} Accepted • ${summary.open_freight_requests_available ?? 0} Open loads`,
      icon: Truck,
      iconClass: 'bg-blue-50 text-blue-700',
    },
    {
      label: 'Quote Acceptance Rate',
      value: `${summary.acceptance_rate_percent ?? 0}%`,
      hint: `Pending value: ₹${Number(summary.pending_quote_value || 0).toLocaleString()}`,
      icon: CheckCircle2,
      iconClass: 'bg-emerald-50 text-emerald-700',
    },
    {
      label: 'Contracted Freight Revenue',
      value: `₹${Number(summary.contracted_revenue || 0).toLocaleString()}`,
      hint: `Avg quote: ₹${Number(summary.avg_quote_amount || 0).toLocaleString()}`,
      icon: IndianRupee,
      iconClass: 'bg-green-50 text-green-700',
    },
    {
      label: 'Contracted Distance',
      value: `${summary.total_distance_km_contracted ?? 0} km`,
      hint: `Delivered: ${summary.delivered_count ?? 0} • Avg ₹${summary.avg_rate_per_km ?? 0}/km`,
      icon: Route,
      iconClass: 'bg-amber-50 text-amber-700',
    },
  ];

  return (
    <AnalyticsShell
      badge="TRANSPORT & LOGISTICS ANALYTICS"
      title="Transport Fleet & Freight Performance Analysis"
      subtitle="Monitor carrier quote conversion, contracted corridor revenue, delivery stages, and transit incidents."
      dashboardPath="/transport/dashboard"
      loading={loading}
      error={error}
      onRetry={loadAnalytics}
      kpis={kpis}
      chartTitle="Contracted Revenue & Distance by Corridor"
      chartData={routeBreakdown}
      chartXKey="route"
      chartBars={[
        { dataKey: 'contracted_revenue', name: 'Contracted Revenue (₹)', fill: '#1b4332' },
        { dataKey: 'distance_km', name: 'Distance (km)', fill: '#d97706' },
      ]}
      emptyChartText="No freight quotes submitted yet. Quote on open freight loads to track corridor performance."
    >
      {/* Transit Health */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm">
          <span className="text-gray-500 font-semibold">In Transit Shipments</span>
          <div className="text-2xl font-black text-blue-700 mt-1">{summary.in_transit_count ?? 0}</div>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm">
          <span className="text-gray-500 font-semibold">Completed Deliveries</span>
          <div className="text-2xl font-black text-emerald-700 mt-1">{summary.delivered_count ?? 0}</div>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm">
          <span className="text-gray-500 font-semibold">Damage Incidents Reported</span>
          <div className="text-2xl font-black text-red-700 mt-1">{summary.damage_reported_count ?? 0}</div>
        </div>
      </div>

      {/* Recent Freight Quotes */}
      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        <div className="p-4 border-b border-earth-border">
          <h3 className="text-sm font-bold text-gray-900">Recent Freight Quotes & Delivery Tracking</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
              <tr>
                <th className="py-2.5 px-4 font-bold">Crop</th>
                <th className="py-2.5 px-4 font-bold">Route</th>
                <th className="py-2.5 px-4 font-bold">Distance</th>
                <th className="py-2.5 px-4 font-bold">Vehicle</th>
                <th className="py-2.5 px-4 font-bold">Quote</th>
                <th className="py-2.5 px-4 font-bold">Offer Status</th>
                <th className="py-2.5 px-4 font-bold">Tracking Stage</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {recentOffers.length === 0 ? (
                <tr>
                  <td colSpan="7" className="py-8 text-center text-gray-500">
                    No transport quotes recorded yet.
                  </td>
                </tr>
              ) : (
                recentOffers.map((o) => (
                  <tr key={o.id} className="hover:bg-earth-subtle/30">
                    <td className="py-3 px-4 font-bold text-gray-900">{o.crop_name}</td>
                    <td className="py-3 px-4 text-gray-700">{o.route}</td>
                    <td className="py-3 px-4">{o.distance_km} km</td>
                    <td className="py-3 px-4">{o.vehicle_type}</td>
                    <td className="py-3 px-4 font-bold text-forest">₹{Number(o.quote_amount).toLocaleString()}</td>
                    <td className="py-3 px-4 font-semibold">{o.status}</td>
                    <td className="py-3 px-4">{o.tracking_stage}</td>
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
