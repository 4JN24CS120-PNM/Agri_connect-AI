import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import { biddingService } from '../../services/biddingService';
import { paymentService } from '../../services/paymentService';
import invoiceService from '../../services/invoiceService';
import {
  Receipt,
  CheckCircle2,
  AlertCircle,
  Truck,
  Calendar,
  CreditCard,
  X,
  Download
} from 'lucide-react';

const BuyerTransactions = () => {
  const { user } = useAuth();
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [payingId, setPayingId] = useState(null);
  const [selectedReceipt, setSelectedReceipt] = useState(null);
  const [rescheduleModal, setRescheduleModal] = useState(null);
  const [rescheduleDate, setRescheduleDate] = useState(new Date().toISOString().split('T')[0]);
  const [rescheduleReason, setRescheduleReason] = useState('Transport carrier availability shifted by 1 day');
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [cashfreeModal, setCashfreeModal] = useState(null);
  const [cashfreeLoading, setCashfreeLoading] = useState(false);
  const [gatewayStatus, setGatewayStatus] = useState(null);

  useEffect(() => {
    fetchTransactions();
    paymentService.getGatewayStatus().then(setGatewayStatus).catch(() => {});
  }, []);

  const fetchTransactions = async () => {
    try {
      const data = await biddingService.getBuyerOrders();
      setTransactions(data || []);
    } catch {
      const res = await api.get('/transactions');
      setTransactions(res.data || []);
    } finally {
      setLoading(false);
    }
  };

  const handleConfirmOrder = async (tx) => {
    setErrorMsg('');
    setSuccessMsg('');
    try {
      await biddingService.confirmOrder(tx.id, {
        pickup_date: tx.pickup_scheduled_at,
        transport_arrangement: tx.transport_arrangement
      });
      setSuccessMsg(`Order ${tx.order_number || tx.receipt_number} confirmed!`);
      fetchTransactions();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Order confirmation failed');
    }
  };

  const handleRequestPickupChange = async (e) => {
    e.preventDefault();
    if (!rescheduleModal) return;
    try {
      await biddingService.requestPickupChange(rescheduleModal.id, {
        requested_pickup_date: rescheduleDate,
        reason: rescheduleReason
      });
      setSuccessMsg('Pickup date reschedule request sent to farmer.');
      setRescheduleModal(null);
      fetchTransactions();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to request pickup change');
    }
  };

  const handleOpenCashfreeBreakdown = async (tx) => {
    setErrorMsg('');
    setSuccessMsg('');
    try {
      const preview = await paymentService.previewCropAuctionPayment(tx.id);
      setCashfreeModal(preview);
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Cannot open Cashfree checkout for this auction order.');
    }
  };

  const handleProceedCashfreePay = async () => {
    if (!cashfreeModal) return;
    setCashfreeLoading(true);
    setErrorMsg('');
    try {
      const session = await paymentService.initiateCropAuctionPayment(cashfreeModal.transaction_id);
      const sdkRes = await paymentService.openCashfreeCheckout({
        paymentSessionId: session.payment_session_id,
        checkoutMode: session.checkout_mode,
        returnUrl: session.return_url
      });
      if (sdkRes?.error) {
        setErrorMsg(sdkRes.error.message || 'Cashfree Checkout closed before completion.');
      }
      const verified = await paymentService.verifyOrderPayment(session.cashfree_order_id);
      if (verified.payment_status === 'PAID') {
        setSuccessMsg(`Cashfree payment ₹${verified.total_amount?.toLocaleString()} verified for order ${cashfreeModal.order_number}!`);
        setCashfreeModal(null);
      } else {
        setErrorMsg(`Cashfree payment status: ${verified.payment_status}${verified.failure_reason ? ` — ${verified.failure_reason}` : ''}`);
      }
      await fetchTransactions();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Cashfree payment initialization failed.');
    } finally {
      setCashfreeLoading(false);
    }
  };

  const handlePayTransaction = async (txId) => {
    if (!window.confirm('Confirm DEMO Sandbox Wallet payment? This uses demo wallet credits only.')) return;
    setPayingId(txId);
    setErrorMsg('');
    setSuccessMsg('');
    try {
      const res = await api.post(`/transactions/${txId}/pay`);
      setSuccessMsg(res.data.message);
      fetchTransactions();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Demo wallet payment failed.');
    } finally {
      setPayingId(null);
    }
  };

  const handleConfirmDelivery = async (tx) => {
    if (!window.confirm('Confirm physical delivery has been received?')) return;
    try {
      await biddingService.confirmDelivery(tx.id, { notes: 'Confirmed received by buyer' });
      setSuccessMsg(`Delivery confirmed for ${tx.order_number || tx.receipt_number}!`);
      fetchTransactions();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Delivery confirmation failed');
    }
  };

  const handleCancelOrder = async (tx) => {
    const reason = window.prompt('Enter cancellation reason:', 'Unable to arrange pickup');
    if (!reason) return;
    try {
      await biddingService.cancelOrder(tx.id, reason);
      setSuccessMsg(`Order ${tx.order_number || tx.receipt_number} cancelled.`);
      fetchTransactions();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Cancellation failed');
    }
  };

  const handleOpenPickupPass = async (tx) => {
    try {
      const res = await api.get(`/protection/${tx.id}`);
      setSelectedReceipt({
        ...tx,
        showPickupPass: true,
        handoverOtp: res.data.otp_code,
        penaltyAmount: res.data.penalty_deposit_amount,
        deadlineTime: res.data.deadline_time
      });
    } catch {
      setSelectedReceipt({ ...tx, showPickupPass: true, handoverOtp: 'Pending' });
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-black text-gray-900 flex items-center gap-2">
          <Receipt className="w-6 h-6 text-forest" />
          Buyer Orders, Confirmation & Cashfree Payments
        </h1>
        <p className="text-xs text-gray-500 mt-0.5">
          Confirm accepted farmer bids before deadline, pay online via Cashfree Payment Gateway (UPI / Cards / NetBanking), and confirm delivery completion
        </p>
      </div>

      {successMsg && (
        <div className="p-3.5 rounded-xl bg-green-50 border border-green-200 text-green-800 text-xs flex items-center gap-2 font-bold">
          <CheckCircle2 className="w-4 h-4 text-green-600 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}
      {errorMsg && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        {loading ? (
          <div className="py-12 text-center text-gray-500 text-xs">Loading orders...</div>
        ) : transactions.length === 0 ? (
          <div className="py-16 text-center text-gray-500 text-xs">
            No confirmed orders yet. Once a farmer accepts your bid, it appears here for your confirmation.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
                <tr>
                  <th className="py-3 px-4 font-bold">Order Number</th>
                  <th className="py-3 px-4 font-bold">Produce & Seller</th>
                  <th className="py-3 px-4 font-bold">Order Confirmation</th>
                  <th className="py-3 px-4 font-bold">Payment Status</th>
                  <th className="py-3 px-4 font-bold">Delivery Status</th>
                  <th className="py-3 px-4 font-bold">Overall Status</th>
                  <th className="py-3 px-4 font-bold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {transactions.map((tx) => {
                  const isPaid = (tx.payment_status || '').toLowerCase().startsWith('paid');
                  const isDelivered = tx.delivery_status === 'DELIVERED';
                  const isCancelled = tx.order_confirmation_status === 'CANCELLED' || tx.delivery_status === 'CANCELLED';
                  const needsConfirmation = tx.order_confirmation_status === 'PENDING_BUYER_CONFIRMATION';
                  return (
                    <tr key={tx.id} className="hover:bg-earth-subtle/30">
                      <td className="py-3 px-4 font-mono">
                        <div className="font-bold text-gray-900">{tx.order_number || tx.receipt_number}</div>
                        <div className="text-[10px] text-gray-500">₹{tx.total_amount?.toLocaleString()}</div>
                      </td>
                      <td className="py-3 px-4">
                        <div className="font-bold text-gray-900">{tx.crop_name} ({tx.quantity} {tx.unit})</div>
                        <div className="text-[11px] text-gray-500">Farmer: {tx.farmer_name}</div>
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          tx.order_confirmation_status === 'CONFIRMED'
                            ? 'bg-emerald-100 text-emerald-800'
                            : isCancelled
                            ? 'bg-red-100 text-red-800'
                            : 'bg-amber-100 text-amber-800'
                        }`}>
                          {tx.order_confirmation_status}
                        </span>
                        {needsConfirmation && tx.confirmation_deadline && (
                          <div className="text-[10px] text-amber-700 mt-0.5">
                            Due: {new Date(tx.confirmation_deadline).toLocaleString()}
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${isPaid ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-800'}`}>
                          {tx.payment_status}
                        </span>
                        {tx.is_demo_payment ? (
                          <span className="ml-1 text-[9px] font-bold text-amber-700">(DEMO)</span>
                        ) : tx.cashfree_order_id ? (
                          <div className="text-[10px] text-emerald-700 font-mono mt-0.5">
                            CF: {tx.cashfree_order_id}
                          </div>
                        ) : null}
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${isDelivered ? 'bg-green-100 text-green-800' : 'bg-blue-100 text-blue-800'}`}>
                          {tx.delivery_status}
                        </span>
                      </td>
                      <td className="py-3 px-4 font-bold">{tx.transaction_status}</td>
                      <td className="py-3 px-4 text-right space-x-1 whitespace-nowrap">
                        {needsConfirmation && (
                          <>
                            <button onClick={() => handleConfirmOrder(tx)} className="px-2.5 py-1 rounded-lg bg-forest text-white font-bold text-[10px]">
                              Confirm Order
                            </button>
                            <button onClick={() => setRescheduleModal(tx)} className="px-2 py-1 rounded-lg border border-amber-300 bg-amber-50 text-amber-800 font-bold text-[10px]">
                              Reschedule
                            </button>
                          </>
                        )}
                        {!isPaid && !isCancelled && (
                          <button
                            onClick={() => handleOpenCashfreeBreakdown(tx)}
                            className="px-2.5 py-1 rounded-lg bg-forest text-white font-bold text-[10px] inline-flex items-center gap-1 shadow-xs hover:bg-forest-light"
                          >
                            <CreditCard className="w-3 h-3" /> Pay Now (Cashfree)
                          </button>
                        )}
                        {!isDelivered && !isCancelled && (
                          <button onClick={() => handleConfirmDelivery(tx)} className="px-2.5 py-1 rounded-lg bg-blue-600 text-white font-bold text-[10px] inline-flex items-center gap-1">
                            <Truck className="w-3 h-3" /> Mark Delivered
                          </button>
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
                                setErrorMsg(e.response?.data?.detail || 'Verified invoice unavailable yet.');
                              }
                            }}
                            className="px-2.5 py-1 rounded-lg bg-emerald-700 text-white font-bold text-[10px] inline-flex items-center gap-1 hover:bg-emerald-800"
                          >
                            <Download className="w-3 h-3" /> Invoice PDF
                          </button>
                        )}
                        <button onClick={() => handleOpenPickupPass(tx)} className="px-2 py-1 rounded-lg bg-emerald-50 border border-emerald-300 text-emerald-800 font-bold text-[10px]">
                          OTP Pass
                        </button>
                        {!isDelivered && !isCancelled && (
                          <button onClick={() => handleCancelOrder(tx)} className="px-2 py-1 rounded-lg border border-red-200 text-red-700 text-[10px]">
                            Cancel
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Pickup Reschedule Modal */}
      {rescheduleModal && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <form onSubmit={handleRequestPickupChange} className="bg-white rounded-2xl max-w-md w-full p-5 space-y-3 shadow-xl text-xs">
            <h3 className="font-bold text-sm">Request Pickup Reschedule</h3>
            <div>
              <label className="font-bold block mb-1">Proposed Pickup Date</label>
              <input type="date" value={rescheduleDate} onChange={(e) => setRescheduleDate(e.target.value)} className="w-full px-3 py-2 border rounded-xl" />
            </div>
            <div>
              <label className="font-bold block mb-1">Reason</label>
              <input type="text" required value={rescheduleReason} onChange={(e) => setRescheduleReason(e.target.value)} className="w-full px-3 py-2 border rounded-xl" />
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setRescheduleModal(null)} className="px-3 py-1.5 rounded-lg border">Cancel</button>
              <button type="submit" className="px-3 py-1.5 rounded-lg bg-forest text-white font-bold">Send Request</button>
            </div>
          </form>
        </div>
      )}

      {/* Cashfree Auction Order Breakdown & Checkout Modal */}
      {cashfreeModal && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-2xl border border-earth-border text-xs">
            <div className="flex justify-between items-start border-b border-gray-100 pb-3">
              <div>
                <span className="text-[10px] font-bold uppercase text-forest">Verified Auction Bid Checkout</span>
                <h3 className="text-base font-black text-gray-900">
                  {cashfreeModal.crop_name} {cashfreeModal.variety ? `(${cashfreeModal.variety})` : ''}
                </h3>
                <p className="text-[11px] text-gray-500">Order {cashfreeModal.order_number} · Accepted Bid #{cashfreeModal.accepted_bid_id}</p>
              </div>
              <button type="button" onClick={() => setCashfreeModal(null)} className="text-gray-400 hover:text-gray-700">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-3 rounded-xl bg-emerald-50/70 border border-emerald-200 space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-bold text-gray-800">Payment Method: Cashfree PG</span>
                <span
                  className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                    gatewayStatus?.configured
                      ? 'bg-emerald-100 text-emerald-800'
                      : 'bg-amber-100 text-amber-800'
                  }`}
                >
                  {gatewayStatus?.configured
                    ? `${gatewayStatus.environment} Active`
                    : 'Credentials Missing'}
                </span>
              </div>
              <p className="text-[11px] text-gray-700">
                Supports UPI, Debit/Credit Cards, NetBanking & Wallets via Cashfree Checkout.
              </p>
              {gatewayStatus && !gatewayStatus.configured && (
                <p className="text-[11px] text-amber-800 font-semibold">
                  Configure <code>CASHFREE_APP_ID</code> & <code>CASHFREE_SECRET_KEY</code> in <code>backend/.env</code> to launch the Cashfree payment method selector.
                </p>
              )}
            </div>

            {errorMsg && (
              <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{errorMsg}</span>
              </div>
            )}

            <div className="p-3.5 rounded-xl bg-gray-50 border border-gray-200 space-y-1.5">
              <div className="flex justify-between">
                <span className="text-gray-600">Farmer / Seller:</span>
                <strong>{cashfreeModal.farmer_name} ({cashfreeModal.farmer_location || 'Verified Seller'})</strong>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Accepted Quantity:</span>
                <strong>{cashfreeModal.accepted_quantity} {cashfreeModal.unit}</strong>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Accepted Bid Price:</span>
                <strong>₹{cashfreeModal.accepted_bid_price.toLocaleString()} / {cashfreeModal.unit}</strong>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Produce Subtotal:</span>
                <span>₹{cashfreeModal.crop_subtotal.toLocaleString()}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Delivery / Pickup Charge:</span>
                <span>₹{cashfreeModal.delivery_charge.toLocaleString()}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Platform Charge:</span>
                <span>₹{cashfreeModal.platform_charge.toLocaleString()}</span>
              </div>
              <div className="flex justify-between font-black text-forest text-sm border-t border-gray-200 pt-1.5">
                <span>Total Payable ({cashfreeModal.currency}):</span>
                <span>₹{cashfreeModal.payable_amount.toLocaleString()}</span>
              </div>
              <p className="text-[10px] text-gray-500 pt-1">
                Easy Split Settlement: {cashfreeModal.easy_split_enabled ? 'Enabled' : 'Not Enabled on Merchant Account (Standard Collection)'}
              </p>
            </div>

            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setCashfreeModal(null)}
                className="flex-1 py-2 rounded-xl border border-gray-300 font-semibold text-gray-700"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={cashfreeLoading}
                onClick={handleProceedCashfreePay}
                className="flex-1 py-2.5 rounded-xl bg-forest text-white font-black hover:bg-forest-light disabled:opacity-50 inline-flex items-center justify-center gap-1.5"
              >
                <CreditCard className="w-4 h-4" />
                {cashfreeLoading ? 'Opening Checkout...' : 'Proceed to Cashfree Checkout'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Pickup Pass Modal */}
      {selectedReceipt && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-3 shadow-2xl text-xs">
            <div className="flex justify-between font-bold text-sm border-b pb-2">
              <span>Digital Farm Pickup Pass</span>
              <button onClick={() => setSelectedReceipt(null)} className="text-gray-500 underline text-xs">Close</button>
            </div>
            <div className="p-4 rounded-xl bg-forest-50 border border-forest-200 text-center">
              <span className="text-[11px] text-gray-500 block">Share this 6-digit OTP with Farmer at Physical Handover</span>
              <div className="text-3xl font-mono font-black text-forest tracking-widest mt-1">{selectedReceipt.handoverOtp}</div>
            </div>
            <div><strong>Order:</strong> {selectedReceipt.order_number || selectedReceipt.receipt_number}</div>
            <div><strong>Scheduled Pickup:</strong> {selectedReceipt.pickup_scheduled_at || 'TBD'}</div>
            <div><strong>Payment:</strong> {selectedReceipt.payment_status} ({selectedReceipt.payment_method})</div>
            <div><strong>Delivery:</strong> {selectedReceipt.delivery_status}</div>
          </div>
        </div>
      )}
    </div>
  );
};

export default BuyerTransactions;
