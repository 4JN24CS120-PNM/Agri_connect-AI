import React, { useEffect, useState } from 'react';
import { Building2, CheckCircle2, AlertCircle, X, Loader2 } from 'lucide-react';
import { paymentService } from '../../services/paymentService';

const VendorOnboardingModal = ({ isOpen, onClose, onSaved, defaultUser = null }) => {
  const [gatewayStatus, setGatewayStatus] = useState(null);
  const [existingVendor, setExistingVendor] = useState(null);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const [form, setForm] = useState({
    name: '',
    email: '',
    phone: '',
    account_holder_name: '',
    account_number: '',
    ifsc_code: '',
    upi_vpa: '',
    business_type: 'Individual',
    pan: '',
    gst_number: '',
  });

  useEffect(() => {
    if (!isOpen) return;
    setError('');
    setSuccess('');
    setLoading(true);
    Promise.all([
      paymentService.getGatewayStatus().catch(() => null),
      paymentService.getMyVendorProfile().catch(() => null),
    ])
      .then(([gw, vp]) => {
        setGatewayStatus(gw);
        setExistingVendor(vp);
        setForm((prev) => ({
          ...prev,
          name: vp?.name || defaultUser?.name || '',
          email: vp?.email || defaultUser?.email || '',
          phone: vp?.phone || defaultUser?.mobile || '',
          account_holder_name: vp?.account_holder_name || defaultUser?.name || '',
          ifsc_code: vp?.ifsc_code || '',
          upi_vpa: vp?.upi_vpa || '',
          business_type: vp?.business_type || 'Individual',
          gst_number: vp?.gst_number || '',
        }));
      })
      .finally(() => setLoading(false));
  }, [isOpen, defaultUser]);

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      const saved = await paymentService.onboardVendor(form);
      setExistingVendor(saved);
      setSuccess(
        saved.easy_split_status === 'ACTIVE'
          ? `Cashfree Vendor ${saved.vendor_id} is ACTIVE for automated settlements.`
          : `Seller payout details saved locally (${saved.easy_split_status}). Automated Easy Split payouts activate once enabled on Cashfree account.`
      );
      if (onSaved) onSaved(saved);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save seller vendor profile.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4 backdrop-blur-xs overflow-y-auto">
      <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-earth-border space-y-4 text-xs my-8">
        <div className="flex justify-between items-start border-b border-gray-100 pb-3">
          <div>
            <span className="text-[10px] font-bold uppercase text-forest flex items-center gap-1">
              <Building2 className="w-3.5 h-3.5" /> Seller Payout & Easy Split Onboarding
            </span>
            <h3 className="text-base font-black text-gray-900">Cashfree Vendor Settlement Setup</h3>
          </div>
          <button type="button" onClick={onClose} className="text-gray-400 hover:text-gray-700">
            <X className="w-5 h-5" />
          </button>
        </div>

        {loading ? (
          <div className="py-8 text-center text-gray-500 flex items-center justify-center gap-2">
            <Loader2 className="w-4 h-4 animate-spin" /> Checking Cashfree Easy Split capability...
          </div>
        ) : (
          <>
            {gatewayStatus && (
              <div
                className={`p-3 rounded-xl border ${
                  gatewayStatus.easy_split_enabled
                    ? 'bg-emerald-50 border-emerald-200 text-emerald-900'
                    : 'bg-amber-50 border-amber-200 text-amber-900'
                }`}
              >
                <p className="font-bold">
                  Cashfree Easy Split Status: {gatewayStatus.easy_split_status} ({gatewayStatus.environment})
                </p>
                <p className="text-[11px] mt-0.5">{gatewayStatus.easy_split_message}</p>
              </div>
            )}

            {existingVendor && (
              <div className="p-3 rounded-xl bg-gray-50 border border-gray-200 space-y-0.5">
                <p className="font-bold text-gray-800">
                  Vendor ID: <span className="font-mono">{existingVendor.vendor_id}</span> · Status:{' '}
                  <span className="text-forest">{existingVendor.easy_split_status}</span>
                </p>
                <p className="text-[11px] text-gray-600">
                  Bank A/C ending ****{existingVendor.bank_account_last4} ({existingVendor.ifsc_code}) · KYC:{' '}
                  {existingVendor.kyc_status}
                </p>
              </div>
            )}

            {error && (
              <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {success && (
              <div className="p-3 rounded-xl bg-green-50 border border-green-200 text-green-800 flex items-center gap-2 font-semibold">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>{success}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <div>
                  <label className="block font-bold text-gray-700 mb-1">Business / Seller Name *</label>
                  <input
                    type="text"
                    required
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-gray-300"
                  />
                </div>
                <div>
                  <label className="block font-bold text-gray-700 mb-1">Phone (10 digits) *</label>
                  <input
                    type="text"
                    required
                    value={form.phone}
                    onChange={(e) => setForm({ ...form, phone: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-gray-300"
                  />
                </div>
                <div>
                  <label className="block font-bold text-gray-700 mb-1">Settlement Email *</label>
                  <input
                    type="email"
                    required
                    value={form.email}
                    onChange={(e) => setForm({ ...form, email: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-gray-300"
                  />
                </div>
                <div>
                  <label className="block font-bold text-gray-700 mb-1">Account Holder Name *</label>
                  <input
                    type="text"
                    required
                    value={form.account_holder_name}
                    onChange={(e) => setForm({ ...form, account_holder_name: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-gray-300"
                  />
                </div>
                <div>
                  <label className="block font-bold text-gray-700 mb-1">Bank Account Number *</label>
                  <input
                    type="password"
                    required
                    value={form.account_number}
                    onChange={(e) => setForm({ ...form, account_number: e.target.value })}
                    placeholder="Enter settlement bank account"
                    className="w-full px-3 py-2 rounded-xl border border-gray-300"
                  />
                </div>
                <div>
                  <label className="block font-bold text-gray-700 mb-1">IFSC Code *</label>
                  <input
                    type="text"
                    required
                    value={form.ifsc_code}
                    onChange={(e) => setForm({ ...form, ifsc_code: e.target.value.toUpperCase() })}
                    placeholder="e.g. HDFC0001234"
                    className="w-full px-3 py-2 rounded-xl border border-gray-300 font-mono"
                  />
                </div>
                <div>
                  <label className="block font-bold text-gray-700 mb-1">UPI ID (Optional)</label>
                  <input
                    type="text"
                    value={form.upi_vpa}
                    onChange={(e) => setForm({ ...form, upi_vpa: e.target.value })}
                    placeholder="name@upi"
                    className="w-full px-3 py-2 rounded-xl border border-gray-300"
                  />
                </div>
                <div>
                  <label className="block font-bold text-gray-700 mb-1">PAN (Optional KYC)</label>
                  <input
                    type="text"
                    value={form.pan}
                    onChange={(e) => setForm({ ...form, pan: e.target.value.toUpperCase() })}
                    placeholder="ABCDE1234F"
                    className="w-full px-3 py-2 rounded-xl border border-gray-300 font-mono"
                  />
                </div>
              </div>

              <div className="flex gap-2 pt-2">
                <button type="button" onClick={onClose} className="flex-1 py-2 rounded-xl border border-gray-300 font-semibold">
                  Close
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="flex-1 py-2 rounded-xl bg-forest text-white font-bold hover:bg-forest-light disabled:opacity-50"
                >
                  {submitting ? 'Submitting to Cashfree...' : 'Save / Sync Vendor Account'}
                </button>
              </div>
            </form>
          </>
        )}
      </div>
    </div>
  );
};

export default VendorOnboardingModal;
