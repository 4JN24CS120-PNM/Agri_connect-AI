import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import { biddingService } from '../../services/biddingService';
import invoiceService from '../../services/invoiceService';
import {
  Receipt,
  CheckCircle2,
  ShieldCheck,
  AlertTriangle,
  Key,
  Calendar,
  XCircle,
  Building2,
  Download
} from 'lucide-react';
import VendorOnboardingModal from '../../components/payments/VendorOnboardingModal';

const FarmerTransactions = () => {
  const { user } = useAuth();
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedReceipt, setSelectedReceipt] = useState(null);

  const [otpModal, setOtpModal] = useState(null);
  const [otpInput, setOtpInput] = useState('');
  const [scheduleModal, setScheduleModal] = useState(null);
  const [pickupDateInput, setPickupDateInput] = useState(new Date().toISOString().split('T')[0]);
  const [noShowModal, setNoShowModal] = useState(null);
  const [noShowReason, setNoShowReason] = useState('Buyer did not arrive within the pickup grace window.');
  const [actionMsg, setActionMsg] = useState('');
  const [errMsg, setErrMsg] = useState('');
  const [vendorModalOpen, setVendorModalOpen] = useState(false);

  useEffect(() => {
    fetchTransactions();
  }, []);

  const fetchTransactions = async () => {
    try {
      const data = await biddingService.getFarmerOrders();
      setTransactions(data || []);
    } catch {
      const res = await api.get('/transactions');
      setTransactions(res.data || []);
    } finally {
      setLoading(false);
    }
  };

  const handleSchedulePickup = async (e) => {
    e.preventDefault();
    if (!scheduleModal) return;
    try {
      await biddingService.schedulePickup(scheduleModal.id, { pickup_scheduled_at: pickupDateInput });
      setActionMsg(`Pickup scheduled for ${pickupDateInput}.`);
      setScheduleModal(null);
      fetchTransactions();
    } catch (err) {
      setErrMsg(err.response?.data?.detail || 'Failed to schedule pickup');
    }
  };

  const handleVerifyOtp = async (e) => {
    e.preventDefault();
    if (!otpInput || !otpModal) return;
    try {
      await api.post('/protection/verify-otp', {
        transaction_id: otpModal.id,
        otp_code: otpInput
      });
      setActionMsg('Physical handover confirmed via OTP! Delivery marked DELIVERED.');
      setOtpModal(null);
      setOtpInput('');
      fetchTransactions();
    } catch (err) {
      setErrMsg(err.response?.data?.detail || 'Invalid OTP code');
    }
  };

  const handleReportNoShow = async (e) => {
    e.preventDefault();
    try {
      await api.post('/protection/report-no-show', {
        transaction_id: noShowModal.id,
        reason: noShowReason
      });
      setActionMsg('Buyer No-Show claim recorded. 5% deposit compensation credited.');
      setNoShowModal(null);
      fetchTransactions();
    } catch (err) {
      setErrMsg(err.response?.data?.detail || 'Failed to report no-show');
    }
  };

  const handleCancelOrder = async (tx) => {
    const reason = window.prompt('Enter cancellation reason (stock will be restored cleanly):', 'Farmer/Buyer mutual cancellation');
    if (!reason) return;
    try {
      await biddingService.cancelOrder(tx.id, reason);
      setActionMsg(`Order ${tx.order_number || tx.receipt_number} cancelled & stock restored.`);
      fetchTransactions();
    } catch (err) {
      setErrMsg(err.response?.data?.detail || 'Failed to cancel order');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-black text-gray-900 flex items-center gap-2">
            <Receipt className="w-6 h-6 text-emerald-700" />
            Crop Sale Orders, Payments & Buyer Protection
          </h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Track buyer Cashfree payment status, farmer settlement share, scheduled pickups, and OTP handover delivery
          </p>
        </div>
        <button
          type="button"
          onClick={() => setVendorModalOpen(true)}
          className="px-4 py-2 rounded-xl bg-forest text-white text-xs font-bold hover:bg-forest-light inline-flex items-center gap-1.5 self-start sm:self-auto"
        >
          <Building2 className="w-4 h-4 text-harvest" />
          Cashfree Payout & Bank Setup
        </button>
      </div>

      {actionMsg && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 px-4 py-3 rounded-xl flex justify-between text-xs font-semibold">
          <span>✅ {actionMsg}</span>
          <button onClick={() => setActionMsg('')} className="underline">Dismiss</button>
        </div>
      )}
      {errMsg && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl flex justify-between text-xs">
          <span>{errMsg}</span>
          <button onClick={() => setErrMsg('')} className="underline">Close</button>
        </div>
      )}

      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        {loading ? (
          <div className="py-12 text-center text-gray-500 text-xs">Loading orders...</div>
        ) : transactions.length === 0 ? (
          <div className="py-16 text-center text-gray-500 text-xs">No confirmed orders yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
                <tr>
                  <th className="py-3 px-4 font-bold">Order / Receipt</th>
                  <th className="py-3 px-4 font-bold">Produce & Buyer</th>
                  <th className="py-3 px-4 font-bold">Buyer Conf.</th>
                  <th className="py-3 px-4 font-bold">Payment & Settlement</th>
                  <th className="py-3 px-4 font-bold">Delivery</th>
                  <th className="py-3 px-4 font-bold">Overall Status</th>
                  <th className="py-3 px-4 font-bold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {transactions.map((tx) => {
                  const isPaid = (tx.payment_status || '').toLowerCase().startsWith('paid');
                  const isDelivered = tx.delivery_status === 'DELIVERED';
                  const isCancelled = tx.order_confirmation_status === 'CANCELLED' || tx.delivery_status === 'CANCELLED';
                  return (
                    <tr key={tx.id} className="hover:bg-earth-subtle/30">
                      <td className="py-3 px-4 font-mono">
                        <div className="font-bold text-gray-900">{tx.order_number || tx.receipt_number}</div>
                        <div className="text-[10px] text-gray-500">₹{tx.total_amount?.toLocaleString()}</div>
                      </td>
                      <td className="py-3 px-4">
                        <div className="font-bold text-gray-900">{tx.crop_name} ({tx.quantity} {tx.unit})</div>
                        <div className="text-[11px] text-gray-500">{tx.buyer_business || tx.buyer_name}</div>
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          tx.order_confirmation_status === 'CONFIRMED'
                            ? 'bg-emerald-100 text-emerald-800'
                            : isCancelled
                            ? 'bg-red-100 text-red-800'
                            : 'bg-amber-100 text-amber-800'
                        }`}>
                          {tx.order_confirmation_status || 'PENDING'}
                        </span>
                        {tx.pickup_change_request && (
                          <div className="text-[10px] text-amber-700 mt-0.5">{tx.pickup_change_request}</div>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${isPaid ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-800'}`}>
                          {tx.payment_status}
                        </span>
                        {tx.is_demo_payment ? (
                          <span className="ml-1 text-[9px] font-bold text-amber-700">(DEMO)</span>
                        ) : (
                          <div className="text-[10px] text-gray-600 mt-0.5">
                            {tx.cashfree_order_id ? `CF: ${tx.cashfree_order_id}` : 'Cashfree Eligible'}
                            {tx.settlement_status && tx.settlement_status !== 'NOT_APPLICABLE' ? ` · Settlement: ${tx.settlement_status}` : ''}
                            {tx.seller_share_amount != null ? ` · Net Share: ₹${Number(tx.seller_share_amount).toLocaleString()}` : ''}
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${isDelivered ? 'bg-green-100 text-green-800' : 'bg-blue-100 text-blue-800'}`}>
                          {tx.delivery_status || 'PENDING_PICKUP'}
                        </span>
                        {tx.pickup_scheduled_at && (
                          <div className="text-[10px] text-gray-500 mt-0.5">Pickup: {tx.pickup_scheduled_at}</div>
                        )}
                      </td>
                      <td className="py-3 px-4 font-bold text-gray-800">{tx.transaction_status}</td>
                      <td className="py-3 px-4 text-right space-x-1 whitespace-nowrap">
                        {!isDelivered && !isCancelled && (
                          <>
                            <button onClick={() => setScheduleModal(tx)} className="px-2 py-1 rounded-lg bg-blue-50 text-blue-700 font-bold text-[10px] inline-flex items-center gap-1">
                              <Calendar className="w-3 h-3" /> Pickup
                            </button>
                            <button onClick={() => setOtpModal(tx)} className="px-2.5 py-1 rounded-lg bg-emerald-600 text-white font-bold text-[10px] inline-flex items-center gap-1">
                              <Key className="w-3 h-3" /> OTP Handover
                            </button>
                            <button onClick={() => setNoShowModal(tx)} className="px-2 py-1 rounded-lg bg-red-50 text-red-700 font-bold text-[10px] inline-flex items-center gap-1">
                              <AlertTriangle className="w-3 h-3" /> No-Show
                            </button>
                            <button onClick={() => handleCancelOrder(tx)} className="px-2 py-1 rounded-lg border border-gray-300 text-gray-700 font-bold text-[10px]">
                              Cancel
                            </button>
                          </>
                        )}
                        {(tx.invoice_id || isPaid) && !tx.is_demo_payment && (
                          <button
                            onClick={async () => {
                              try {
                                if (tx.invoice_id) {
                                  await invoiceService.downloadPdfBlob(tx.invoice_id, `${tx.invoice_number || tx.order_number}.pdf`);
                                } else {
                                  await invoiceService.downloadByCropOrder(tx.id);
                                }
                              } catch (e) {
                                setErrMsg(e.response?.data?.detail || 'Verified transaction receipt unavailable.');
                              }
                            }}
                            className="px-2.5 py-1 rounded-lg bg-emerald-700 text-white font-bold text-[10px] inline-flex items-center gap-1 hover:bg-emerald-800"
                          >
                            <Download className="w-3 h-3" /> Receipt PDF
                          </button>
                        )}
                        <button onClick={() => setSelectedReceipt(tx)} className="px-2 py-1 rounded-lg border border-gray-300 text-gray-700 text-[10px]">
                          Details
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

      {/* Pickup Schedule Modal */}
      {scheduleModal && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <form onSubmit={handleSchedulePickup} className="bg-white rounded-2xl max-w-sm w-full p-5 space-y-3 shadow-xl text-xs">
            <h3 className="font-bold text-sm">Schedule Farm Pickup Date</h3>
            <input type="date" value={pickupDateInput} onChange={(e) => setPickupDateInput(e.target.value)} className="w-full px-3 py-2 border rounded-xl" />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setScheduleModal(null)} className="px-3 py-1.5 rounded-lg border">Cancel</button>
              <button type="submit" className="px-3 py-1.5 rounded-lg bg-forest text-white font-bold">Save Schedule</button>
            </div>
          </form>
        </div>
      )}

      {/* OTP Handover Modal */}
      {otpModal && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <form onSubmit={handleVerifyOtp} className="bg-white rounded-2xl max-w-sm w-full p-5 space-y-3 shadow-xl text-xs">
            <h3 className="font-bold text-sm">Enter Buyer 6-Digit Handover OTP</h3>
            <input type="text" maxLength={6} required value={otpInput} onChange={(e) => setOtpInput(e.target.value)} placeholder="6-digit OTP" className="w-full px-3 py-2 border rounded-xl font-mono text-center text-base" />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setOtpModal(null)} className="px-3 py-1.5 rounded-lg border">Cancel</button>
              <button type="submit" className="px-3 py-1.5 rounded-lg bg-emerald-600 text-white font-bold">Verify Handover</button>
            </div>
          </form>
        </div>
      )}

      {/* No Show Modal */}
      {noShowModal && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <form onSubmit={handleReportNoShow} className="bg-white rounded-2xl max-w-md w-full p-5 space-y-3 shadow-xl text-xs">
            <h3 className="font-bold text-sm text-red-700">Report Buyer No-Show</h3>
            <textarea rows={3} value={noShowReason} onChange={(e) => setNoShowReason(e.target.value)} className="w-full px-3 py-2 border rounded-xl" />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setNoShowModal(null)} className="px-3 py-1.5 rounded-lg border">Cancel</button>
              <button type="submit" className="px-3 py-1.5 rounded-lg bg-red-600 text-white font-bold">Submit Claim</button>
            </div>
          </form>
        </div>
      )}

      {/* Order Receipt Details */}
      {selectedReceipt && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-5 space-y-2.5 shadow-xl text-xs">
            <div className="flex justify-between font-bold text-sm border-b pb-2">
              <span>Order {selectedReceipt.order_number || selectedReceipt.receipt_number}</span>
              <button onClick={() => setSelectedReceipt(null)} className="text-gray-500 underline text-xs">Close</button>
            </div>
            <div><strong>Crop:</strong> {selectedReceipt.crop_name} ({selectedReceipt.quantity} {selectedReceipt.unit})</div>
            <div><strong>Buyer:</strong> {selectedReceipt.buyer_business}</div>
            <div><strong>Buyer Confirmation:</strong> {selectedReceipt.order_confirmation_status}</div>
            <div><strong>Buyer Payment Status:</strong> {selectedReceipt.payment_status} ({selectedReceipt.payment_method})</div>
            <div><strong>Seller Settlement Status:</strong> {selectedReceipt.settlement_status || 'NOT_ENABLED'}</div>
            {selectedReceipt.invoice_number && <div><strong>Receipt No.:</strong> <span className="font-mono">{selectedReceipt.invoice_number}</span></div>}
            <div><strong>Delivery:</strong> {selectedReceipt.delivery_status}</div>
            <div><strong>Overall Status:</strong> {selectedReceipt.transaction_status}</div>
            {(selectedReceipt.invoice_id || (selectedReceipt.payment_status || '').toLowerCase().startsWith('paid')) && !selectedReceipt.is_demo_payment && (
              <div className="pt-2 flex justify-end border-t border-gray-100">
                <button
                  onClick={async () => {
                    try {
                      if (selectedReceipt.invoice_id) {
                        await invoiceService.downloadPdfBlob(selectedReceipt.invoice_id, `${selectedReceipt.invoice_number}.pdf`);
                      } else {
                        await invoiceService.downloadByCropOrder(selectedReceipt.id);
                      }
                    } catch (e) {
                      setErrMsg(e.response?.data?.detail || 'Verified transaction receipt unavailable.');
                    }
                  }}
                  className="px-3.5 py-2 rounded-xl bg-forest text-white font-bold inline-flex items-center gap-1.5"
                >
                  <Download className="w-3.5 h-3.5" /> Download Transaction Receipt (PDF)
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      <VendorOnboardingModal
        isOpen={vendorModalOpen}
        onClose={() => setVendorModalOpen(false)}
        defaultUser={user}
      />
    </div>
  );
};

export default FarmerTransactions;
