import React, { useState, useEffect } from 'react';
import { Users, Plus, ShieldCheck, Scale, DollarSign, CheckCircle, ArrowRight, Award } from 'lucide-react';
import api from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import VoiceFieldButton from '../../components/voice/VoiceFieldButton';

export default function FarmerGroups() {
  const { user } = useAuth();
  const [groups, setGroups] = useState([]);
  const [loading, setLoading] = useState(true);
  const [createModal, setCreateModal] = useState(false);
  const [contributeModal, setContributeModal] = useState(null);
  const [settleModal, setSettleModal] = useState(null);
  const [settleAmount, setSettleAmount] = useState('');
  const [actionMsg, setActionMsg] = useState('');

  // Group creation form
  const [newGroup, setNewGroup] = useState({
    name: '',
    registration_number: '',
    district: user?.location || '',
    state: 'Karnataka',
    bank_account_or_upi: '',
    description: ''
  });

  // Contribution form
  const [contribData, setContribData] = useState({
    crop_name: '',
    quantity: '',
    unit: 'quintal',
    agreed_base_price: ''
  });

  const fetchGroups = async () => {
    try {
      setLoading(true);
      const res = await api.get('/farmer-groups');
      setGroups(res.data);
    } catch (err) {
      console.error('Failed to load farmer groups', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchGroups();
  }, []);

  const handleCreateGroup = async (e) => {
    e.preventDefault();
    try {
      await api.post('/farmer-groups', newGroup);
      setActionMsg(`Farmer Producer Group '${newGroup.name}' registered successfully!`);
      setCreateModal(false);
      fetchGroups();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to create group');
    }
  };

  const handleJoinGroup = async (groupId) => {
    try {
      await api.post(`/farmer-groups/${groupId}/join`);
      setActionMsg('You have joined the collective producer group!');
      fetchGroups();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to join group');
    }
  };

  const handleAddContribution = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/farmer-groups/${contributeModal.id}/contribute`, {
        group_id: contributeModal.id,
        crop_name: contribData.crop_name,
        quantity: parseFloat(contribData.quantity),
        unit: contribData.unit,
        agreed_base_price: parseFloat(contribData.agreed_base_price)
      });
      setActionMsg(`Contributed ${contribData.quantity} quintals to the pooled lot.`);
      setContributeModal(null);
      fetchGroups();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to record contribution');
    }
  };

  const handleSettle = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/farmer-groups/${settleModal.id}/settle?total_realized_revenue=${settleAmount}`);
      setActionMsg(`Fair settlement of ₹${Number(settleAmount).toLocaleString()} disbursed to all contributors!`);
      setSettleModal(null);
      fetchGroups();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to calculate settlement');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-white rounded-xl shadow-sm border border-emerald-100 p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="bg-emerald-100 text-emerald-800 text-xs px-2.5 py-1 rounded-full font-bold">
              MODULE 15: COLLECTIVE BARGAINING
            </span>
            <span className="bg-amber-100 text-amber-800 text-xs px-2.5 py-1 rounded-full font-medium">
              Eliminate Fragmented Smallholding Pitfalls
            </span>
          </div>
          <h1 className="text-2xl font-bold text-gray-900 mt-2">
            Farmer Groups & Collective Selling Pool
          </h1>
          <p className="text-gray-600 text-sm mt-1">
            Pool produce with fellow farmers to fulfill large institutional buyer contracts, lower transport overhead, and receive transparent proportional payouts.
          </p>
        </div>
        <button
          onClick={() => setCreateModal(true)}
          className="flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold shadow-sm"
        >
          <Plus className="w-4 h-4" /> Register Farmer Group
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

      {/* Groups List */}
      <div className="space-y-6">
        {loading ? (
          <div className="py-12 text-center text-gray-500">Loading producer groups...</div>
        ) : groups.length === 0 ? (
          <div className="py-12 text-center text-gray-500">No active groups found. Register the first FPO above!</div>
        ) : (
          groups.map((group) => {
            const totalPooledQty = group.contributions?.reduce((sum, c) => sum + c.quantity, 0) || 0;

            return (
              <div key={group.id} className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-gray-100">
                  <div>
                    <div className="flex items-center gap-2">
                      <h2 className="text-xl font-bold text-gray-900">{group.name}</h2>
                      <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded font-mono">
                        {group.registration_number}
                      </span>
                    </div>
                    <p className="text-xs text-gray-500 mt-1">
                      Region: {group.district}, {group.state} • Bank/UPI: <span className="font-mono">{group.bank_account_or_upi}</span> • Members: {group.total_members}
                    </p>
                    <p className="text-sm text-gray-600 mt-2">{group.description}</p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      onClick={() => handleJoinGroup(group.id)}
                      className="px-3 py-1.5 border border-gray-300 rounded-lg text-xs font-semibold text-gray-700 hover:bg-gray-50"
                    >
                      Join Group
                    </button>
                    <button
                      onClick={() => setContributeModal(group)}
                      className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-semibold"
                    >
                      + Pool Crop Harvest
                    </button>
                    <button
                      onClick={() => setSettleModal(group)}
                      className="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold flex items-center gap-1"
                    >
                      <DollarSign className="w-3.5 h-3.5" /> Settle Collective Payout
                    </button>
                  </div>
                </div>

                {/* Pooled Lot Status */}
                <div className="mt-4">
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-xs font-bold text-gray-700 uppercase tracking-wider flex items-center gap-1">
                      <Scale className="w-4 h-4 text-emerald-600" />
                      Current Pooled Harvest Inventory ({totalPooledQty} Quintals Total)
                    </span>
                    <span className="text-xs text-gray-500">
                      {group.contributions?.length || 0} Member Contributions Recorded
                    </span>
                  </div>

                  {group.contributions && group.contributions.length > 0 ? (
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs text-left">
                        <thead className="bg-gray-50 text-gray-500 border-b border-gray-200">
                          <tr>
                            <th className="py-2.5 px-3">Farmer ID</th>
                            <th className="py-2.5 px-3">Crop Name</th>
                            <th className="py-2.5 px-3">Contributed Quantity</th>
                            <th className="py-2.5 px-3">Base Price per Unit</th>
                            <th className="py-2.5 px-3">Payout Status</th>
                            <th className="py-2.5 px-3">Settled Share</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-100">
                          {group.contributions.map((c) => (
                            <tr key={c.id} className="hover:bg-gray-50">
                              <td className="py-2.5 px-3 font-mono">Farmer #{c.farmer_id}</td>
                              <td className="py-2.5 px-3 font-medium text-gray-900">{c.crop_name}</td>
                              <td className="py-2.5 px-3 font-bold">{c.quantity} {c.unit}</td>
                              <td className="py-2.5 px-3">₹{c.agreed_base_price}</td>
                              <td className="py-2.5 px-3">
                                <span className={`px-2 py-0.5 rounded-full font-bold ${
                                  c.payout_status === 'SETTLED' ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'
                                }`}>
                                  {c.payout_status}
                                </span>
                              </td>
                              <td className="py-2.5 px-3 font-bold text-emerald-700">
                                {c.settled_amount > 0 ? `₹${c.settled_amount.toLocaleString()}` : 'Pending Sale'}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <div className="p-4 bg-gray-50 rounded-lg text-center text-xs text-gray-500">
                      No harvest has been pooled yet. Click "+ Pool Crop Harvest" above to contribute.
                    </div>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Contribute Modal */}
      {contributeModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
            <h3 className="text-lg font-bold text-gray-900 mb-2">
              Pool Harvest to {contributeModal.name}
            </h3>
            <p className="text-xs text-gray-500 mb-4">
              Your contribution will be aggregated with fellow members for bulk selling to wholesalers.
            </p>

            <form onSubmit={handleAddContribution} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Crop Name</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Tomato, Basmati Rice"
                  value={contribData.crop_name}
                  onChange={(e) => setContribData({ ...contribData, crop_name: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Quantity</label>
                  <input
                    type="number"
                    required
                    placeholder="e.g. 25"
                    value={contribData.quantity}
                    onChange={(e) => setContribData({ ...contribData, quantity: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Unit</label>
                  <select
                    value={contribData.unit}
                    onChange={(e) => setContribData({ ...contribData, unit: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  >
                    <option>quintal</option>
                    <option>tonne</option>
                    <option>kg</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Floor Base Price per Unit (₹)</label>
                <input
                  type="number"
                  required
                  placeholder="e.g. 2100"
                  value={contribData.agreed_base_price}
                  onChange={(e) => setContribData({ ...contribData, agreed_base_price: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setContributeModal(null)}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold"
                >
                  Confirm Contribution
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Settle Modal */}
      {settleModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
            <h3 className="text-lg font-bold text-gray-900 mb-2">
              Settle Collective Bulk Sale Payout
            </h3>
            <p className="text-xs text-gray-500 mb-4">
              Enter total bulk payment received from the institutional buyer. The platform algorithm computes proportional payouts for each contributing farmer based on their exact quintal share.
            </p>

            <form onSubmit={handleSettle} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Total Buyer Realization (₹ INR)
                </label>
                <input
                  type="number"
                  required
                  value={settleAmount}
                  onChange={(e) => setSettleAmount(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm font-bold text-emerald-800"
                />
              </div>

              <div className="p-3 bg-emerald-50 rounded-lg border border-emerald-100 text-xs text-emerald-800 space-y-1">
                <p className="font-bold">Transparent Mathematical Formula:</p>
                <p className="font-mono">Farmer Payout = (Member Contribution Qty / Total Pool Qty) × Total Realized Amount</p>
                <p className="text-gray-600">Zero hidden deductions or middleman commissions.</p>
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setSettleModal(null)}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-semibold"
                >
                  Disburse Proportional Shares
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Create Group Modal */}
      {createModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
            <h3 className="text-lg font-bold text-gray-900 mb-4">Register New Farmer Producer Group</h3>
            <form onSubmit={handleCreateGroup} className="space-y-3">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="text-xs font-semibold text-gray-700">Group / FPO Name</label>
                  <VoiceFieldButton
                    label="Group Name"
                    onTranscript={(val) => setNewGroup({ ...newGroup, name: val })}
                  />
                </div>
                <input
                  type="text"
                  required
                  value={newGroup.name}
                  onChange={(e) => setNewGroup({ ...newGroup, name: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">District</label>
                  <input
                    type="text"
                    required
                    value={newGroup.district}
                    onChange={(e) => setNewGroup({ ...newGroup, district: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">State</label>
                  <input
                    type="text"
                    required
                    value={newGroup.state}
                    onChange={(e) => setNewGroup({ ...newGroup, state: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Group Bank Account / UPI ID</label>
                <input
                  type="text"
                  required
                  value={newGroup.bank_account_or_upi}
                  onChange={(e) => setNewGroup({ ...newGroup, bank_account_or_upi: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="text-xs font-semibold text-gray-700">Description & Target Crops</label>
                  <VoiceFieldButton
                    label="Description"
                    onTranscript={(val) => setNewGroup({ ...newGroup, description: val })}
                  />
                </div>
                <textarea
                  rows="2"
                  value={newGroup.description}
                  onChange={(e) => setNewGroup({ ...newGroup, description: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                />
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setCreateModal(false)}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold"
                >
                  Create Group
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
