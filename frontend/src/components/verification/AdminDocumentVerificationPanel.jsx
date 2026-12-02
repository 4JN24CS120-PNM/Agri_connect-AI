import React, { useState, useEffect } from 'react';
import {
  ShieldCheck,
  ShieldAlert,
  Clock,
  CheckCircle2,
  AlertTriangle,
  FileText,
  Eye,
  RefreshCw,
  Search,
  Filter,
  Check,
  X,
  UserCheck,
  Truck,
  Warehouse,
  ShoppingBag,
  Sprout,
  Calendar,
  MessageSquare,
  History,
  Shield,
  Wrench,
  Building2
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import verificationService from '../../services/verificationService';

const BASE_ROLE_TABS = [
  { id: 'FARMER', label: 'Farmers', icon: Sprout },
  { id: 'BUYER', label: 'Buyers', icon: ShoppingBag },
  { id: 'TRANSPORT', label: 'Transporters', icon: Truck },
  { id: 'STORAGE', label: 'Warehouse Owners', icon: Warehouse },
];

const STATUS_BADGES = {
  APPROVED: { label: 'Approved', bg: 'bg-emerald-100 text-emerald-800 border-emerald-300' },
  PENDING_REVIEW: { label: 'Pending Review', bg: 'bg-blue-100 text-blue-800 border-blue-300' },
  UNDER_REVIEW: { label: 'Under Review', bg: 'bg-amber-100 text-amber-800 border-amber-300' },
  RESUBMISSION_REQUIRED: { label: 'Resubmission Req.', bg: 'bg-orange-100 text-orange-800 border-orange-300' },
  REJECTED: { label: 'Rejected', bg: 'bg-rose-100 text-rose-800 border-rose-300' },
  NOT_SUBMITTED: { label: 'Not Submitted', bg: 'bg-gray-100 text-gray-700 border-gray-300' },
};

export default function AdminDocumentVerificationPanel() {
  const { user } = useAuth();
  const isSuperAdmin = Boolean(user?.is_super_admin);

  const [activeRole, setActiveRole] = useState('FARMER');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');
  const [verifications, setVerifications] = useState([]);
  const [pendingCounts, setPendingCounts] = useState({});
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');

  // Super-Admin only: Administrator Account Setup Requests state
  const [adminRequests, setAdminRequests] = useState([]);
  const [adminReqPendingCount, setAdminReqPendingCount] = useState(0);
  const [selectedAdminReq, setSelectedAdminReq] = useState(null);
  const [adminReqReason, setAdminReqReason] = useState('');
  const [adminReqActionType, setAdminReqActionType] = useState('');
  const [grantSuperAdmin, setGrantSuperAdmin] = useState(false);

  // Selected User for Review Modal
  const [selectedVerification, setSelectedVerification] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [actionReason, setActionReason] = useState('');
  const [actionType, setActionType] = useState(''); // 'REJECT' | 'REQUEST_RESUBMISSION'
  const [actionSubmitting, setActionSubmitting] = useState(false);

  // Document Preview
  const [previewDoc, setPreviewDoc] = useState(null);

  const openSecurePreview = async (doc) => {
    try {
      const authorizedUrl = await verificationService.getAuthorizedPreviewUrl(doc.id);
      setPreviewDoc({ ...doc, authorizedUrl });
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to open secure document preview.');
    }
  };

  const openAdminReqDocPreview = async (req) => {
    try {
      const authorizedUrl = await verificationService.getAdminRequestDocPreviewUrl(req.id);
      setPreviewDoc({
        id: req.id,
        file_name: req.document_name || 'Authorization Document',
        document_type: req.document_type || 'ADMIN_AUTHORIZATION_ID',
        mime_type: (req.document_name || '').toLowerCase().endsWith('.pdf') ? 'application/pdf' : 'image/png',
        authorizedUrl,
      });
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to preview authorization document.');
    }
  };

  const fetchVerifications = async () => {
    try {
      setLoading(true);
      setErrorMsg('');
      if (activeRole === 'ADMIN_REQUESTS') {
        if (!isSuperAdmin) {
          setAdminRequests([]);
          setLoading(false);
          return;
        }
        const data = await verificationService.getAdminAccountRequests(statusFilter, searchQuery);
        setAdminRequests(data.requests || []);
        setAdminReqPendingCount(data.pending_count || 0);
      } else {
        const data = await verificationService.getAdminVerificationList(activeRole, statusFilter, searchQuery);
        setVerifications(data.items || []);
        setPendingCounts(data.pending_counts_by_role || {});
        if (isSuperAdmin) {
          verificationService.getAdminAccountRequests('ALL', '').then((ar) => {
            setAdminReqPendingCount(ar?.pending_count || 0);
          }).catch(() => {});
        }
      }
    } catch (err) {
      console.error('Failed to load admin verifications:', err);
      setErrorMsg(err.response?.data?.detail || 'Failed to fetch verification list.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchVerifications();
  }, [activeRole, statusFilter]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchVerifications();
  };

  const openReviewModal = async (v) => {
    try {
      setDetailLoading(true);
      setActionType('');
      setActionReason('');
      setSelectedVerification(v);
      const detail = await verificationService.getAdminVerificationDetail(v.id);
      setSelectedVerification(detail);
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to load verification details');
    } finally {
      setDetailLoading(false);
    }
  };

  const handleAction = async (action) => {
    if (['REJECT', 'REQUEST_RESUBMISSION'].includes(action) && !actionReason.trim()) {
      alert('Please enter a reason or feedback for the user explaining this decision.');
      return;
    }

    try {
      setActionSubmitting(true);
      const updated = await verificationService.adminAction(
        selectedVerification.id,
        action,
        actionReason.trim() || null
      );
      setSelectedVerification(updated);
      setActionType('');
      setActionReason('');
      fetchVerifications();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to execute verification action');
    } finally {
      setActionSubmitting(false);
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-earth-border shadow-xs overflow-hidden space-y-6">
      {/* Header */}
      <div className="p-6 border-b border-earth-border bg-earth-subtle/30 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-forest text-harvest text-xs font-bold mb-2">
            <ShieldCheck className="w-4 h-4" />
            Administrator Document Verification Queue
          </div>
          <h2 className="text-xl font-black text-gray-900">User Identity & Role Credential Approval</h2>
          <p className="text-xs text-gray-500 mt-0.5">
            Review uploaded land records, GST certificates, vehicle permits, and warehouse registrations across all 4 supported roles.
          </p>
        </div>

        <button
          onClick={fetchVerifications}
          className="self-start sm:self-auto px-3.5 py-2 bg-white text-gray-700 hover:text-gray-900 rounded-xl text-xs font-bold border border-gray-200 flex items-center gap-1.5 shadow-xs transition-colors"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh List
        </button>
      </div>

      <div className="px-6 space-y-4">
        {/* Role Tabs (5 Primary Tabs when Super Admin) */}
        <div className={`grid grid-cols-2 ${isSuperAdmin ? 'md:grid-cols-5' : 'md:grid-cols-4'} gap-2`}>
          {BASE_ROLE_TABS.map((tab) => {
            const Icon = tab.icon;
            const count = pendingCounts[tab.id] || 0;
            const isActive = activeRole === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveRole(tab.id)}
                className={`p-3.5 rounded-xl border text-left transition-all flex items-center justify-between ${
                  isActive
                    ? 'border-forest bg-forest text-white shadow-xs'
                    : 'border-earth-border bg-white text-gray-700 hover:border-forest/40'
                }`}
              >
                <div className="flex items-center gap-2">
                  <Icon className={`w-4 h-4 ${isActive ? 'text-harvest' : 'text-forest'}`} />
                  <span className="text-xs font-bold">{tab.label}</span>
                </div>
                {count > 0 && (
                  <span
                    className={`px-2 py-0.5 rounded-full text-[10px] font-black ${
                      isActive ? 'bg-harvest text-gray-900' : 'bg-amber-100 text-amber-800'
                    }`}
                  >
                    {count} pending
                  </span>
                )}
              </button>
            );
          })}
          {isSuperAdmin && (
            <button
              onClick={() => setActiveRole('ADMIN_REQUESTS')}
              className={`p-3.5 rounded-xl border text-left transition-all flex items-center justify-between ${
                activeRole === 'ADMIN_REQUESTS'
                  ? 'border-amber-700 bg-amber-900 text-white shadow-xs'
                  : 'border-amber-300 bg-amber-50/70 text-amber-950 hover:border-amber-500'
              }`}
            >
              <div className="flex items-center gap-2">
                <Shield className={`w-4 h-4 ${activeRole === 'ADMIN_REQUESTS' ? 'text-amber-300' : 'text-amber-700'}`} />
                <span className="text-xs font-bold">Admin Requests</span>
              </div>
              {adminReqPendingCount > 0 && (
                <span
                  className={`px-2 py-0.5 rounded-full text-[10px] font-black ${
                    activeRole === 'ADMIN_REQUESTS' ? 'bg-amber-300 text-gray-950' : 'bg-amber-200 text-amber-950'
                  }`}
                >
                  {adminReqPendingCount} pending
                </span>
              )}
            </button>
          )}
        </div>

        {/* Filter and Search Bar */}
        <div className="flex flex-col md:flex-row gap-3 items-center justify-between pt-2">
          <form onSubmit={handleSearchSubmit} className="flex-1 w-full flex items-center gap-2">
            <div className="relative flex-1">
              <Search className="w-4 h-4 absolute left-3 top-3 text-gray-400" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={activeRole === 'ADMIN_REQUESTS' ? 'Search admin requests by name, org, department, request code...' : 'Search by user name, mobile, or email...'}
                className="w-full text-xs pl-9 pr-4 py-2.5 rounded-xl border border-earth-border bg-white focus:outline-none focus:ring-2 focus:ring-forest"
              />
            </div>
            <button
              type="submit"
              className="px-4 py-2.5 bg-forest hover:bg-forest-light text-white text-xs font-bold rounded-xl"
            >
              Search
            </button>
          </form>

          <div className="w-full md:w-auto flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setActiveRole(activeRole === 'EQUIPMENT_OWNER' ? 'FARMER' : 'EQUIPMENT_OWNER')}
              className={`px-3 py-2 rounded-xl text-xs font-bold border inline-flex items-center gap-1 ${
                activeRole === 'EQUIPMENT_OWNER' ? 'bg-forest text-white border-forest' : 'bg-white text-gray-700 border-earth-border'
              }`}
            >
              <Wrench className="w-3.5 h-3.5" /> Equipment Owners {pendingCounts.EQUIPMENT_OWNER > 0 ? `(${pendingCounts.EQUIPMENT_OWNER})` : ''}
            </button>
            <Filter className="w-4 h-4 text-gray-400" />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="text-xs rounded-xl border border-earth-border bg-white p-2.5 font-medium focus:outline-none focus:ring-2 focus:ring-forest"
            >
              <option value="ALL">All Statuses</option>
              <option value="PENDING_REVIEW">Pending Review</option>
              <option value="UNDER_REVIEW">Under Review</option>
              <option value="APPROVED">Approved</option>
              <option value="RESUBMISSION_REQUIRED">Resubmission Required</option>
              <option value="REJECTED">Rejected</option>
              {activeRole !== 'ADMIN_REQUESTS' && <option value="NOT_SUBMITTED">Not Submitted</option>}
            </select>
          </div>
        </div>

        {errorMsg && (
          <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium">
            {errorMsg}
          </div>
        )}

        {/* Administrator Account Requests View (Super Admin Only) */}
        {activeRole === 'ADMIN_REQUESTS' ? (
          loading ? (
            <div className="py-12 text-center text-xs text-gray-500 flex items-center justify-center gap-2">
              <RefreshCw className="w-4 h-4 animate-spin text-amber-700" />
              Loading administrator account setup requests...
            </div>
          ) : adminRequests.length === 0 ? (
            <div className="py-12 text-center bg-gray-50 rounded-2xl border border-dashed border-gray-200">
              <Shield className="w-8 h-8 mx-auto text-gray-400 mb-2" />
              <p className="text-xs font-bold text-gray-700">No administrator requests available</p>
              <p className="text-[11px] text-gray-400 mt-0.5">
                Pending administrator registration requests submitted from the separate Admin Setup portal will appear here for Super Administrator approval.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto border border-earth-border rounded-xl">
              <table className="w-full text-left text-xs">
                <thead className="bg-amber-50/70 text-gray-700 border-b border-earth-border">
                  <tr>
                    <th className="py-3 px-4 font-bold">Request / Applicant</th>
                    <th className="py-3 px-4 font-bold">Official Contact</th>
                    <th className="py-3 px-4 font-bold">Organization & Role</th>
                    <th className="py-3 px-4 font-bold">Authorization Doc</th>
                    <th className="py-3 px-4 font-bold">Status</th>
                    <th className="py-3 px-4 font-bold">Submitted</th>
                    <th className="py-3 px-4 font-bold text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {adminRequests.map((req) => {
                    const badge = STATUS_BADGES[req.status] || STATUS_BADGES.PENDING_REVIEW;
                    return (
                      <tr key={req.id} className="hover:bg-amber-50/30">
                        <td className="py-3 px-4">
                          <div className="font-bold text-gray-900">{req.name}</div>
                          <div className="text-[10px] font-mono text-gray-500">{req.request_code}</div>
                        </td>
                        <td className="py-3 px-4">
                          <div className="text-gray-800">{req.email}</div>
                          <div className="text-[10px] text-gray-500">{req.mobile} · {req.location}</div>
                        </td>
                        <td className="py-3 px-4">
                          <div className="font-semibold text-gray-800">{req.organization}</div>
                          <div className="text-[10px] text-gray-500">{req.designation} ({req.department})</div>
                        </td>
                        <td className="py-3 px-4">
                          {req.document_name ? (
                            <button
                              type="button"
                              onClick={() => openAdminReqDocPreview(req)}
                              className="px-2.5 py-1 rounded-lg bg-forest/10 text-forest font-bold text-[10px] inline-flex items-center gap-1"
                            >
                              <Eye className="w-3 h-3" /> View Doc
                            </button>
                          ) : (
                            <span className="text-[10px] text-gray-400">Not uploaded</span>
                          )}
                        </td>
                        <td className="py-3 px-4">
                          <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${badge.bg}`}>
                            {badge.label}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-[11px] text-gray-500">
                          {new Date(req.submitted_at).toLocaleDateString()}
                        </td>
                        <td className="py-3 px-4 text-right">
                          <button
                            type="button"
                            onClick={() => {
                              setSelectedAdminReq(req);
                              setAdminReqActionType('');
                              setAdminReqReason('');
                              setGrantSuperAdmin(false);
                            }}
                            className="px-3 py-1.5 bg-amber-800 hover:bg-amber-900 text-white text-xs font-bold rounded-lg shadow-xs"
                          >
                            Inspect & Decide
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )
        ) : loading ? (
          <div className="py-12 text-center text-xs text-gray-500 flex items-center justify-center gap-2">
            <RefreshCw className="w-4 h-4 animate-spin text-forest" />
            Loading verification submissions...
          </div>
        ) : verifications.length === 0 ? (
          <div className="py-12 text-center bg-gray-50 rounded-2xl border border-dashed border-gray-200">
            <FileText className="w-8 h-8 mx-auto text-gray-400 mb-2" />
            <p className="text-xs font-bold text-gray-700">No verification records found</p>
            <p className="text-[11px] text-gray-400 mt-0.5">
              No users matching the selected role and filter criteria.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto border border-earth-border rounded-xl">
            <table className="w-full text-left text-xs">
              <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
                <tr>
                  <th className="py-3 px-4 font-bold">User</th>
                  <th className="py-3 px-4 font-bold">Contact</th>
                  <th className="py-3 px-4 font-bold">Role Profile</th>
                  <th className="py-3 px-4 font-bold text-center">Docs</th>
                  <th className="py-3 px-4 font-bold">Status</th>
                  <th className="py-3 px-4 font-bold">Registered / Submitted</th>
                  <th className="py-3 px-4 font-bold text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {verifications.map((v) => {
                  const badge = STATUS_BADGES[v.verification_status] || STATUS_BADGES.NOT_SUBMITTED;
                  return (
                    <tr key={v.id} className="hover:bg-gray-50/70 transition-colors">
                      <td className="py-3 px-4">
                        <div className="font-bold text-gray-900">{v.user?.name}</div>
                        <div className="text-[10px] text-gray-400 font-mono">ID: #{v.user?.id}</div>
                      </td>
                      <td className="py-3 px-4">
                        <div className="text-gray-800">{v.user?.mobile || 'No mobile'}</div>
                        <div className="text-[10px] text-gray-500">{v.user?.email || 'No email'}</div>
                      </td>
                      <td className="py-3 px-4">
                        <span className="font-semibold text-gray-700">{v.role}</span>
                        {v.user?.location && (
                          <div className="text-[10px] text-gray-400 truncate max-w-[150px]">
                            {v.user.location}
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-4 text-center">
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-gray-100 text-gray-700">
                          {v.documents?.length || 0}
                        </span>
                      </td>
                      <td className="py-3 px-4">
                        <span
                          className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${badge.bg}`}
                        >
                          {badge.label}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-gray-500 text-[11px]">
                        <div>Reg: {v.registered_at ? new Date(v.registered_at).toLocaleDateString() : '—'}</div>
                        <div>Doc: {v.submitted_at ? new Date(v.submitted_at).toLocaleDateString() : '—'}</div>
                      </td>
                      <td className="py-3 px-4 text-right">
                        <button
                          onClick={() => openReviewModal(v)}
                          className="px-3 py-1.5 bg-forest hover:bg-forest-light text-white text-xs font-bold rounded-lg shadow-xs transition-colors"
                        >
                          Review & Verify
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="h-2"></div>

      {/* Review Modal */}
      {selectedVerification && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-3xl w-full max-h-[92vh] flex flex-col shadow-2xl overflow-hidden">
            {/* Modal Header */}
            <div className="p-5 border-b border-earth-border bg-earth-subtle/40 flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-base font-black text-gray-900">
                    Review Verification: {selectedVerification.user?.name}
                  </h3>
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${
                      (STATUS_BADGES[selectedVerification.verification_status] || STATUS_BADGES.NOT_SUBMITTED).bg
                    }`}
                  >
                    {(STATUS_BADGES[selectedVerification.verification_status] || STATUS_BADGES.NOT_SUBMITTED).label}
                  </span>
                </div>
                <p className="text-xs text-gray-500 mt-0.5">
                  Role: <strong>{selectedVerification.role}</strong> • User ID: #{selectedVerification.user?.id} • Mobile: {selectedVerification.user?.mobile || 'N/A'}
                </p>
              </div>
              <button
                onClick={() => setSelectedVerification(null)}
                className="p-1.5 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-6 overflow-y-auto space-y-6 flex-1">
              {/* Uploaded Documents List */}
              <div>
                <h4 className="text-xs font-bold text-gray-900 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                  <FileText className="w-4 h-4 text-forest" />
                  Uploaded Verification Documents ({selectedVerification.documents?.length || 0})
                </h4>

                {!selectedVerification.documents || selectedVerification.documents.length === 0 ? (
                  <div className="p-4 rounded-xl bg-gray-50 border border-gray-200 text-xs text-gray-500">
                    User has not uploaded any documents yet.
                  </div>
                ) : (
                  <div className="space-y-2">
                    {selectedVerification.documents.map((doc) => (
                      <div
                        key={doc.id}
                        className="p-3.5 rounded-xl border border-earth-border bg-white flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-xs"
                      >
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="text-xs font-bold text-gray-900">
                              {doc.document_type?.replace(/_/g, ' ')}
                            </span>
                            <span
                              className={`px-2 py-0.2 rounded-md text-[9px] font-bold ${
                                (STATUS_BADGES[doc.status] || STATUS_BADGES.PENDING_REVIEW).bg
                              }`}
                            >
                              {doc.status}
                            </span>
                          </div>
                          <p className="text-[11px] text-gray-500 mt-0.5">{doc.file_name}</p>
                          {doc.document_number && (
                            <p className="text-[10px] text-gray-400">Ref: {doc.document_number}</p>
                          )}
                          {doc.expiry_date && (
                            <p className="text-[10px] text-amber-700">
                              Expires: {new Date(doc.expiry_date).toLocaleDateString()}
                            </p>
                          )}
                        </div>

                        <div className="flex items-center gap-2">
                          <button
                            onClick={() => openSecurePreview(doc)}
                            className="px-3 py-1.5 bg-forest/10 hover:bg-forest/20 text-forest text-xs font-bold rounded-lg flex items-center gap-1"
                          >
                            <Eye className="w-3.5 h-3.5" />
                            Preview
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Action Section */}
              <div className="p-4 rounded-xl bg-earth-subtle/50 border border-earth-border space-y-3">
                <h4 className="text-xs font-bold text-gray-900 uppercase tracking-wider">
                  Administrator Review Actions
                </h4>

                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={() => handleAction('APPROVE')}
                    disabled={actionSubmitting}
                    className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold rounded-xl shadow-xs flex items-center gap-1.5 transition-colors"
                  >
                    <Check className="w-4 h-4" />
                    Approve Verification
                  </button>

                  <button
                    onClick={() => handleAction('MARK_UNDER_REVIEW')}
                    disabled={actionSubmitting}
                    className="px-4 py-2 bg-amber-600 hover:bg-amber-700 text-white text-xs font-bold rounded-xl shadow-xs flex items-center gap-1.5 transition-colors"
                  >
                    <Clock className="w-4 h-4" />
                    Mark Under Review
                  </button>

                  <button
                    onClick={() => setActionType('REQUEST_RESUBMISSION')}
                    className="px-4 py-2 bg-orange-600 hover:bg-orange-700 text-white text-xs font-bold rounded-xl shadow-xs flex items-center gap-1.5 transition-colors"
                  >
                    <AlertTriangle className="w-4 h-4" />
                    Request Resubmission
                  </button>

                  <button
                    onClick={() => setActionType('REJECT')}
                    className="px-4 py-2 bg-rose-600 hover:bg-rose-700 text-white text-xs font-bold rounded-xl shadow-xs flex items-center gap-1.5 transition-colors"
                  >
                    <X className="w-4 h-4" />
                    Reject Verification
                  </button>
                </div>

                {/* Reason Input Box when Rejecting or Requesting Resubmission */}
                {actionType && (
                  <div className="pt-3 border-t border-gray-200 space-y-2">
                    <label className="block text-xs font-bold text-gray-800">
                      Feedback / Reason for {actionType === 'REJECT' ? 'Rejection' : 'Resubmission Request'} *
                    </label>
                    <textarea
                      rows={3}
                      value={actionReason}
                      onChange={(e) => setActionReason(e.target.value)}
                      placeholder={
                        actionType === 'REJECT'
                          ? 'Explain why the documents cannot be accepted (e.g. illegible photocopy, expired licence)...'
                          : 'Explain what corrections are required from the user before approval...'
                      }
                      className="w-full text-xs rounded-xl border border-earth-border p-3 focus:outline-none focus:ring-2 focus:ring-forest bg-white"
                      required
                    />
                    <div className="flex gap-2 justify-end">
                      <button
                        onClick={() => {
                          setActionType('');
                          setActionReason('');
                        }}
                        className="px-3 py-1.5 bg-gray-200 text-gray-700 text-xs font-bold rounded-lg"
                      >
                        Cancel
                      </button>
                      <button
                        onClick={() => handleAction(actionType)}
                        disabled={actionSubmitting || !actionReason.trim()}
                        className={`px-4 py-1.5 text-white text-xs font-bold rounded-lg shadow-xs ${
                          actionType === 'REJECT' ? 'bg-rose-600 hover:bg-rose-700' : 'bg-orange-600 hover:bg-orange-700'
                        } disabled:opacity-50`}
                      >
                        {actionSubmitting ? 'Submitting...' : `Confirm ${actionType.replace(/_/g, ' ')}`}
                      </button>
                    </div>
                  </div>
                )}
              </div>

              {/* Audit Log History */}
              {selectedVerification.audit_logs && selectedVerification.audit_logs.length > 0 && (
                <div>
                  <h4 className="text-xs font-bold text-gray-900 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                    <History className="w-4 h-4 text-forest" />
                    Audit Trail History
                  </h4>
                  <div className="space-y-1.5 max-h-48 overflow-y-auto">
                    {selectedVerification.audit_logs.map((log) => (
                      <div
                        key={log.id}
                        className="p-2.5 rounded-lg bg-gray-50 border border-gray-200 text-xs flex justify-between items-start"
                      >
                        <div>
                          <div className="font-bold text-gray-800">
                            {log.action?.replace(/_/g, ' ')}
                            {(log.admin_name || log.admin_id) && <span className="font-normal text-gray-500"> by {log.admin_name || `Admin #${log.admin_id}`}</span>}
                          </div>
                          {log.reason && (
                            <p className="text-[11px] text-gray-600 mt-0.5">"{log.reason}"</p>
                          )}
                        </div>
                        <span className="text-[10px] text-gray-400 whitespace-nowrap">
                          {new Date(log.created_at).toLocaleString()}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Modal Footer */}
            <div className="p-4 border-t border-earth-border bg-white flex justify-end">
              <button
                onClick={() => setSelectedVerification(null)}
                className="px-4 py-2 bg-gray-200 hover:bg-gray-300 text-gray-800 text-xs font-bold rounded-xl"
              >
                Close Review
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Inline Document Preview Modal */}
      {previewDoc && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-4xl w-full max-h-[90vh] flex flex-col shadow-2xl overflow-hidden">
            <div className="p-4 border-b border-earth-border flex items-center justify-between bg-earth-subtle/50">
              <div>
                <h3 className="text-sm font-bold text-gray-900">{previewDoc.file_name}</h3>
                <p className="text-xs text-gray-500">
                  {previewDoc.document_type?.replace(/_/g, ' ')} • Admin Preview
                </p>
              </div>
              <button
                onClick={() => setPreviewDoc(null)}
                className="p-1.5 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-4 flex-1 overflow-auto bg-gray-100 flex items-center justify-center min-h-[400px]">
              {previewDoc.mime_type === 'application/pdf' ? (
                <iframe
                  src={previewDoc.authorizedUrl}
                  title="Document Preview"
                  className="w-full h-[600px] rounded-xl border border-gray-300 bg-white"
                />
              ) : (
                <img
                  src={previewDoc.authorizedUrl}
                  alt="Document Preview"
                  className="max-h-[600px] object-contain rounded-xl shadow-xs"
                />
              )}
            </div>

            <div className="p-3 border-t border-earth-border bg-white flex justify-end">
              <button
                onClick={() => setPreviewDoc(null)}
                className="px-4 py-2 bg-gray-200 hover:bg-gray-300 text-gray-800 text-xs font-bold rounded-xl"
              >
                Close Preview
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Super Admin Review Modal for Administrator Account Setup Requests */}
      {selectedAdminReq && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-xl w-full p-6 shadow-2xl space-y-4 text-xs">
            <div className="flex items-start justify-between border-b border-gray-200 pb-3">
              <div>
                <span className="text-[10px] font-bold uppercase text-amber-700">Super Administrator Decision Required</span>
                <h3 className="text-base font-black text-gray-900">{selectedAdminReq.name}</h3>
                <p className="text-gray-500">{selectedAdminReq.request_code} · {selectedAdminReq.organization}</p>
              </div>
              <button onClick={() => setSelectedAdminReq(null)} className="p-1 text-gray-400 hover:text-gray-700">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-3.5 rounded-xl bg-amber-50/60 border border-amber-200 space-y-1">
              <div><strong>Email:</strong> {selectedAdminReq.email}</div>
              <div><strong>Mobile:</strong> {selectedAdminReq.mobile}</div>
              <div><strong>Designation & Department:</strong> {selectedAdminReq.designation} — {selectedAdminReq.department}</div>
              <div><strong>Location:</strong> {selectedAdminReq.location}</div>
              {selectedAdminReq.contact_info && <div><strong>Contact Notes:</strong> {selectedAdminReq.contact_info}</div>}
              <div><strong>Current Status:</strong> {selectedAdminReq.status}</div>
              {selectedAdminReq.document_name && (
                <div className="pt-2">
                  <button
                    type="button"
                    onClick={() => openAdminReqDocPreview(selectedAdminReq)}
                    className="px-3 py-1.5 rounded-lg bg-forest text-white font-bold inline-flex items-center gap-1"
                  >
                    <Eye className="w-3.5 h-3.5" /> Preview Submitted Authorization Document ({selectedAdminReq.document_name})
                  </button>
                </div>
              )}
            </div>

            <label className="flex items-center gap-2 p-2.5 rounded-xl bg-gray-50 border border-gray-200 cursor-pointer">
              <input
                type="checkbox"
                checked={grantSuperAdmin}
                onChange={(e) => setGrantSuperAdmin(e.target.checked)}
              />
              <span className="font-semibold text-gray-800">Grant Super Administrator privileges on approval (leave unchecked for Standard Admin)</span>
            </label>

            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                disabled={actionSubmitting}
                onClick={async () => {
                  try {
                    setActionSubmitting(true);
                    await verificationService.adminAccountRequestAction(selectedAdminReq.id, 'APPROVE', null, null, grantSuperAdmin);
                    setSelectedAdminReq(null);
                    fetchVerifications();
                  } catch (err) {
                    alert(err.response?.data?.detail || 'Failed to approve admin request.');
                  } finally {
                    setActionSubmitting(false);
                  }
                }}
                className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white font-bold rounded-xl inline-flex items-center gap-1"
              >
                <Check className="w-4 h-4" /> Approve Admin Account
              </button>
              <button
                type="button"
                disabled={actionSubmitting}
                onClick={async () => {
                  try {
                    setActionSubmitting(true);
                    await verificationService.adminAccountRequestAction(selectedAdminReq.id, 'MARK_UNDER_REVIEW');
                    setSelectedAdminReq(null);
                    fetchVerifications();
                  } catch (err) {
                    alert(err.response?.data?.detail || 'Failed to update status.');
                  } finally {
                    setActionSubmitting(false);
                  }
                }}
                className="px-3.5 py-2 bg-amber-600 hover:bg-amber-700 text-white font-bold rounded-xl"
              >
                Mark Under Review
              </button>
              <button
                type="button"
                onClick={() => setAdminReqActionType('REQUEST_RESUBMISSION')}
                className="px-3.5 py-2 bg-orange-600 hover:bg-orange-700 text-white font-bold rounded-xl"
              >
                Request Resubmission
              </button>
              <button
                type="button"
                onClick={() => setAdminReqActionType('REJECT')}
                className="px-3.5 py-2 bg-rose-600 hover:bg-rose-700 text-white font-bold rounded-xl"
              >
                Reject
              </button>
            </div>

            {adminReqActionType && (
              <div className="pt-3 border-t border-gray-200 space-y-2">
                <label className="block font-bold text-gray-800">
                  Mandatory Reason ({adminReqActionType}) *
                </label>
                <textarea
                  rows={3}
                  value={adminReqReason}
                  onChange={(e) => setAdminReqReason(e.target.value)}
                  className="w-full rounded-xl border border-earth-border p-2.5"
                  placeholder="Provide clear authorization feedback or rejection reason..."
                />
                <div className="flex justify-end gap-2">
                  <button
                    type="button"
                    onClick={() => { setAdminReqActionType(''); setAdminReqReason(''); }}
                    className="px-3 py-1.5 bg-gray-200 rounded-lg font-bold"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    disabled={actionSubmitting || !adminReqReason.trim()}
                    onClick={async () => {
                      try {
                        setActionSubmitting(true);
                        await verificationService.adminAccountRequestAction(selectedAdminReq.id, adminReqActionType, adminReqReason.trim());
                        setSelectedAdminReq(null);
                        fetchVerifications();
                      } catch (err) {
                        alert(err.response?.data?.detail || 'Action failed.');
                      } finally {
                        setActionSubmitting(false);
                      }
                    }}
                    className="px-4 py-1.5 bg-rose-600 text-white rounded-lg font-bold disabled:opacity-50"
                  >
                    Confirm {adminReqActionType.replace(/_/g, ' ')}
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
