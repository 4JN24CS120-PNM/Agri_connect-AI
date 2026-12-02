import React, { useState, useEffect } from 'react';
import { Warehouse, Gauge, CalendarCheck, IndianRupee } from 'lucide-react';
import AnalyticsShell from '../../components/analytics/AnalyticsShell';
import { analyticsService } from '../../services/analyticsService';

export default function WarehouseAnalytics() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadAnalytics = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await analyticsService.getWarehouseAnalytics();
      setData(res);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load warehouse analytics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics();
  }, []);

  const summary = data?.summary || {};
  const facilities = data?.facilities_breakdown || [];
  const cropBreakdown = data?.crop_breakdown || [];
  const recentBookings = data?.recent_bookings || [];

  const kpis = [
    {
      label: 'Managed Facilities',
      value: summary.total_facilities ?? 0,
      hint: `${summary.active_facilities ?? 0} Active • Avg ₹${summary.avg_daily_rate_per_quintal ?? 0}/qtl/day`,
      icon: Warehouse,
      iconClass: 'bg-emerald-50 text-emerald-700',
    },
    {
      label: 'Capacity Utilization',
      value: `${summary.utilization_percent ?? 0}%`,
      hint: `${summary.occupied_capacity_tonnes ?? 0} / ${summary.total_capacity_tonnes ?? 0} Tonnes occupied`,
      icon: Gauge,
      iconClass: 'bg-blue-50 text-blue-700',
    },
    {
      label: 'Storage Bookings',
      value: summary.total_bookings ?? 0,
      hint: `${summary.active_bookings ?? 0} Active • ${summary.total_stored_quintals ?? 0} qtl stored`,
      icon: CalendarCheck,
      iconClass: 'bg-amber-50 text-amber-700',
    },
    {
      label: 'Estimated Storage Revenue',
      value: `₹${Number(summary.estimated_revenue || 0).toLocaleString()}`,
      hint: `Completed: ${summary.completed_bookings ?? 0} • Cancelled: ${summary.cancelled_bookings ?? 0}`,
      icon: IndianRupee,
      iconClass: 'bg-green-50 text-green-700',
    },
  ];

  return (
    <AnalyticsShell
      badge="WAREHOUSE ANALYTICS"
      title="Warehouse Capacity & Storage Utilization Analysis"
      subtitle="Monitor facility occupancy, available cold storage capacity, stored crop mix, and booking revenue."
      dashboardPath="/storage/dashboard"
      loading={loading}
      error={error}
      onRetry={loadAnalytics}
      kpis={kpis}
      chartTitle="Facility Capacity Breakdown (Tonnes)"
      chartData={facilities}
      chartXKey="name"
      chartBars={[
        { dataKey: 'occupied_capacity_tonnes', name: 'Occupied (Tonnes)', fill: '#1b4332' },
        { dataKey: 'available_capacity_tonnes', name: 'Available (Tonnes)', fill: '#52b788' },
      ]}
      emptyChartText="No storage facilities registered yet. Add a warehouse facility from your dashboard to track utilization."
    >
      {/* Facilities Breakdown */}
      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        <div className="p-4 border-b border-earth-border">
          <h3 className="text-sm font-bold text-gray-900">Facility Utilization & Revenue</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
              <tr>
                <th className="py-2.5 px-4 font-bold">Facility</th>
                <th className="py-2.5 px-4 font-bold">Type</th>
                <th className="py-2.5 px-4 font-bold">Location</th>
                <th className="py-2.5 px-4 font-bold">Occupied / Total (T)</th>
                <th className="py-2.5 px-4 font-bold">Utilization</th>
                <th className="py-2.5 px-4 font-bold">Bookings</th>
                <th className="py-2.5 px-4 font-bold text-right">Est. Revenue</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {facilities.length === 0 ? (
                <tr>
                  <td colSpan="7" className="py-8 text-center text-gray-500">
                    No facilities recorded yet.
                  </td>
                </tr>
              ) : (
                facilities.map((f) => (
                  <tr key={f.id} className="hover:bg-earth-subtle/30">
                    <td className="py-3 px-4 font-bold text-gray-900">{f.name}</td>
                    <td className="py-3 px-4">{f.facility_type}</td>
                    <td className="py-3 px-4 text-gray-600">{f.location}</td>
                    <td className="py-3 px-4">{f.occupied_capacity_tonnes} / {f.total_capacity_tonnes}</td>
                    <td className="py-3 px-4 font-bold text-forest">{f.utilization_percent}%</td>
                    <td className="py-3 px-4">{f.bookings_count}</td>
                    <td className="py-3 px-4 text-right font-black text-forest">
                      ₹{Number(f.revenue).toLocaleString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Stored Crops & Recent Bookings */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
          <div className="p-4 border-b border-earth-border">
            <h3 className="text-sm font-bold text-gray-900">Stored Produce Mix</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
                <tr>
                  <th className="py-2.5 px-4 font-bold">Crop</th>
                  <th className="py-2.5 px-4 font-bold">Bookings</th>
                  <th className="py-2.5 px-4 font-bold">Qty (qtl)</th>
                  <th className="py-2.5 px-4 font-bold text-right">Revenue</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {cropBreakdown.length === 0 ? (
                  <tr>
                    <td colSpan="4" className="py-8 text-center text-gray-500">
                      No stored crop bookings yet.
                    </td>
                  </tr>
                ) : (
                  cropBreakdown.map((c) => (
                    <tr key={c.crop_name} className="hover:bg-earth-subtle/30">
                      <td className="py-3 px-4 font-bold text-gray-900">{c.crop_name}</td>
                      <td className="py-3 px-4">{c.bookings_count}</td>
                      <td className="py-3 px-4">{c.quantity_quintals}</td>
                      <td className="py-3 px-4 text-right font-bold text-forest">
                        ₹{Number(c.estimated_revenue).toLocaleString()}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
          <div className="p-4 border-b border-earth-border">
            <h3 className="text-sm font-bold text-gray-900">Recent Storage Bookings</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
                <tr>
                  <th className="py-2.5 px-4 font-bold">Facility</th>
                  <th className="py-2.5 px-4 font-bold">Crop</th>
                  <th className="py-2.5 px-4 font-bold">Qty (qtl)</th>
                  <th className="py-2.5 px-4 font-bold">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {recentBookings.length === 0 ? (
                  <tr>
                    <td colSpan="4" className="py-8 text-center text-gray-500">
                      No bookings received yet.
                    </td>
                  </tr>
                ) : (
                  recentBookings.map((b) => (
                    <tr key={b.id} className="hover:bg-earth-subtle/30">
                      <td className="py-3 px-4 font-bold text-gray-900">{b.facility_name}</td>
                      <td className="py-3 px-4">{b.crop_name}</td>
                      <td className="py-3 px-4">{b.quantity_quintals}</td>
                      <td className="py-3 px-4 font-semibold">{b.status}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </AnalyticsShell>
  );
}
