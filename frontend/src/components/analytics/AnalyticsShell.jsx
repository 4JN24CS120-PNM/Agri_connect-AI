import React from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, ArrowLeft, BarChart3, RefreshCw } from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';

export default function AnalyticsShell({
  badge,
  title,
  subtitle,
  dashboardPath,
  loading,
  error,
  onRetry,
  kpis = [],
  chartTitle,
  chartData = [],
  chartXKey,
  chartBars = [],
  emptyChartText = 'No activity recorded yet to visualize.',
  children,
}) {
  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[360px] text-gray-500 text-sm">
        <div className="w-8 h-8 border-4 border-forest border-t-transparent rounded-full animate-spin mb-3" />
        <span>Loading analytics...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-xl mx-auto my-8 bg-red-50 border border-red-200 rounded-2xl p-6 text-center space-y-3">
        <AlertCircle className="w-10 h-10 text-red-600 mx-auto" />
        <h2 className="text-base font-bold text-red-900">Unable to Load Analytics</h2>
        <p className="text-xs text-red-700">{error}</p>
        <div className="flex justify-center gap-3 pt-2">
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="px-4 py-2 rounded-xl bg-red-600 text-white text-xs font-bold hover:bg-red-700 inline-flex items-center gap-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Retry
            </button>
          )}
          <Link
            to={dashboardPath}
            className="px-4 py-2 rounded-xl bg-white border border-gray-300 text-gray-700 text-xs font-bold hover:bg-gray-50 inline-flex items-center gap-1.5"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> Back to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="bg-gradient-to-r from-forest to-forest-light text-white p-6 rounded-2xl shadow-lg flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-forest-900/70 text-harvest text-xs font-bold mb-2">
            <BarChart3 className="w-3.5 h-3.5" />
            {badge}
          </div>
          <h1 className="text-2xl font-black tracking-tight">{title}</h1>
          <p className="text-xs text-gray-200 mt-1">{subtitle}</p>
        </div>
        <div className="flex items-center gap-2">
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="px-3.5 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-white text-xs font-bold inline-flex items-center gap-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Refresh
            </button>
          )}
          <Link
            to={dashboardPath}
            className="px-4 py-2 rounded-xl bg-harvest text-forest text-xs font-black hover:bg-harvest-light inline-flex items-center gap-1.5"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> My Dashboard
          </Link>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {kpis.map((item) => {
          const Icon = item.icon;
          return (
            <div key={item.label} className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm">
              <div className="flex items-center justify-between text-gray-500 mb-2">
                <span className="text-xs font-semibold">{item.label}</span>
                {Icon && (
                  <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${item.iconClass || 'bg-forest-50 text-forest'}`}>
                    <Icon className="w-4 h-4" />
                  </div>
                )}
              </div>
              <div className="text-2xl font-black text-gray-900">{item.value}</div>
              {item.hint && <p className="text-[11px] text-gray-500 mt-1">{item.hint}</p>}
            </div>
          );
        })}
      </div>

      {/* Primary Chart */}
      {chartTitle && (
        <div className="bg-white p-5 rounded-2xl border border-earth-border shadow-sm space-y-4">
          <h2 className="text-sm font-bold text-gray-900">{chartTitle}</h2>
          {chartData.length === 0 ? (
            <div className="py-10 text-center text-xs text-gray-500 bg-earth-subtle/20 rounded-xl border border-dashed border-gray-200">
              {emptyChartText}
            </div>
          ) : (
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis dataKey={chartXKey} tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: '12px' }} />
                  {chartBars.map((bar) => (
                    <Bar
                      key={bar.dataKey}
                      dataKey={bar.dataKey}
                      name={bar.name}
                      fill={bar.fill}
                      radius={[6, 6, 0, 0]}
                    />
                  ))}
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      )}

      {children}
    </div>
  );
}
