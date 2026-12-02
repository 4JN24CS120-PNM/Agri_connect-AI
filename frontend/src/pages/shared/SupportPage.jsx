import React, { useState, useEffect } from 'react';
import { HelpCircle, AlertTriangle, ShieldCheck, CheckCircle, Clock, Plus, MessageSquare, Mic } from 'lucide-react';
import api from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import VoiceFieldButton from '../../components/voice/VoiceFieldButton';

export default function SupportPage() {
  const { user } = useAuth();
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [newModal, setNewModal] = useState(false);
  const [resolveModal, setResolveModal] = useState(null);
  const [resolutionText, setResolutionText] = useState('');
  const [actionMsg, setActionMsg] = useState('');

  const [formData, setFormData] = useState({
    category: 'PAYMENT_DELAY',
    subject: '',
    description: '',
    priority: 'HIGH'
  });

  const fetchTickets = async () => {
    try {
      setLoading(true);
      const res = await api.get('/support/tickets');
      setTickets(res.data);
    } catch (err) {
      console.error('Failed to load tickets', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTickets();
  }, []);

  const handleCreateTicket = async (e) => {
    e.preventDefault();
    try {
      await api.post('/support/tickets', formData);
      setActionMsg('Grievance ticket created successfully! Case assigned to platform ombudsman.');
      setNewModal(false);
      fetchTickets();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to file ticket');
    }
  };

  const handleResolveTicket = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/support/tickets/${resolveModal.id}/resolve`, {
        status: 'RESOLVED',
        admin_resolution: resolutionText
      });
      setActionMsg(`Ticket #${resolveModal.ticket_number} marked as RESOLVED.`);
      setResolveModal(null);
      setResolutionText('');
      fetchTickets();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to resolve ticket');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-xl shadow-sm border border-emerald-100 p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="bg-emerald-100 text-emerald-800 text-xs px-2.5 py-1 rounded-full font-bold">
              MODULE 38: FARMER PROTECTION & GRIEVANCE REDRESSAL
            </span>
            <span className="bg-blue-100 text-blue-800 text-xs px-2.5 py-1 rounded-full font-medium">
              24-Hour SLA Resolution
            </span>
          </div>
          <h1 className="text-2xl font-bold text-gray-900 mt-2">
            Support, Dispute & Grievance Centre
          </h1>
          <p className="text-gray-600 text-sm mt-1">
            File transaction grievances, report weighment or quality disputes, or seek assistance from the platform ombudsman.
          </p>
        </div>
        <button
          onClick={() => setNewModal(true)}
          className="flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold shadow-sm"
        >
          <Plus className="w-4 h-4" /> File New Grievance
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

      {/* Tickets List */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
        <h2 className="text-lg font-bold text-gray-900 mb-4 flex items-center gap-2">
          <HelpCircle className="w-5 h-5 text-emerald-600" />
          {user?.role === 'ADMIN' ? 'All Platform Dispute Cases (Admin Review)' : 'Your Support & Grievance Tickets'}
        </h2>

        {loading ? (
          <div className="py-12 text-center text-gray-500">Loading support records...</div>
        ) : tickets.length === 0 ? (
          <div className="py-12 text-center text-gray-500">No active grievances on record.</div>
        ) : (
          <div className="space-y-4">
            {tickets.map((t) => (
              <div key={t.id} className="border border-gray-200 rounded-xl p-5 hover:border-emerald-300 transition-colors">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-gray-100">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-gray-700 bg-gray-100 px-2 py-0.5 rounded">
                        {t.ticket_number}
                      </span>
                      <span className={`text-xs px-2 py-0.5 rounded-full font-bold ${
                        t.priority === 'CRITICAL' || t.priority === 'HIGH' ? 'bg-red-100 text-red-800' : 'bg-yellow-100 text-yellow-800'
                      }`}>
                        {t.priority} PRIORITY
                      </span>
                      <span className="text-xs text-gray-400">
                        Category: <strong className="text-gray-700">{t.category}</strong>
                      </span>
                    </div>
                    <h3 className="font-bold text-gray-900 text-base mt-2">{t.subject}</h3>
                  </div>

                  <div className="flex items-center gap-2">
                    <span className={`text-xs px-3 py-1 rounded-full font-bold ${
                      t.status === 'RESOLVED' ? 'bg-green-100 text-green-800' :
                      t.status === 'IN_REVIEW' ? 'bg-blue-100 text-blue-800' :
                      'bg-amber-100 text-amber-800'
                    }`}>
                      {t.status}
                    </span>

                    {user?.role === 'ADMIN' && t.status !== 'RESOLVED' && (
                      <button
                        onClick={() => {
                          setResolveModal(t);
                          setResolutionText('Dispute resolved after evidence audit. Released held escrow funds.');
                        }}
                        className="px-3 py-1 bg-emerald-600 hover:bg-emerald-700 text-white rounded text-xs font-semibold"
                      >
                        Resolve Case
                      </button>
                    )}
                  </div>
                </div>

                <p className="text-xs text-gray-600 mt-3 leading-relaxed">{t.description}</p>

                {t.admin_resolution && (
                  <div className="mt-3 p-3 bg-emerald-50/70 border border-emerald-200 rounded-lg text-xs text-emerald-900">
                    <div className="font-bold flex items-center gap-1 mb-1">
                      <CheckCircle className="w-3.5 h-3.5 text-emerald-600" /> Official Redressal Resolution:
                    </div>
                    <p>{t.admin_resolution}</p>
                  </div>
                )}

                <div className="mt-3 pt-2 text-[11px] text-gray-400 flex justify-between">
                  <span>Logged at: {new Date(t.created_at).toLocaleString()}</span>
                  <span>AgriConnect AI Ombudsman Redressal</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* New Ticket Modal */}
      {newModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
            <h3 className="text-lg font-bold text-gray-900 mb-2">File Platform Grievance</h3>
            <p className="text-xs text-gray-500 mb-4">
              All grievances are audited with photographic evidence and logged in the immutable administrative ledger.
            </p>

            <form onSubmit={handleCreateTicket} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Grievance Category</label>
                <select
                  value={formData.category}
                  onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                >
                  <option value="PAYMENT_DELAY">Payment Delay / Escrow Release</option>
                  <option value="CROP_DAMAGE">Transit Crop Damage</option>
                  <option value="BUYER_NO_SHOW">Buyer No-Show (Failed Pickup)</option>
                  <option value="QUALITY_DISPUTE">Quality Grade Discrepancy</option>
                  <option value="WEIGHMENT_DISCREPANCY">Mandi Scale / Weighment Issue</option>
                  <option value="PLATFORM_ASSISTANCE">Platform & Technical Support</option>
                </select>
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="text-xs font-semibold text-gray-700">Subject</label>
                  <VoiceFieldButton
                    value={formData.subject}
                    onTranscriptChange={(val) => setFormData({ ...formData, subject: val })}
                    label="Subject"
                  />
                </div>
                <input
                  type="text"
                  required
                  placeholder="e.g. Delay in escrow payout release for listing #14"
                  value={formData.subject}
                  onChange={(e) => setFormData({ ...formData, subject: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="text-xs font-semibold text-gray-700">Detailed Description of Issue</label>
                  <VoiceFieldButton
                    value={formData.description}
                    onTranscriptChange={(val) => setFormData({ ...formData, description: val })}
                    label="Description"
                  />
                </div>
                <textarea
                  rows="3"
                  required
                  placeholder="Describe what occurred, dates, parties involved, and any photographic or receipt proof available..."
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Urgency Priority</label>
                <select
                  value={formData.priority}
                  onChange={(e) => setFormData({ ...formData, priority: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                >
                  <option value="LOW">Low</option>
                  <option value="MEDIUM">Medium</option>
                  <option value="HIGH">High (Within 24 Hours)</option>
                  <option value="CRITICAL">Critical (Immediate Escalation)</option>
                </select>
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setNewModal(false)}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold"
                >
                  Submit Grievance
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Admin Resolve Modal */}
      {resolveModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
            <h3 className="text-lg font-bold text-gray-900 mb-2">
              Resolve Ticket #{resolveModal.ticket_number}
            </h3>
            <p className="text-xs text-gray-500 mb-4">{resolveModal.subject}</p>

            <form onSubmit={handleResolveTicket} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Official Ombudsman Resolution Text
                </label>
                <textarea
                  rows="3"
                  required
                  value={resolutionText}
                  onChange={(e) => setResolutionText(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setResolveModal(null)}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold"
                >
                  Mark Case Resolved
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
