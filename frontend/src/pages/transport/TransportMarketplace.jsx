import React, { useState, useEffect } from 'react';
import { Truck, MapPin, DollarSign, Plus, CheckCircle, Shield, Clock, AlertCircle } from 'lucide-react';
import api from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import VoiceFieldButton from '../../components/voice/VoiceFieldButton';

export default function TransportMarketplace() {
  const { user } = useAuth();
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [newRequestModal, setNewRequestModal] = useState(false);
  const [actionMsg, setActionMsg] = useState('');

  const [formData, setFormData] = useState({
    crop_name: '',
    quantity: '',
    unit: 'quintal',
    pickup_location: user?.location || '',
    delivery_location: '',
    distance_km: '',
    max_budget: ''
  });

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

  const handleCreateRequest = async (e) => {
    e.preventDefault();
    try {
      await api.post('/transport/requests', {
        ...formData,
        quantity: parseFloat(formData.quantity),
        distance_km: parseFloat(formData.distance_km),
        max_budget: parseFloat(formData.max_budget)
      });
      setActionMsg('Freight load posted! Verified transport carriers in the corridor will submit quotes.');
      setNewRequestModal(false);
      fetchRequests();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to post transport request');
    }
  };

  const handleAcceptOffer = async (offerId) => {
    try {
      await api.post(`/transport/offers/${offerId}/accept`);
      setActionMsg('Carrier quote accepted! Route tracking is now active.');
      fetchRequests();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to accept offer');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-xl shadow-sm border border-emerald-100 p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="bg-emerald-100 text-emerald-800 text-xs px-2.5 py-1 rounded-full font-bold">
              MODULE 7 & 24: CARRIER MARKETPLACE & FLEET LOGISTICS
            </span>
            <span className="bg-blue-100 text-blue-800 text-xs px-2.5 py-1 rounded-full font-medium flex items-center gap-1">
              <Shield className="w-3.5 h-3.5" /> Fair Carrier Bidding
            </span>
          </div>
          <h1 className="text-2xl font-bold text-gray-900 mt-2">
            Agricultural Transport & Freight Hub
          </h1>
          <p className="text-gray-600 text-sm mt-1">
            Compare transport quotes from verified carriers, avoid high middleman transport cuts, and track farm-to-market dispatch.
          </p>
        </div>
        <button
          onClick={() => setNewRequestModal(true)}
          className="flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold shadow-sm"
        >
          <Plus className="w-4 h-4" /> Request Transport Quote
        </button>
      </div>

      {actionMsg && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 px-4 py-3 rounded-lg flex items-center justify-between">
          <span className="text-sm font-medium">{actionMsg}</span>
          <button onClick={() => setActionMsg('')} className="text-xs font-bold text-emerald-600 hover:underline">
            Dismiss
          </button>
        </div>
      )}

      {/* Requests & Quotes Feed */}
      <div className="space-y-6">
        {loading ? (
          <div className="py-12 text-center text-gray-500">Loading freight board...</div>
        ) : requests.length === 0 ? (
          <div className="py-12 text-center text-gray-500">No transport requests found. Post a freight request above!</div>
        ) : (
          requests.map((req) => (
            <div key={req.id} className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 pb-4 border-b border-gray-100">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="font-bold text-gray-900 text-lg">{req.crop_name} Freight Shipment</h3>
                    <span className={`text-xs px-2.5 py-0.5 rounded-full font-bold ${
                      req.status === 'DELIVERED' ? 'bg-green-100 text-green-800' :
                      req.status === 'OFFER_ACCEPTED' ? 'bg-blue-100 text-blue-800' :
                      'bg-yellow-100 text-yellow-800'
                    }`}>
                      {req.status}
                    </span>
                  </div>
                  <p className="text-xs text-gray-500 mt-1">
                    Cargo: {req.quantity} {req.unit} • Est. Distance: {req.distance_km} km • Max Budget: ₹{req.max_budget.toLocaleString()}
                  </p>
                </div>
                <div className="text-xs text-gray-500">
                  Route: <span className="font-semibold text-gray-800">{req.pickup_location}</span> → <span className="font-semibold text-gray-800">{req.delivery_location}</span>
                </div>
              </div>

              {/* Carrier Quotes Received */}
              <div className="mt-4">
                <h4 className="text-xs font-bold text-gray-700 uppercase tracking-wider mb-3">
                  Carrier Bids & Fleet Offers ({req.offers?.length || 0})
                </h4>

                {req.offers && req.offers.length > 0 ? (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {req.offers.map((offer) => (
                      <div key={offer.id} className="p-4 border border-gray-200 rounded-lg hover:border-emerald-300 transition-colors">
                        <div className="flex justify-between items-start">
                          <div>
                            <span className="font-bold text-gray-900 text-base">₹{offer.quote_amount.toLocaleString()}</span>
                            <span className="text-xs text-gray-500 ml-2">({offer.vehicle_type})</span>
                          </div>
                          <span className={`text-xs px-2 py-0.5 rounded font-bold ${
                            offer.status === 'ACCEPTED' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-700'
                          }`}>
                            {offer.status}
                          </span>
                        </div>

                        <p className="text-xs text-gray-600 mt-2">{offer.remarks}</p>

                        <div className="mt-3 pt-2 border-t border-gray-100 flex items-center justify-between text-xs text-gray-500">
                          <span>Driver: {offer.driver_name} ({offer.driver_phone})</span>
                          {offer.status === 'PENDING' && req.status === 'OPEN' && (
                            <button
                              onClick={() => handleAcceptOffer(offer.id)}
                              className="px-3 py-1 bg-emerald-600 hover:bg-emerald-700 text-white rounded font-semibold"
                            >
                              Accept Quote
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="p-4 bg-gray-50 rounded-lg text-xs text-gray-500 text-center">
                    Awaiting carrier quotes. Nearby transporters have been notified.
                  </div>
                )}
              </div>

              {/* Active Tracking */}
              {req.tracking && (
                <div className="mt-4 p-3 bg-blue-50/70 border border-blue-200 rounded-lg text-xs text-blue-900 flex items-center justify-between">
                  <div>
                    <span className="font-bold">Live Transit Checkpoint: </span>
                    <span>{req.tracking.current_stage} — {req.tracking.current_location}</span>
                  </div>
                  <span className="font-mono text-blue-700 font-bold">{req.tracking.driver_contact}</span>
                </div>
              )}
            </div>
          ))
        )}
      </div>

      {/* New Request Modal */}
      {newRequestModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
            <h3 className="text-lg font-bold text-gray-900 mb-2">Request Freight Transport</h3>
            <p className="text-xs text-gray-500 mb-4">
              Post your cargo requirement to receive direct quotes from verified local truck drivers and refrigerated van carriers.
            </p>

            <form onSubmit={handleCreateRequest} className="space-y-3">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="text-xs font-semibold text-gray-700">Crop Name</label>
                  <VoiceFieldButton
                    label="Crop Name"
                    onTranscript={(val) => setFormData({ ...formData, crop_name: val })}
                  />
                </div>
                <input
                  type="text"
                  required
                  placeholder="e.g. Tomato, Basmati Rice"
                  value={formData.crop_name}
                  onChange={(e) => setFormData({ ...formData, crop_name: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Quantity</label>
                  <input
                    type="number"
                    required
                    placeholder="e.g. 50"
                    value={formData.quantity}
                    onChange={(e) => setFormData({ ...formData, quantity: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Unit</label>
                  <select
                    value={formData.unit}
                    onChange={(e) => setFormData({ ...formData, unit: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  >
                    <option>quintal</option>
                    <option>tonne</option>
                  </select>
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="text-xs font-semibold text-gray-700">Pickup Location</label>
                  <VoiceFieldButton
                    label="Pickup Location"
                    onTranscript={(val) => setFormData({ ...formData, pickup_location: val })}
                  />
                </div>
                <input
                  type="text"
                  required
                  placeholder="e.g. Kolar Farm Gate, Karnataka"
                  value={formData.pickup_location}
                  onChange={(e) => setFormData({ ...formData, pickup_location: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="text-xs font-semibold text-gray-700">Destination Mandi / Warehouse</label>
                  <VoiceFieldButton
                    label="Destination"
                    onTranscript={(val) => setFormData({ ...formData, delivery_location: val })}
                  />
                </div>
                <input
                  type="text"
                  required
                  placeholder="e.g. APMC Mandi, Bengaluru"
                  value={formData.delivery_location}
                  onChange={(e) => setFormData({ ...formData, delivery_location: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Est. Distance (km)</label>
                  <input
                    type="number"
                    required
                    placeholder="e.g. 80"
                    value={formData.distance_km}
                    onChange={(e) => setFormData({ ...formData, distance_km: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Max Budget (₹)</label>
                  <input
                    type="number"
                    required
                    placeholder="e.g. 4500"
                    value={formData.max_budget}
                    onChange={(e) => setFormData({ ...formData, max_budget: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setNewRequestModal(false)}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold"
                >
                  Post Freight Load
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
