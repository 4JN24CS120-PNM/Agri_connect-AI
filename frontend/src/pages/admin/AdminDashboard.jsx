import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import { paymentService } from '../../services/paymentService';
import invoiceService from '../../services/invoiceService';
import VendorOnboardingModal from '../../components/payments/VendorOnboardingModal';
import AdminDocumentVerificationPanel from '../../components/verification/AdminDocumentVerificationPanel';
import {
  ShieldCheck,
  UserPlus,
  Bot,
  Copy,
  Check,
  CreditCard,
  RefreshCw,
  RotateCcw,
  Building2,
  Download,
  Search
} from 'lucide-react';

const AdminDashboard = () => {
  const { user } = useAuth();

  const [stats, setStats] = useState(null);
  const [usersList, setUsersList] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [invites, setInvites] = useState([]);
  const [aiUsage, setAiUsage] = useState(null);
  const [paymentsOverview, setPaymentsOverview] = useState(null);
  const [paymentFilter, setPaymentFilter] = useState('ALL');
  const [paymentSearch, setPaymentSearch] = useState('');
  const [refundTarget, setRefundTarget] = useState(null);
  const [refundAmount, setRefundAmount] = useState('');
  const [refundReason, setRefundReason] = useState('Admin authorized order refund');
  const [vendorModalOpen, setVendorModalOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');

  // Invite form state
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteName, setInviteName] = useState('');
  const [inviteDept, setInviteDept] = useState('Marketplace Governance');
  const [inviteDesig, setInviteDesig] = useState('Regional Administrator');
  const [inviteRegion, setInviteRegion] = useState('Karnataka');
  const [inviteMsg, setInviteMsg] = useState('');
  const [copiedToken, setCopiedToken] = useState('');

  useEffect(() => {
    fetchAdminData();
  }, []);

  const fetchAdminData = async () => {
    setLoading(true);
    try {
      const [statsRes, usersRes, logsRes, invRes, aiRes, payRes] = await Promise.all([
        api.get('/admin/stats'),
        api.get('/admin/users'),
        api.get('/admin/audit-logs'),
        api.get('/admin/invites').catch(() => ({ data: [] })),
        api.get('/admin/ai-usage').catch(() => ({ data: null })),
        paymentService.getAdminPaymentsOverview().catch(() => null)
      ]);
      setStats(statsRes.data);
      setUsersList(usersRes.data);
      setAuditLogs(logsRes.data);
      setInvites(invRes.data || []);
      setAiUsage(aiRes.data);
      setPaymentsOverview(payRes);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyProvider = async (userId, newStatus) => {
    try {
      await api.put(`/admin/users/${userId}/verify-provider?status=${newStatus}`);
      fetchAdminData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Verification update failed');
    }
  };

  const handleCreateInvite = async (e) => {
    e.preventDefault();
    setInviteMsg('');
    try {
      const res = await api.post('/admin/invites', {
        email: inviteEmail,
        name: inviteName || undefined,
        department: inviteDept,
        designation: inviteDesig,
        managed_region: inviteRegion,
        expires_hours: 48
      });
      setInviteMsg(`Created invite token: ${res.data.invite_token}`);
      setInviteEmail('');
      setInviteName('');
      fetchAdminData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Only Super Administrators can issue admin invitations');
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64 text-sm text-gray-500">
        Loading admin controls and system metrics...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="bg-gradient-to-r from-forest to-forest-light text-white p-6 rounded-2xl shadow-lg flex justify-between items-center">
        <div>
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-forest-900 text-harvest text-xs font-bold mb-2">
            <ShieldCheck className="w-4 h-4" />
            Platform Administration & Governance Portal
          </div>
          <h1 className="text-2xl font-black">System Administration & Provider Verification</h1>
          <p className="text-xs text-gray-200 mt-0.5">
            Verify Buyers, Logistics Carriers & Storage Operators, manage Admin invitations, and audit local Ollama AI usage
          </p>
        </div>
      </div>

      {/* 6 Metric Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-xs text-center">
          <span className="text-[10px] font-bold text-gray-500 uppercase">Total Users</span>
          <div className="text-2xl font-black text-gray-900 mt-1">{stats?.total_users || 0}</div>
          <span className="text-[10px] text-gray-400">All 5 roles</span>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-xs text-center">
          <span className="text-[10px] font-bold text-gray-500 uppercase">Farmers</span>
          <div className="text-2xl font-black text-forest mt-1">{stats?.total_farmers || 0}</div>
          <span className="text-[10px] text-green-700 font-semibold">Free accounts</span>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-xs text-center">
          <span className="text-[10px] font-bold text-gray-500 uppercase">Buyers</span>
          <div className="text-2xl font-black text-amber-700 mt-1">{stats?.total_buyers || 0}</div>
          <span className="text-[10px] text-gray-400">Wholesale buyers</span>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-xs text-center">
          <span className="text-[10px] font-bold text-gray-500 uppercase">Active Lots</span>
          <div className="text-2xl font-black text-gray-900 mt-1">{stats?.active_listings || 0}</div>
          <span className="text-[10px] text-emerald-700 font-semibold">Live auction</span>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-xs text-center">
          <span className="text-[10px] font-bold text-gray-500 uppercase">Total Bids</span>
          <div className="text-2xl font-black text-gray-900 mt-1">{stats?.total_bids || 0}</div>
          <span className="text-[10px] text-gray-400">Submitted bids</span>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-xs text-center">
          <span className="text-[10px] font-bold text-gray-500 uppercase">Trade Volume</span>
          <div className="text-xl font-black text-forest mt-1">₹{Math.round(stats?.total_trade_volume || 0).toLocaleString()}</div>
          <span className="text-[10px] text-gray-400">Agreed trades</span>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-earth-border pb-2 text-xs">
        <button onClick={() => setActiveTab('doc_verification')} className={`px-4 py-2 rounded-xl font-bold flex items-center gap-1.5 ${activeTab === 'doc_verification' ? 'bg-forest text-white' : 'bg-white text-gray-700'}`}>
          <ShieldCheck className="w-3.5 h-3.5" /> User Document Verification Queue
        </button>
        <button onClick={() => setActiveTab('overview')} className={`px-4 py-2 rounded-xl font-bold ${activeTab === 'overview' ? 'bg-forest text-white' : 'bg-white text-gray-700'}`}>
          Provider & User Verification
        </button>
        <button onClick={() => setActiveTab('admins')} className={`px-4 py-2 rounded-xl font-bold flex items-center gap-1 ${activeTab === 'admins' ? 'bg-forest text-white' : 'bg-white text-gray-700'}`}>
          <UserPlus className="w-3.5 h-3.5" /> Admin Invites
        </button>
        <button onClick={() => setActiveTab('ai')} className={`px-4 py-2 rounded-xl font-bold flex items-center gap-1 ${activeTab === 'ai' ? 'bg-forest text-white' : 'bg-white text-gray-700'}`}>
          <Bot className="w-3.5 h-3.5" /> Local Ollama AI Logs
        </button>
        <button onClick={() => setActiveTab('logs')} className={`px-4 py-2 rounded-xl font-bold ${activeTab === 'logs' ? 'bg-forest text-white' : 'bg-white text-gray-700'}`}>
          Audit Logs
        </button>
        <button onClick={() => setActiveTab('payments')} className={`px-4 py-2 rounded-xl font-bold flex items-center gap-1 ${activeTab === 'payments' ? 'bg-forest text-white' : 'bg-white text-gray-700'}`}>
          <CreditCard className="w-3.5 h-3.5" /> Cashfree Payments & Settlements
        </button>
      </div>

      {activeTab === 'doc_verification' && (
        <AdminDocumentVerificationPanel />
      )}

      {activeTab === 'overview' && (
        <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
          <div className="p-4 border-b border-earth-border flex justify-between items-center">
            <h3 className="text-sm font-bold text-gray-900">Users & Provider Verification Queue</h3>
            <span className="text-xs text-gray-500">{usersList.length} Accounts</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
                <tr>
                  <th className="py-2.5 px-4 font-bold">User</th>
                  <th className="py-2.5 px-4 font-bold">Contact</th>
                  <th className="py-2.5 px-4 font-bold">Role</th>
                  <th className="py-2.5 px-4 font-bold">Organization / Facility</th>
                  <th className="py-2.5 px-4 font-bold">Verification</th>
                  <th className="py-2.5 px-4 font-bold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {usersList.map((u) => {
                  const statusBadge = u.provider_verification || u.buyer_verification;
                  const canVerify = ['BUYER', 'TRANSPORT', 'STORAGE'].includes(u.role);
                  return (
                    <tr key={u.id} className="hover:bg-earth-subtle/30">
                      <td className="py-3 px-4 font-bold text-gray-900">
                        {u.name}
                        <span className="text-[10px] text-gray-500 block">{u.location}</span>
                      </td>
                      <td className="py-3 px-4 text-gray-700">
                        <div>{u.mobile}</div>
                        <div className="text-[10px] text-gray-400">{u.email}</div>
                      </td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">
                          {u.role} {u.is_super_admin ? '(SUPER)' : ''}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-gray-600">{u.business_name || '—'}</td>
                      <td className="py-3 px-4">
                        {statusBadge ? (
                          <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                            statusBadge === 'VERIFIED' ? 'bg-green-100 text-green-800' : statusBadge === 'REJECTED' ? 'bg-red-100 text-red-800' : 'bg-yellow-100 text-yellow-800'
                          }`}>
                            {statusBadge}
                          </span>
                        ) : (
                          <span className="text-gray-400">—</span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-right space-x-1">
                        {canVerify && (
                          <>
                            <button onClick={() => handleVerifyProvider(u.id, 'VERIFIED')} className="px-2.5 py-1 bg-green-50 text-green-800 border border-green-300 rounded-lg font-semibold text-[10px]">
                              Verify
                            </button>
                            <button onClick={() => handleVerifyProvider(u.id, 'REJECTED')} className="px-2.5 py-1 bg-red-50 text-red-800 border border-red-300 rounded-lg font-semibold text-[10px]">
                              Reject
                            </button>
                          </>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {activeTab === 'admins' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 text-xs">
          <form onSubmit={handleCreateInvite} className="bg-white rounded-2xl border border-earth-border p-5 space-y-3 shadow-sm">
            <h3 className="text-sm font-bold text-gray-900">Generate Secure Administrator Invite (Super Admin Only)</h3>
            <p className="text-[11px] text-gray-500">
              Public Administrator signup is blocked platform-wide. Only Super Admins can issue single-use invitation links.
            </p>
            {inviteMsg && <div className="p-2.5 rounded-xl bg-green-50 border border-green-200 text-green-800 font-bold">{inviteMsg}</div>}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <input type="email" required placeholder="Invited Admin Email *" value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)} className="px-3 py-2 border rounded-xl" />
              <input type="text" placeholder="Full Name" value={inviteName} onChange={(e) => setInviteName(e.target.value)} className="px-3 py-2 border rounded-xl" />
              <input type="text" placeholder="Department" value={inviteDept} onChange={(e) => setInviteDept(e.target.value)} className="px-3 py-2 border rounded-xl" />
              <input type="text" placeholder="Designation" value={inviteDesig} onChange={(e) => setInviteDesig(e.target.value)} className="px-3 py-2 border rounded-xl" />
              <input type="text" placeholder="Managed Region" value={inviteRegion} onChange={(e) => setInviteRegion(e.target.value)} className="px-3 py-2 border rounded-xl sm:col-span-2" />
            </div>
            <button type="submit" className="px-4 py-2 rounded-xl bg-forest text-white font-bold">Generate Single-Use Admin Invite</button>
          </form>

          <div className="bg-white rounded-2xl border border-earth-border p-5 space-y-3 shadow-sm">
            <h3 className="text-sm font-bold text-gray-900">Issued Admin Invitations</h3>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {invites.length === 0 ? (
                <div className="text-gray-400">No admin invitations generated yet.</div>
              ) : (
                invites.map((inv) => {
                  const link = `${window.location.origin}/register?invite=${inv.invite_token}`;
                  return (
                    <div key={inv.id} className="p-3 rounded-xl border border-gray-100 flex justify-between items-center gap-2">
                      <div>
                        <div className="font-bold text-gray-900">{inv.email}</div>
                        <div className="text-[10px] text-gray-500">{inv.designation} · {inv.is_used ? 'USED' : 'ACTIVE'}</div>
                      </div>
                      {!inv.is_used && (
                        <button
                          type="button"
                          onClick={() => {
                            navigator.clipboard?.writeText(link);
                            setCopiedToken(inv.invite_token);
                            setTimeout(() => setCopiedToken(''), 1500);
                          }}
                          className="px-2.5 py-1 rounded-lg bg-forest-50 text-forest font-bold flex items-center gap-1"
                        >
                          {copiedToken === inv.invite_token ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
                          Copy Link
                        </button>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'ai' && (
        <div className="bg-white rounded-2xl border border-earth-border p-5 space-y-4 text-xs shadow-sm">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="p-3 rounded-xl bg-gray-50 border"><div className="text-gray-500">Total AI Calls</div><div className="text-xl font-black">{aiUsage?.total_calls || 0}</div></div>
            <div className="p-3 rounded-xl bg-emerald-50 border"><div className="text-emerald-700">Ollama Calls</div><div className="text-xl font-black text-emerald-900">{aiUsage?.ollama_calls || 0}</div></div>
            <div className="p-3 rounded-xl bg-red-50 border"><div className="text-red-700">Offline / Errors</div><div className="text-xl font-black text-red-900">{aiUsage?.error_calls || 0}</div></div>
            <div className="p-3 rounded-xl bg-blue-50 border"><div className="text-blue-700">Total Tokens</div><div className="text-xl font-black text-blue-900">{aiUsage?.total_tokens || 0}</div></div>
          </div>
          <div className="divide-y divide-gray-100">
            {(aiUsage?.recent_logs || []).map((log) => (
              <div key={log.id} className="py-2.5 flex justify-between items-center">
                <div>
                  <span className="font-bold">{log.endpoint}</span> · <span className="text-gray-600">{log.provider}/{log.model_name}</span>
                  {log.error_code && <span className="ml-2 text-red-600 font-bold">({log.error_code})</span>}
                </div>
                <span className="text-[10px] text-gray-500">{log.total_tokens} tok · {log.latency_ms}ms · {log.status}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === 'logs' && (
        <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
          <div className="p-4 border-b border-earth-border"><h3 className="text-sm font-bold text-gray-900">Administrative Audit Trail</h3></div>
          <div className="divide-y divide-gray-100 text-xs">
            {auditLogs.length === 0 ? (
              <div className="p-8 text-center text-gray-500">No audit logs recorded yet.</div>
            ) : (
              auditLogs.map((log) => (
                <div key={log.id} className="p-3.5 flex justify-between items-center">
                  <div>
                    <span className="font-bold text-gray-900">{log.action}</span>
                    <span className="text-gray-500 ml-2">({log.resource_type})</span>
                    <p className="text-[11px] text-gray-600 mt-0.5">{log.details}</p>
                  </div>
                  <span className="text-[10px] text-gray-400">{new Date(log.created_at).toLocaleString()}</span>
                </div>
              ))
            )}
          </div>
        </div>
      )}
      {activeTab === 'payments' && (
        <div className="space-y-5 text-xs">
          {/* Gateway & Easy Split Summary */}
          <div className="bg-white rounded-2xl border border-earth-border p-5 shadow-sm flex flex-col md:flex-row justify-between gap-4">
            <div className="space-y-1">
              <h3 className="text-sm font-bold text-gray-900 flex items-center gap-1.5">
                <CreditCard className="w-4 h-4 text-forest" />
                Cashfree Payment Gateway ({paymentsOverview?.gateway_status?.environment || 'SANDBOX'} · v{paymentsOverview?.gateway_status?.api_version || '2026-01-01'})
              </h3>
              <p className="text-[11px] text-gray-600">
                Credentials Configured: <strong>{paymentsOverview?.gateway_status?.configured ? 'Yes' : 'No (set backend env vars)'}</strong> ·
                Easy Split Enabled: <strong>{paymentsOverview?.gateway_status?.easy_split_enabled ? 'ACTIVE' : paymentsOverview?.gateway_status?.easy_split_status || 'NOT_CONFIGURED'}</strong> ·
                Commission Rate: <strong>{paymentsOverview?.gateway_status?.platform_commission_percent ?? 2.5}%</strong>
              </p>
              {paymentsOverview?.gateway_status?.easy_split_message && (
                <p className="text-[11px] text-amber-800">{paymentsOverview.gateway_status.easy_split_message}</p>
              )}
            </div>
            <div className="flex flex-wrap gap-2 items-center">
              <button
                type="button"
                onClick={fetchAdminData}
                className="px-3 py-1.5 rounded-xl border border-gray-300 font-bold text-gray-700 inline-flex items-center gap-1"
              >
                <RefreshCw className="w-3.5 h-3.5" /> Refresh Ledger
              </button>
              <button
                type="button"
                onClick={() => setVendorModalOpen(true)}
                className="px-3 py-1.5 rounded-xl bg-forest text-white font-bold inline-flex items-center gap-1"
              >
                <Building2 className="w-3.5 h-3.5" /> Onboard Seller Vendor
              </button>
            </div>
          </div>

          {/* Payment Transactions + Search + Filter */}
          <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
            <div className="p-4 border-b border-earth-border space-y-3">
              <div className="flex flex-wrap justify-between items-center gap-2">
                <h3 className="text-sm font-bold text-gray-900">
                  Cashfree Transactions & Invoices ({paymentsOverview?.payments?.length || 0}) · Failed ({paymentsOverview?.failed_payments?.length || 0})
                </h3>
                <div className="relative w-full sm:w-64">
                  <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-gray-400" />
                  <input
                    type="text"
                    value={paymentSearch}
                    onChange={(e) => setPaymentSearch(e.target.value)}
                    placeholder="Search Order ID, Invoice, Buyer, Seller..."
                    className="w-full pl-8 pr-3 py-1.5 text-xs border border-earth-border rounded-xl focus:outline-none focus:ring-2 focus:ring-forest"
                  />
                </div>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {['ALL', 'PAID', 'EQUIPMENT_PURCHASE', 'CROP_AUCTION_PURCHASE', 'CROP_DIRECT_PURCHASE', 'REFUNDED', 'FAILED'].map((f) => (
                  <button
                    key={f}
                    type="button"
                    onClick={() => setPaymentFilter(f)}
                    className={`px-2.5 py-1 rounded-lg font-bold text-[10px] ${paymentFilter === f ? 'bg-forest text-white' : 'bg-gray-100 text-gray-700'}`}
                  >
                    {f}
                  </button>
                ))}
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
                  <tr>
                    <th className="py-2.5 px-3 font-bold">Cashfree Order / Invoice</th>
                    <th className="py-2.5 px-3 font-bold">Type & Item</th>
                    <th className="py-2.5 px-3 font-bold">Payer → Seller</th>
                    <th className="py-2.5 px-3 font-bold">Amount / Split</th>
                    <th className="py-2.5 px-3 font-bold">Payment Status</th>
                    <th className="py-2.5 px-3 font-bold">Settlement</th>
                    <th className="py-2.5 px-3 font-bold text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {(() => {
                    const q = paymentSearch.trim().toLowerCase();
                    const filtered = (paymentsOverview?.payments || []).filter((p) => {
                      if (paymentFilter === 'PAID' && p.payment_status !== 'PAID') return false;
                      else if (paymentFilter === 'FAILED' && !['FAILED', 'EXPIRED', 'CANCELLED'].includes(p.payment_status)) return false;
                      else if (paymentFilter === 'REFUNDED' && !['REFUNDED', 'PARTIALLY_REFUNDED', 'REFUND_PENDING'].includes(p.payment_status)) return false;
                      else if (!['ALL', 'PAID', 'FAILED', 'REFUNDED'].includes(paymentFilter) && p.payment_type !== paymentFilter) return false;
                      if (!q) return true;
                      return (
                        (p.cashfree_order_id || '').toLowerCase().includes(q) ||
                        (p.cf_payment_id || '').toLowerCase().includes(q) ||
                        (p.invoice_number || '').toLowerCase().includes(q) ||
                        (p.payer_name || '').toLowerCase().includes(q) ||
                        (p.seller_name || '').toLowerCase().includes(q) ||
                        (p.item_summary || '').toLowerCase().includes(q)
                      );
                    });
                    if (filtered.length === 0) {
                      return (
                        <tr>
                          <td colSpan={7} className="py-10 text-center text-gray-500 text-xs">
                            No transactions available matching current filters.
                          </td>
                        </tr>
                      );
                    }
                    return filtered.map((p) => (
                      <tr key={p.id} className="hover:bg-earth-subtle/30">
                        <td className="py-2.5 px-3 font-mono">
                          <div className="font-bold text-gray-900">{p.cashfree_order_id}</div>
                          {p.cf_payment_id && <div className="text-[10px] text-gray-500">PG: {p.cf_payment_id}</div>}
                          {p.invoice_number && <div className="text-[10px] text-emerald-700 font-bold">Inv: {p.invoice_number}</div>}
                        </td>
                        <td className="py-2.5 px-3">
                          <div className="font-bold">{p.payment_type}</div>
                          <div className="text-[10px] text-gray-500">{p.item_summary || '—'}</div>
                        </td>
                        <td className="py-2.5 px-3 text-[11px]">
                          {p.payer_name || `#${p.payer_user_id}`} → {p.seller_name || `#${p.seller_user_id || '-'}`}
                        </td>
                        <td className="py-2.5 px-3">
                          <div className="font-bold text-forest">₹{p.total_amount.toLocaleString()}</div>
                          <div className="text-[10px] text-gray-500">
                            Seller: ₹{p.seller_share_amount} · Fee: ₹{p.platform_commission_amount}
                          </div>
                        </td>
                        <td className="py-2.5 px-3">
                          <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                            p.payment_status === 'PAID'
                              ? 'bg-green-100 text-green-800'
                              : ['FAILED', 'EXPIRED', 'CANCELLED'].includes(p.payment_status)
                              ? 'bg-red-100 text-red-800'
                              : 'bg-amber-100 text-amber-800'
                          }`}>
                            {p.payment_status}
                          </span>
                          {p.failure_reason && <div className="text-[10px] text-red-600 mt-0.5">{p.failure_reason}</div>}
                        </td>
                        <td className="py-2.5 px-3">
                          <span className="font-semibold">{p.settlement_status}</span>
                          {p.settlement_utr && <div className="text-[10px] font-mono text-gray-500">UTR: {p.settlement_utr}</div>}
                        </td>
                        <td className="py-2.5 px-3 text-right space-x-1 whitespace-nowrap">
                          {['PAID', 'PARTIALLY_REFUNDED', 'REFUNDED', 'REFUND_PENDING'].includes(p.payment_status) && (
                            <button
                              type="button"
                              onClick={async () => {
                                try {
                                  if (p.invoice_id) {
                                    await invoiceService.downloadPdfBlob(p.invoice_id, `${p.invoice_number || p.cashfree_order_id}.pdf`);
                                  } else {
                                    await invoiceService.downloadByPaymentId(p.id);
                                  }
                                } catch (err) {
                                  alert(err.response?.data?.detail || 'Verified PDF invoice not available.');
                                }
                              }}
                              className="px-2 py-1 rounded bg-emerald-700 text-white font-bold text-[10px] inline-flex items-center gap-0.5 hover:bg-emerald-800"
                            >
                              <Download className="w-3 h-3" /> Invoice
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={async () => {
                              try {
                                await paymentService.verifyOrderPayment(p.cashfree_order_id);
                                fetchAdminData();
                              } catch (err) {
                                alert(err.response?.data?.detail || 'Verify failed');
                              }
                            }}
                            className="px-2 py-1 rounded bg-blue-50 text-blue-700 font-bold text-[10px]"
                          >
                            Verify
                          </button>
                          {['PAID', 'PARTIALLY_REFUNDED'].includes(p.payment_status) && (
                            <button
                              type="button"
                              onClick={() => {
                                setRefundTarget(p);
                                setRefundAmount(String(p.total_amount));
                              }}
                              className="px-2 py-1 rounded bg-red-50 text-red-700 font-bold text-[10px] inline-flex items-center gap-0.5"
                            >
                              <RotateCcw className="w-3 h-3" /> Refund
                            </button>
                          )}
                        </td>
                      </tr>
                    ));
                  })()}
                </tbody>
              </table>
            </div>
          </div>

          {/* Refunds & Vendors Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="bg-white rounded-2xl border border-earth-border p-5 shadow-sm space-y-3">
              <h3 className="text-sm font-bold text-gray-900">Easy Split Onboarded Sellers ({paymentsOverview?.vendors?.length || 0})</h3>
              <div className="divide-y divide-gray-100 max-h-60 overflow-y-auto">
                {(paymentsOverview?.vendors || []).map((v) => (
                  <div key={v.id} className="py-2.5 flex justify-between items-center">
                    <div>
                      <div className="font-bold text-gray-900">{v.name} ({v.seller_role})</div>
                      <div className="text-[10px] text-gray-500 font-mono">
                        {v.vendor_id} · A/C ****{v.bank_account_last4} ({v.ifsc_code})
                      </div>
                    </div>
                    <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${v.easy_split_status === 'ACTIVE' ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-800'}`}>
                      {v.easy_split_status}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-earth-border p-5 shadow-sm space-y-3">
              <h3 className="text-sm font-bold text-gray-900">
                Refunds ({paymentsOverview?.refunds?.length || 0}) & Webhook Events ({paymentsOverview?.webhook_logs?.length || 0})
              </h3>
              <div className="divide-y divide-gray-100 max-h-60 overflow-y-auto">
                {(paymentsOverview?.refunds || []).map((r) => (
                  <div key={r.id} className="py-2 flex justify-between items-center">
                    <div>
                      <span className="font-bold font-mono">{r.refund_id}</span> · ₹{r.refund_amount}
                      <p className="text-[10px] text-gray-500">{r.reason}</p>
                    </div>
                    <span className="px-2 py-0.5 rounded bg-gray-100 font-bold text-[10px]">{r.refund_status}</span>
                  </div>
                ))}
                {(paymentsOverview?.webhook_logs || []).map((w) => (
                  <div key={w.id} className="py-2 flex justify-between items-center">
                    <div>
                      <span className="font-bold">{w.event_type}</span> · <span className="font-mono">{w.cashfree_order_id || '—'}</span>
                      <p className="text-[10px] text-gray-500">Sig Valid: {String(w.signature_valid)} · {w.error_detail || 'OK'}</p>
                    </div>
                    <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-800 font-bold text-[10px]">{w.processing_status}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Refund Confirmation Modal */}
      {refundTarget && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              try {
                await paymentService.createRefund(refundTarget.id, {
                  refund_amount: parseFloat(refundAmount),
                  reason: refundReason
                });
                setRefundTarget(null);
                fetchAdminData();
              } catch (err) {
                alert(err.response?.data?.detail || 'Refund initiation failed');
              }
            }}
            className="bg-white rounded-2xl max-w-sm w-full p-5 space-y-3 shadow-2xl text-xs"
          >
            <h3 className="font-bold text-sm text-gray-900">Initiate Cashfree Refund ({refundTarget.cashfree_order_id})</h3>
            <div>
              <label className="font-bold block mb-1">Refund Amount (INR) *</label>
              <input
                type="number"
                step="0.01"
                min="1"
                max={refundTarget.total_amount}
                required
                value={refundAmount}
                onChange={(e) => setRefundAmount(e.target.value)}
                className="w-full px-3 py-2 border rounded-xl"
              />
            </div>
            <div>
              <label className="font-bold block mb-1">Reason *</label>
              <input
                type="text"
                required
                value={refundReason}
                onChange={(e) => setRefundReason(e.target.value)}
                className="w-full px-3 py-2 border rounded-xl"
              />
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setRefundTarget(null)} className="px-3 py-1.5 rounded-lg border">Cancel</button>
              <button type="submit" className="px-3 py-1.5 rounded-lg bg-red-600 text-white font-bold">Submit Refund</button>
            </div>
          </form>
        </div>
      )}

      <VendorOnboardingModal
        isOpen={vendorModalOpen}
        onClose={() => setVendorModalOpen(false)}
        onSaved={fetchAdminData}
        defaultUser={user}
      />
    </div>
  );
};

export default AdminDashboard;
