import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Warehouse, Thermometer, ShieldCheck, Plus, CheckCircle, Clock, AlertCircle, BarChart3 } from 'lucide-react';
import api from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import DocumentVerificationCard from '../../components/verification/DocumentVerificationCard';

export default function StorageDashboard() {
  const { user, isStorage } = useAuth();
  const { t } = useLanguage();
  const [facilities, setFacilities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showAddModal, setShowAddModal] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    facility_type: 'Cold Storage',
    location: user?.location || '',
    district: user?.location || '',
    state: 'Karnataka',
    total_capacity_tonnes: '',
    available_capacity_tonnes: '',
    daily_rate_per_quintal: '',
    cold_storage_temp_celsius: '4.0',
    contact_number: user?.mobile || ''
  });

  const fetchFacilities = async () => {
    try {
      setLoading(true);
      const res = await api.get('/storage/facilities');
      setFacilities(res.data);
    } catch (err) {
      console.error('Failed to load facilities', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFacilities();
  }, []);

  const handleAddFacility = async (e) => {
    e.preventDefault();
    try {
      await api.post('/storage/facilities', {
        ...formData,
        total_capacity_tonnes: parseFloat(formData.total_capacity_tonnes),
        available_capacity_tonnes: parseFloat(formData.available_capacity_tonnes),
        daily_rate_per_quintal: parseFloat(formData.daily_rate_per_quintal),
        cold_storage_temp_celsius: parseFloat(formData.cold_storage_temp_celsius)
      });
      setShowAddModal(false);
      fetchFacilities();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to add storage facility');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-xl shadow-sm border border-emerald-100 p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="bg-emerald-100 text-emerald-800 text-xs px-2.5 py-1 rounded-full font-bold">
              ROLE: STORAGE PROVIDER
            </span>
          </div>
          <h1 className="text-2xl font-bold text-gray-900 mt-2">
            Cold Storage & Warehouse Facilities Hub
          </h1>
          <p className="text-gray-600 text-sm mt-1">
            Manage your agricultural preservation spaces, live capacity availability, temperature controls, and farmer bookings.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {isStorage && (
            <Link
              to="/warehouse/analytics"
              className="flex items-center gap-2 px-4 py-2 bg-forest hover:bg-forest-light text-white rounded-lg text-sm font-semibold shadow-sm"
            >
              <BarChart3 className="w-4 h-4 text-harvest" /> {t('nav.analysis')}
            </Link>
          )}
          <button
            onClick={() => setShowAddModal(true)}
            className="flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold shadow-sm"
          >
            <Plus className="w-4 h-4" /> Add Storage Facility
          </button>
        </div>
      </div>

      {/* Warehouse Owner Document Verification Section */}
      <DocumentVerificationCard />

      {/* Facilities Overview */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white p-5 rounded-xl border border-gray-100 shadow-sm">
          <div className="text-xs font-semibold text-gray-500 uppercase">Total Capacity Monitored</div>
          <div className="text-2xl font-black text-gray-900 mt-2">
            {facilities.reduce((acc, f) => acc + (Number(f.total_capacity_tonnes) || 0), 0).toFixed(1)}{' '}
            <span className="text-sm font-normal text-gray-600">Tonnes</span>
          </div>
          <div className="text-xs text-emerald-600 mt-1 font-medium">{facilities.length} Registered Facility(ies)</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-gray-100 shadow-sm">
          <div className="text-xs font-semibold text-gray-500 uppercase">Real-Time Available Space</div>
          <div className="text-2xl font-black text-emerald-700 mt-2">
            {facilities.reduce((acc, f) => acc + (Number(f.available_capacity_tonnes) || 0), 0).toFixed(1)}{' '}
            <span className="text-sm font-normal text-gray-600">Tonnes</span>
          </div>
          <div className="text-xs text-gray-500 mt-1">Available for immediate produce booking</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-gray-100 shadow-sm">
          <div className="text-xs font-semibold text-gray-500 uppercase">Active Cold Storage Temp</div>
          <div className="text-2xl font-black text-blue-600 mt-2 flex items-center gap-1">
            <Thermometer className="w-6 h-6" />{' '}
            {facilities.length > 0 ? `${facilities[0].cold_storage_temp_celsius ?? 4.0}°C` : 'No Facility'}
          </div>
          <div className="text-xs text-blue-600 mt-1 font-medium">Optimal for tomato, fruits, and perishable vegetables</div>
        </div>
      </div>

      {/* Facilities List */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
        <h2 className="text-lg font-bold text-gray-900 mb-4 flex items-center gap-2">
          <Warehouse className="w-5 h-5 text-emerald-600" />
          Published Warehouse Units
        </h2>

        {loading ? (
          <div className="py-12 text-center text-gray-500">Loading facilities...</div>
        ) : facilities.length === 0 ? (
          <div className="py-12 text-center text-gray-500">No facilities registered. Click "Add Storage Facility" above.</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {facilities.map((fac) => {
              const occupied = fac.total_capacity_tonnes - fac.available_capacity_tonnes;
              const percentOccupied = Math.round((occupied / fac.total_capacity_tonnes) * 100);

              return (
                <div key={fac.id} className="border border-gray-200 rounded-xl p-5 hover:border-emerald-300 transition-colors">
                  <div className="flex justify-between items-start">
                    <div>
                      <h3 className="font-bold text-gray-900 text-lg">{fac.name}</h3>
                      <p className="text-xs text-gray-500">{fac.location}, {fac.district}</p>
                    </div>
                    <span className="text-xs px-2.5 py-1 bg-blue-100 text-blue-800 rounded-full font-bold">
                      {fac.facility_type}
                    </span>
                  </div>

                  {/* Capacity Bar */}
                  <div className="mt-4">
                    <div className="flex justify-between text-xs text-gray-600 mb-1">
                      <span>Occupancy: {occupied} T / {fac.total_capacity_tonnes} T</span>
                      <span className="font-bold">{percentOccupied}%</span>
                    </div>
                    <div className="w-full bg-gray-100 rounded-full h-2.5 overflow-hidden">
                      <div
                        className="bg-emerald-600 h-2.5 rounded-full transition-all"
                        style={{ width: `${percentOccupied}%` }}
                      ></div>
                    </div>
                  </div>

                  <div className="mt-4 grid grid-cols-2 gap-2 text-xs text-gray-600 border-t border-gray-100 pt-3">
                    <div>
                      <span className="text-gray-400 block">Daily Charge:</span>
                      <span className="font-bold text-gray-800 text-sm">₹{fac.daily_rate_per_quintal}/qtl/day</span>
                    </div>
                    <div>
                      <span className="text-gray-400 block">Temperature:</span>
                      <span className="font-bold text-blue-600 text-sm">{fac.cold_storage_temp_celsius}°C Active</span>
                    </div>
                  </div>

                  <div className="mt-4 pt-3 border-t border-gray-100 flex items-center justify-between text-xs">
                    <span className="text-gray-500">Contact: {fac.contact_number}</span>
                    <span className="text-emerald-700 font-semibold flex items-center gap-1">
                      <CheckCircle className="w-3.5 h-3.5" /> Bookings Active
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Add Facility Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
            <h3 className="text-lg font-bold text-gray-900 mb-4">Register New Storage Facility</h3>
            <form onSubmit={handleAddFacility} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Facility Name</label>
                <input
                  type="text"
                  required
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Facility Type</label>
                <select
                  value={formData.facility_type}
                  onChange={(e) => setFormData({ ...formData, facility_type: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                >
                  <option>Cold Storage</option>
                  <option>Dry Warehouse</option>
                  <option>Grain Silo</option>
                  <option>Ventilated Produce Shed</option>
                </select>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Total Capacity (Tonnes)</label>
                  <input
                    type="number"
                    required
                    value={formData.total_capacity_tonnes}
                    onChange={(e) => setFormData({ ...formData, total_capacity_tonnes: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Available Capacity (Tonnes)</label>
                  <input
                    type="number"
                    required
                    value={formData.available_capacity_tonnes}
                    onChange={(e) => setFormData({ ...formData, available_capacity_tonnes: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Daily Rate (₹/quintal)</label>
                  <input
                    type="number"
                    step="0.05"
                    required
                    value={formData.daily_rate_per_quintal}
                    onChange={(e) => setFormData({ ...formData, daily_rate_per_quintal: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Storage Temp (°C)</label>
                  <input
                    type="number"
                    step="0.5"
                    value={formData.cold_storage_temp_celsius}
                    onChange={(e) => setFormData({ ...formData, cold_storage_temp_celsius: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Address & Location</label>
                <input
                  type="text"
                  required
                  value={formData.location}
                  onChange={(e) => setFormData({ ...formData, location: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold"
                >
                  Save Facility
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
