import React, { useState, useEffect } from 'react';
import {
  Package,
  Truck,
  CheckCircle2,
  Clock,
  MapPin,
  Phone,
  User,
  RefreshCw,
  AlertCircle,
  FileText,
  CreditCard,
  ChevronDown,
  Sparkles,
  Download,
  Receipt,
  X
} from 'lucide-react';
import api from '../../services/api';
import invoiceService from '../../services/invoiceService';

const STATUS_OPTIONS = [
  { value: 'PREPARING', label: 'Preparing Harvest / Order', color: 'bg-blue-100 text-blue-800' },
  { value: 'READY_FOR_PICKUP', label: 'Ready for Pickup / Dispatch', color: 'bg-amber-100 text-amber-800' },
  { value: 'IN_TRANSIT', label: 'In Transit with Logistics', color: 'bg-purple-100 text-purple-800' },
  { value: 'DELIVERED', label: 'Delivered to Buyer', color: 'bg-emerald-100 text-emerald-800' },
  { value: 'COMPLETED', label: 'Order Completed', color: 'bg-emerald-600 text-white' },
];

export default function FarmerIncomingOrdersSection() {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  // Status Update Modal
  const [selectedOrder, setSelectedOrder] = useState(null);
  const [newStatus, setNewStatus] = useState('PREPARING');
  const [statusNotes, setStatusNotes] = useState('');
  const [updating, setUpdating] = useState(false);
  const [selectedReceipt, setSelectedReceipt] = useState(null);
  const [downloadingId, setDownloadingId] = useState(null);

  const handleDownloadReceipt = async (order) => {
    try {
      setDownloadingId(order.id);
      setErrorMsg('');
      if (order.invoice_id) {
        await invoiceService.downloadPdfBlob(order.invoice_id, `${order.invoice_number || order.order_number}.pdf`);
      } else {
        await invoiceService.downloadByCropOrder(order.id);
      }
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Verified transaction receipt is not available yet for this order.');
    } finally {
      setDownloadingId(null);
    }
  };

  const fetchOrders = async () => {
    try {
      setLoading(true);
      setErrorMsg('');
      const res = await api.get('/payments/farmer/incoming-orders');
      setOrders(res.data || []);
    } catch (err) {
      console.error('Failed to load incoming farmer orders:', err);
      setErrorMsg(err.response?.data?.detail || 'Failed to load incoming orders.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchOrders();
  }, []);

  const handleUpdateSubmit = async (e) => {
    e.preventDefault();
    if (!selectedOrder) return;

    try {
      setUpdating(true);
      setErrorMsg('');
      await api.post(`/payments/farmer/orders/${selectedOrder.id}/status`, {
        delivery_status: newStatus,
        notes: statusNotes.trim() || null,
      });
      setSuccessMsg(`Order ${selectedOrder.order_number} status updated to ${newStatus.replace(/_/g, ' ')}!`);
      setSelectedOrder(null);
      setStatusNotes('');
      fetchOrders();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to update order status.');
    } finally {
      setUpdating(false);
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-earth-border shadow-xs overflow-hidden space-y-4">
      {/* Header */}
      <div className="p-5 border-b border-earth-border bg-earth-subtle/30 flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-bold text-gray-900">Incoming Buyer Orders & Dispatches</h3>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-forest text-white">
              {orders.length} Orders
            </span>
          </div>
          <p className="text-[11px] text-gray-500 mt-0.5">
            Confirmed buyer orders via Cashfree Payment Gateway (Direct Purchases and Accepted Auction Bids).
          </p>
        </div>

        <button
          onClick={fetchOrders}
          className="px-3 py-1.5 bg-white text-gray-700 hover:text-gray-900 rounded-lg text-xs font-semibold border border-gray-200 flex items-center gap-1.5 shadow-xs transition-colors"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh
        </button>
      </div>

      {errorMsg && (
        <div className="mx-5 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium">
          {errorMsg}
        </div>
      )}

      {successMsg && (
        <div className="mx-5 p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs font-medium">
          {successMsg}
        </div>
      )}

      <div className="p-5 pt-0">
        {loading ? (
          <div className="py-8 text-center text-xs text-gray-500 flex items-center justify-center gap-2">
            <RefreshCw className="w-4 h-4 animate-spin text-forest" />
            Loading incoming orders...
          </div>
        ) : orders.length === 0 ? (
          <div className="py-10 text-center bg-gray-50 rounded-2xl border border-dashed border-gray-200">
            <Package className="w-8 h-8 mx-auto text-gray-400 mb-2" />
            <p className="text-xs font-bold text-gray-700">No incoming buyer orders yet.</p>
            <p className="text-[11px] text-gray-400 mt-0.5">
              When buyers purchase your crops directly or complete payment for accepted bids, your orders appear here with delivery details.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {orders.map((o) => {
              const statusCfg =
                STATUS_OPTIONS.find((s) => s.value === (o.delivery_status || 'PREPARING')) || STATUS_OPTIONS[0];

              return (
                <div
                  key={o.id}
                  className="p-4 rounded-xl border border-earth-border bg-white shadow-xs hover:border-forest/40 transition-all flex flex-col md:flex-row md:items-center justify-between gap-4"
                >
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold text-xs text-gray-900">{o.order_number}</span>
                      <span className="px-2 py-0.5 rounded-md text-[10px] font-black uppercase tracking-wider bg-forest/10 text-forest">
                        {o.order_source === 'DIRECT_PURCHASE' ? 'Direct Purchase' : 'Auction Bid'}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          o.payment_status === 'Paid'
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-amber-100 text-amber-800'
                        }`}
                      >
                        Payment: {o.payment_status}
                      </span>
                    </div>

                    <div className="text-xs text-gray-800">
                      <strong>
                        {o.quantity} {o.unit} {o.crop_name}
                      </strong>{' '}
                      {o.variety && <span className="text-gray-500">({o.variety})</span>} • ₹
                      {Number(o.price_per_unit || 0).toLocaleString()} / {o.unit}
                    </div>

                    <div className="flex flex-wrap items-center gap-3 text-[11px] text-gray-500">
                      <span className="flex items-center gap-1 font-medium text-gray-700">
                        <User className="w-3.5 h-3.5 text-forest" />
                        Buyer: {o.buyer_name}
                      </span>
                      {o.buyer_mobile && (
                        <span className="flex items-center gap-1">
                          <Phone className="w-3.5 h-3.5 text-forest" />
                          {o.buyer_mobile}
                        </span>
                      )}
                      {o.shipping_address && (
                        <span className="flex items-center gap-1 text-gray-600">
                          <MapPin className="w-3.5 h-3.5 text-amber-600" />
                          Address: {o.shipping_address}
                        </span>
                      )}
                    </div>
                  </div>

                  <div className="flex flex-col sm:flex-row items-start sm:items-center gap-3">
                    <div className="text-right">
                      <div className="text-xs font-black text-forest">
                        Total: ₹{Number(o.payable_amount || o.total_amount || 0).toLocaleString()}
                      </div>
                      <span className={`inline-block mt-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold ${statusCfg.color}`}>
                        {statusCfg.label}
                      </span>
                      {o.settlement_status && (
                        <div className="text-[10px] text-gray-500 mt-0.5">
                          Settlement: <strong className="text-gray-700">{o.settlement_status}</strong>
                        </div>
                      )}
                    </div>

                    <div className="flex flex-wrap gap-1.5">
                      <button
                        type="button"
                        onClick={() => setSelectedReceipt(o)}
                        className="px-3 py-2 bg-earth-subtle hover:bg-earth-subtle/80 text-gray-800 text-xs font-bold rounded-xl border border-earth-border flex items-center gap-1 transition-colors"
                      >
                        <Receipt className="w-3.5 h-3.5 text-forest" />
                        Transaction Details
                      </button>
                      {(o.invoice_id || (o.payment_status || '').toUpperCase().startsWith('PAID')) && (
                        <button
                          type="button"
                          onClick={() => handleDownloadReceipt(o)}
                          disabled={downloadingId === o.id}
                          className="px-3 py-2 bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-bold rounded-xl flex items-center gap-1 shadow-xs transition-colors disabled:opacity-50"
                        >
                          <Download className="w-3.5 h-3.5" />
                          {downloadingId === o.id ? 'Downloading...' : 'Download Receipt'}
                        </button>
                      )}
                      <button
                        onClick={() => {
                          setSelectedOrder(o);
                          setNewStatus(o.delivery_status || 'PREPARING');
                          setStatusNotes('');
                        }}
                        className="px-3.5 py-2 bg-forest hover:bg-forest-light text-white text-xs font-bold rounded-xl shadow-xs transition-colors flex items-center gap-1"
                      >
                        <Truck className="w-3.5 h-3.5" />
                        Update Status
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Status Update Modal */}
      {selectedOrder && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl space-y-4">
            <div>
              <h3 className="text-base font-black text-gray-900">
                Update Fulfillment Status
              </h3>
              <p className="text-xs text-gray-500 mt-0.5">
                Order #{selectedOrder.order_number} • {selectedOrder.crop_name}
              </p>
            </div>

            <form onSubmit={handleUpdateSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-bold text-gray-700 mb-1">
                  New Delivery / Fulfillment Status *
                </label>
                <select
                  value={newStatus}
                  onChange={(e) => setNewStatus(e.target.value)}
                  className="w-full text-xs rounded-xl border border-earth-border p-2.5 font-medium bg-white focus:outline-none focus:ring-2 focus:ring-forest"
                  required
                >
                  {STATUS_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-gray-700 mb-1">
                  Dispatch / Pickup Notes for Buyer (Optional)
                </label>
                <textarea
                  rows={3}
                  value={statusNotes}
                  onChange={(e) => setStatusNotes(e.target.value)}
                  placeholder="e.g. Harvest bagged and ready at farm gate; carrier arriving at 10 AM..."
                  className="w-full text-xs rounded-xl border border-earth-border p-2.5 bg-white focus:outline-none focus:ring-2 focus:ring-forest"
                />
              </div>

              <div className="flex gap-2 justify-end pt-2">
                <button
                  type="button"
                  onClick={() => setSelectedOrder(null)}
                  className="px-4 py-2 bg-gray-200 text-gray-700 text-xs font-bold rounded-xl"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={updating}
                  className="px-5 py-2 bg-forest hover:bg-forest-light text-white text-xs font-bold rounded-xl shadow-xs transition-colors flex items-center gap-1.5 disabled:opacity-50"
                >
                  {updating ? (
                    <>
                      <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                      <span>Updating...</span>
                    </>
                  ) : (
                    <>
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      <span>Save Status Update</span>
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Transaction Details & Receipt Modal */}
      {selectedReceipt && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-4 text-xs">
            <div className="flex items-center justify-between border-b border-gray-100 pb-3">
              <div>
                <h3 className="text-base font-black text-gray-900">Sale Transaction Details</h3>
                <p className="text-gray-500 mt-0.5">Order #{selectedReceipt.order_number}</p>
              </div>
              <button onClick={() => setSelectedReceipt(null)} className="p-1 text-gray-400 hover:text-gray-700">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-3 rounded-xl bg-forest-50 border border-forest-100 space-y-1">
              <div className="flex justify-between"><span className="text-gray-500">Buyer:</span><strong>{selectedReceipt.buyer_name}</strong></div>
              <div className="flex justify-between"><span className="text-gray-500">Crop Sold:</span><strong>{selectedReceipt.crop_name} {selectedReceipt.variety ? `(${selectedReceipt.variety})` : ''}</strong></div>
              <div className="flex justify-between"><span className="text-gray-500">Quantity Sold:</span><strong>{selectedReceipt.quantity} {selectedReceipt.unit}</strong></div>
              <div className="flex justify-between"><span className="text-gray-500">Unit Price:</span><strong>₹{Number(selectedReceipt.price_per_unit || 0).toLocaleString()} / {selectedReceipt.unit}</strong></div>
              <div className="flex justify-between font-black text-forest pt-1 border-t border-forest-100"><span>Buyer Paid Amount:</span><span>₹{Number(selectedReceipt.payable_amount || selectedReceipt.total_amount || 0).toLocaleString()}</span></div>
            </div>

            <div className="p-3 rounded-xl bg-gray-50 border border-gray-200 space-y-1 text-[11px]">
              {selectedReceipt.invoice_number && (
                <div>Receipt Number: <strong className="font-mono text-gray-900">{selectedReceipt.invoice_number}</strong></div>
              )}
              <div>Buyer Payment Status: <strong className="text-emerald-700">{selectedReceipt.payment_status}</strong> {selectedReceipt.payment_method ? `(${selectedReceipt.payment_method})` : ''}</div>
              {selectedReceipt.cashfree_order_id && <div>Cashfree Order Ref: <span className="font-mono">{selectedReceipt.cashfree_order_id}</span></div>}
              {selectedReceipt.cashfree_payment_id && <div>Cashfree Payment Ref: <span className="font-mono">{selectedReceipt.cashfree_payment_id}</span></div>}
              <div>Transaction Date: <strong>{selectedReceipt.purchase_date ? new Date(selectedReceipt.purchase_date).toLocaleString() : '—'}</strong></div>
            </div>

            <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-[11px] text-amber-900">
              <div><strong>Seller Bank Settlement Status:</strong> {selectedReceipt.settlement_status || 'NOT_ENABLED'}</div>
              <p className="mt-1 text-amber-800">
                Buyer payment status confirms verified collection on AgriConnect AI / Cashfree PG. Bank settlement is tracked separately when payout / Easy Split confirmation is recorded.
              </p>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              {(selectedReceipt.invoice_id || (selectedReceipt.payment_status || '').toUpperCase().startsWith('PAID')) ? (
                <button
                  type="button"
                  onClick={() => handleDownloadReceipt(selectedReceipt)}
                  disabled={downloadingId === selectedReceipt.id}
                  className="px-4 py-2 bg-forest hover:bg-forest-light text-white font-bold rounded-xl inline-flex items-center gap-1.5 disabled:opacity-50"
                >
                  <Download className="w-3.5 h-3.5" />
                  {downloadingId === selectedReceipt.id ? 'Generating...' : 'Download Transaction Receipt (PDF)'}
                </button>
              ) : (
                <span className="text-[11px] text-amber-700 font-semibold self-center">
                  Receipt PDF unlocks once Cashfree verifies buyer payment
                </span>
              )}
              <button
                type="button"
                onClick={() => setSelectedReceipt(null)}
                className="px-4 py-2 bg-gray-200 hover:bg-gray-300 text-gray-800 font-bold rounded-xl"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
