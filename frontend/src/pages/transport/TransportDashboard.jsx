import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Truck, MapPin, Package, CheckCircle, AlertTriangle, Clock, ShieldCheck, DollarSign, RefreshCw, BarChart3 } from 'lucide-react';
import api from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import DocumentVerificationCard from '../../components/verification/DocumentVerificationCard';

export default function TransportDashboard() {
  const { user, isTransport } = useAuth();
  const { t } = useLanguage();
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [quoteModal, setQuoteModal] = useState(null);
  const [quoteAmount, setQuoteAmount] = useState('');
  const [vehicleType, setVehicleType] = useState('Commercial 10-Ton Truck');
  const [driverName, setDriverName] = useState(user?.name || '');
  const [driverPhone, setDriverPhone] = useState(user?.mobile || '');
  const [remarks, setRemarks] = useState('');

  // Damage reporting state
  const [damageModal, setDamageModal] = useState(null);
  const [damageDesc, setDamageDesc] = useState('');
  const [actionMsg, setActionMsg] = useState('');

  const fetchRequests = async () => {
    try {
      setLoading(true);
      const res = await api.get('/transport/requests');
      setRequests(res.data);
    } catch (err) {
      console.error('Failed to load transport requests', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRequests();
  }, []);

  const handleSendQuote = async (e) => {
    e.preventDefault();
    if (!quoteAmount) return;
    try {
      const todayStr = new Date().toISOString().split('T')[0];
      await api.post('/transport/offers', {
        request_id: quoteModal.id,
        quote_amount: parseFloat(quoteAmount),
        vehicle_type: vehicleType,
        driver_name: driverName,
        driver_phone: driverPhone,
        estimated_pickup_time: `${todayStr} 16:00`,
        estimated_delivery_time: `${todayStr} 20:30`,
        remarks: remarks
      });
      setActionMsg('Transport quote submitted successfully to the farmer/buyer!');
      setQuoteModal(null);
      setQuoteAmount('');
      fetchRequests();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to submit quote');
    }
  };

  const handleUpdateStatus = async (requestId, stage, location) => {
    try {
      await api.post('/transport/tracking/status', {
        request_id: requestId,
        current_stage: stage,
        current_location: location
      });
      setActionMsg(`Transit stage updated to: ${stage}`);
      fetchRequests();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to update tracking');
    }
  };

  const handleReportDamage = async (e) => {
    e.preventDefault();
    try {
      await api.post('/transport/tracking/damage', {
        request_id: damageModal.id,
        damage_description: damageDesc,
        damage_photo_url: null
      });
      setActionMsg('Transit damage logged and support grievance dispute filed automatically.');
      setDamageModal(null);
      setDamageDesc('');
      fetchRequests();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to report damage');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-xl shadow-sm border border-emerald-100 p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="bg-emerald-100 text-emerald-800 text-xs px-2.5 py-1 rounded-full font-bold">
              ROLE: TRANSPORT PROVIDER
            </span>
          </div>
          <h1 className="text-2xl font-bold text-gray-900 mt-2">
            Freight & Logistics Fleet Management
          </h1>
          <p className="text-gray-600 text-sm mt-1">
            Dispatch trucks, submit competitive quotes to farmers, track transit checkpoints, and log damage incidents.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {isTransport && (
            <Link
              to="/transport/analytics"
              className="flex items-center gap-2 px-4 py-2 bg-forest hover:bg-forest-light text-white rounded-lg text-sm font-semibold shadow-sm"
            >
              <BarChart3 className="w-4 h-4 text-harvest" /> {t('nav.analysis')}
            </Link>
          )}
          <button
            onClick={fetchRequests}
            className="flex items-center gap-2 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 text-gray-700 text-sm"
          >
            <RefreshCw className="w-4 h-4" /> Refresh Loads
          </button>
        </div>
      </div>

      {/* Carrier Document Verification Section */}
      <DocumentVerificationCard />

      {actionMsg && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 px-4 py-3 rounded-lg flex items-center justify-between">
          <span className="text-sm font-medium">{actionMsg}</span>
          <button onClick={() => setActionMsg('')} className="text-xs font-bold text-emerald-600 hover:underline">
            Dismiss
          </button>
        </div>
      )}

      {/* Available Cargo Shipments */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
        <h2 className="text-lg font-bold text-gray-900 mb-4 flex items-center gap-2">
          <Truck className="w-5 h-5 text-emerald-600" />
          Active Produce Transport Requests ({requests.length})
        </h2>

        {loading ? (
          <div className="py-12 text-center text-gray-500">Loading freight board...</div>
        ) : requests.length === 0 ? (
          <div className="py-12 text-center text-gray-500">No active transport requests at this time.</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {requests.map((req) => (
              <div key={req.id} className="border border-gray-200 rounded-lg p-5 hover:border-emerald-300 transition-colors">
                <div className="flex justify-between items-start">
                  <div>
                    <h3 className="font-bold text-gray-900 text-lg">{req.crop_name} Load</h3>
                    <p className="text-xs text-gray-500">Payload: {req.quantity} {req.unit} • Est. Distance: {req.distance_km} km</p>
                  </div>
                  <span className={`text-xs px-2.5 py-1 rounded-full font-bold ${
                    req.status === 'DELIVERED' ? 'bg-green-100 text-green-800' :
                    req.status === 'OFFER_ACCEPTED' ? 'bg-blue-100 text-blue-800' :
                    'bg-yellow-100 text-yellow-800'
                  }`}>
                    {req.status}
                  </span>
                </div>

                <div className="mt-4 space-y-2 text-sm text-gray-600">
                  <div className="flex items-center gap-2">
                    <MapPin className="w-4 h-4 text-emerald-600 shrink-0" />
                    <span><strong>Pickup:</strong> {req.pickup_location}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <MapPin className="w-4 h-4 text-red-500 shrink-0" />
                    <span><strong>Delivery:</strong> {req.delivery_location}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <DollarSign className="w-4 h-4 text-green-600 shrink-0" />
                    <span><strong>Requester Budget:</strong> Up to ₹{req.max_budget.toLocaleString()}</span>
                  </div>
                </div>

                {/* Tracking section if in progress */}
                {req.tracking && (
                  <div className="mt-4 p-3 bg-gray-50 rounded-lg border border-gray-200 text-xs space-y-2">
                    <div className="flex justify-between font-medium">
                      <span>Live Checkpoint:</span>
                      <span className="text-emerald-700 font-bold">{req.tracking.current_stage}</span>
                    </div>
                    <p className="text-gray-500">Current Geo: {req.tracking.current_location}</p>
                    {req.tracking.damage_reported && (
                      <div className="p-2 bg-red-50 text-red-700 rounded border border-red-200 flex items-center gap-1 font-semibold">
                        <AlertTriangle className="w-3.5 h-3.5 shrink-0" /> Damage Recorded: {req.tracking.damage_description}
                      </div>
                    )}

                    {/* Carrier Stage Controls */}
                    <div className="flex flex-wrap gap-1.5 pt-2 border-t border-gray-200">
                      <button
                        onClick={() => handleUpdateStatus(req.id, 'PICKED_UP', 'Farm Packhouse Loading')}
                        className="px-2 py-1 bg-white border border-gray-300 rounded hover:bg-gray-100"
                      >
                        Picked Up
                      </button>
                      <button
                        onClick={() => handleUpdateStatus(req.id, 'ON_ROUTE', 'NH-75 Toll Plaza Checkpoint')}
                        className="px-2 py-1 bg-white border border-gray-300 rounded hover:bg-gray-100"
                      >
                        On Highway
                      </button>
                      <button
                        onClick={() => handleUpdateStatus(req.id, 'DELIVERED', req.delivery_location)}
                        className="px-2 py-1 bg-emerald-600 text-white rounded hover:bg-emerald-700 font-bold"
                      >
                        Delivered
                      </button>
                      <button
                        onClick={() => setDamageModal(req)}
                        className="px-2 py-1 bg-red-50 text-red-600 border border-red-200 rounded hover:bg-red-100"
                      >
                        Report Transit Damage
                      </button>
                    </div>
                  </div>
                )}

                {/* Quotes summary */}
                <div className="mt-4 pt-3 border-t border-gray-100 flex items-center justify-between">
                  <span className="text-xs text-gray-500">
                    {req.offers?.length || 0} quotes submitted
                  </span>
                  {req.status === 'OPEN' && (
                    <button
                      onClick={() => setQuoteModal(req)}
                      className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold rounded-lg"
                    >
                      Submit Carrier Quote
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Quote Submission Modal */}
      {quoteModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
            <h3 className="text-lg font-bold text-gray-900 mb-2">
              Submit Freight Quote for {quoteModal.crop_name}
            </h3>
            <p className="text-xs text-gray-500 mb-4">
              {quoteModal.pickup_location} → {quoteModal.delivery_location} ({quoteModal.distance_km} km)
            </p>

            <form onSubmit={handleSendQuote} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Quote Price (₹ Total)</label>
                <input
                  type="number"
                  required
                  value={quoteAmount}
                  onChange={(e) => setQuoteAmount(e.target.value)}
                  placeholder="e.g. 6800"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Vehicle Type</label>
                <select
                  value={vehicleType}
                  onChange={(e) => setVehicleType(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                >
                  <option>Mini Truck (2-Ton)</option>
                  <option>Refrigerated Van (3-Ton)</option>
                  <option>Heavy Truck (10-Ton)</option>
                  <option>Tractor Trailer</option>
                </select>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Driver Name</label>
                  <input
                    type="text"
                    value={driverName}
                    onChange={(e) => setDriverName(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Driver Contact</label>
                  <input
                    type="text"
                    value={driverPhone}
                    onChange={(e) => setDriverPhone(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Logistics Inclusions & Remarks</label>
                <textarea
                  rows="2"
                  value={remarks}
                  onChange={(e) => setRemarks(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setQuoteModal(null)}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold"
                >
                  Confirm & Send Quote
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Damage Incident Modal */}
      {damageModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
            <h3 className="text-lg font-bold text-red-600 mb-2 flex items-center gap-2">
              <AlertTriangle className="w-5 h-5" /> Report Transit Damage
            </h3>
            <p className="text-xs text-gray-500 mb-4">
              Logs damage incident for {damageModal.crop_name} cargo. Automatically raises a dispute resolution ticket.
            </p>

            <form onSubmit={handleReportDamage} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Damage Incident Description</label>
                <textarea
                  rows="3"
                  required
                  placeholder="e.g. Crate collapsed due to unexpected road bump near toll plaza; approximately 1 quintal bruised."
                  value={damageDesc}
                  onChange={(e) => setDamageDesc(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="p-3 bg-yellow-50 rounded-lg text-xs text-yellow-800">
                Notice: Photographic evidence and digital inspection will be attached to the platform grievance redressal record.
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setDamageModal(null)}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg text-sm font-semibold"
                >
                  Submit Incident
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
