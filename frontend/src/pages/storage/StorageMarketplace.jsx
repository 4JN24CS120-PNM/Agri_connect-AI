import React, { useState, useEffect } from 'react';
import { Warehouse, Thermometer, ShieldCheck, Calendar, CheckCircle, Clock, MapPin } from 'lucide-react';
import api from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import VoiceFieldButton from '../../components/voice/VoiceFieldButton';

export default function StorageMarketplace() {
  const { user } = useAuth();
  const [facilities, setFacilities] = useState([]);
  const [userBookings, setUserBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [bookModal, setBookModal] = useState(null);
  const [actionMsg, setActionMsg] = useState('');

  const [bookingForm, setBookingForm] = useState({
    crop_name: '',
    quantity_quintals: '',
    start_date: new Date().toISOString().split('T')[0],
    duration_days: ''
  });

  const fetchData = async () => {
    try {
      setLoading(true);
      const [facRes, bookRes] = await Promise.all([
        api.get('/storage/facilities'),
        user ? api.get('/storage/bookings/farmer').catch(() => ({ data: [] })) : Promise.resolve({ data: [] })
      ]);
      setFacilities(facRes.data);
      setUserBookings(bookRes.data);
    } catch (err) {
      console.error('Failed to load storage data', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [user]);

  const handleBook = async (e) => {
    e.preventDefault();
    try {
      await api.post('/storage/bookings', {
        facility_id: bookModal.id,
        crop_name: bookingForm.crop_name,
        quantity_quintals: parseFloat(bookingForm.quantity_quintals),
        start_date: bookingForm.start_date,
        duration_days: parseInt(bookingForm.duration_days)
      });
      setActionMsg(`Storage space reserved at ${bookModal.name}! Confirmation receipt issued.`);
      setBookModal(null);
      fetchData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to book storage slot');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-xl shadow-sm border border-emerald-100 p-6">
        <div className="flex items-center gap-2">
          <span className="bg-emerald-100 text-emerald-800 text-xs px-2.5 py-1 rounded-full font-bold">
            MODULE 4 & 18: PREVENT POST-HARVEST SPOILAGE
          </span>
          <span className="bg-blue-100 text-blue-800 text-xs px-2.5 py-1 rounded-full font-medium">
            Live Warehouse Capacity Network
          </span>
        </div>
        <h1 className="text-2xl font-bold text-gray-900 mt-2">
          Cold Storage & Warehouse Booking Network
        </h1>
        <p className="text-gray-600 text-sm mt-1">
          Prevent distress selling during market gluts. Secure temperature-controlled cold chain space or dry grain silos with daily micro-billing.
        </p>
      </div>

      {actionMsg && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 px-4 py-3 rounded-lg flex items-center justify-between">
          <span className="text-sm font-medium">{actionMsg}</span>
          <button onClick={() => setActionMsg('')} className="text-xs font-bold text-emerald-600 hover:underline">
            Dismiss
          </button>
        </div>
      )}

      {/* Facilities Grid */}
      <div>
        <h2 className="text-lg font-bold text-gray-900 mb-4 flex items-center gap-2">
          <Warehouse className="w-5 h-5 text-emerald-600" /> Available Warehouses & Cold Chains
        </h2>

        {loading ? (
          <div className="py-12 text-center text-gray-500">Scanning regional cold chains...</div>
        ) : facilities.length === 0 ? (
          <div className="py-12 text-center text-gray-500">No storage facilities found.</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {facilities.map((fac) => {
              const occupied = fac.total_capacity_tonnes - fac.available_capacity_tonnes;
              const percentOccupied = Math.round((occupied / fac.total_capacity_tonnes) * 100);

              return (
                <div key={fac.id} className="bg-white rounded-xl border border-gray-200 p-6 shadow-sm hover:border-emerald-300 transition-colors">
                  <div className="flex justify-between items-start">
                    <div>
                      <h3 className="font-bold text-gray-900 text-lg">{fac.name}</h3>
                      <p className="text-xs text-gray-500 flex items-center gap-1 mt-1">
                        <MapPin className="w-3.5 h-3.5 text-emerald-600" />
                        {fac.location}, {fac.district}, {fac.state}
                      </p>
                    </div>
                    <span className="text-xs px-2.5 py-1 bg-blue-100 text-blue-800 font-bold rounded-full">
                      {fac.facility_type}
                    </span>
                  </div>

                  {/* Occupancy bar */}
                  <div className="mt-4">
                    <div className="flex justify-between text-xs text-gray-600 mb-1">
                      <span>Available: <strong className="text-emerald-700">{fac.available_capacity_tonnes} T</strong> of {fac.total_capacity_tonnes} T</span>
                      <span className="font-semibold">{percentOccupied}% Occupied</span>
                    </div>
                    <div className="w-full bg-gray-100 rounded-full h-2">
                      <div className="bg-emerald-600 h-2 rounded-full" style={{ width: `${percentOccupied}%` }}></div>
                    </div>
                  </div>

                  <div className="mt-4 grid grid-cols-2 gap-3 text-xs bg-gray-50 p-3 rounded-lg">
                    <div>
                      <span className="text-gray-500 block">Daily Charge:</span>
                      <span className="font-bold text-gray-900 text-sm">₹{fac.daily_rate_per_quintal} / qtl / day</span>
                    </div>
                    <div>
                      <span className="text-gray-500 block">Climate Control:</span>
                      <span className="font-bold text-blue-600 text-sm flex items-center gap-1">
                        <Thermometer className="w-3.5 h-3.5" /> {fac.cold_storage_temp_celsius}°C Active
                      </span>
                    </div>
                  </div>

                  <div className="mt-4 pt-3 border-t border-gray-100 flex items-center justify-between">
                    <span className="text-xs text-gray-500">Helpline: {fac.contact_number}</span>
                    <button
                      onClick={() => setBookModal(fac)}
                      className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-semibold"
                    >
                      Book Cold Storage Space
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* User's Active Bookings */}
      {userBookings && userBookings.length > 0 && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <h2 className="text-lg font-bold text-gray-900 mb-4 flex items-center gap-2">
            <CheckCircle className="w-5 h-5 text-emerald-600" />
            Your Active Storage Bookings
          </h2>
          <div className="space-y-3">
            {userBookings.map((b) => (
              <div key={b.id} className="p-4 border border-gray-200 rounded-lg flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <h4 className="font-bold text-gray-900 text-sm">{b.crop_name} — {b.quantity_quintals} Quintals</h4>
                  <p className="text-xs text-gray-500">
                    Duration: {b.duration_days} days (Starting: {b.start_date}) • Total Cost: ₹{b.total_estimated_cost}
                  </p>
                </div>
                <span className="text-xs px-2.5 py-1 bg-green-100 text-green-800 font-bold rounded-full w-fit">
                  {b.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Booking Modal */}
      {bookModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
            <h3 className="text-lg font-bold text-gray-900 mb-2">
              Reserve Space at {bookModal.name}
            </h3>
            <p className="text-xs text-gray-500 mb-4">
              Rate: ₹{bookModal.daily_rate_per_quintal}/qtl/day • Available: {bookModal.available_capacity_tonnes} Tonnes
            </p>

            <form onSubmit={handleBook} className="space-y-3">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="text-xs font-semibold text-gray-700">Crop to Store</label>
                  <VoiceFieldButton
                    label="Crop Name"
                    onTranscript={(val) => setBookingForm({ ...bookingForm, crop_name: val })}
                  />
                </div>
                <input
                  type="text"
                  required
                  placeholder="e.g. Potato, Onion, Basmati Rice"
                  value={bookingForm.crop_name}
                  onChange={(e) => setBookingForm({ ...bookingForm, crop_name: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Quantity (Quintals)</label>
                  <input
                    type="number"
                    required
                    placeholder="e.g. 40"
                    value={bookingForm.quantity_quintals}
                    onChange={(e) => setBookingForm({ ...bookingForm, quantity_quintals: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Duration (Days)</label>
                  <input
                    type="number"
                    required
                    placeholder="e.g. 30"
                    value={bookingForm.duration_days}
                    onChange={(e) => setBookingForm({ ...bookingForm, duration_days: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Deposit Date</label>
                <input
                  type="date"
                  required
                  value={bookingForm.start_date}
                  onChange={(e) => setBookingForm({ ...bookingForm, start_date: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              {/* Cost Estimator */}
              <div className="p-3 bg-emerald-50 rounded-lg text-xs text-emerald-800 flex justify-between font-bold">
                <span>Calculated Cost:</span>
                <span>
                  ₹{Math.round(
                    (parseFloat(bookingForm.quantity_quintals) || 0) *
                    bookModal.daily_rate_per_quintal *
                    (parseInt(bookingForm.duration_days) || 0)
                  ).toLocaleString()}
                </span>
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setBookModal(null)}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold"
                >
                  Confirm Reservation
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
