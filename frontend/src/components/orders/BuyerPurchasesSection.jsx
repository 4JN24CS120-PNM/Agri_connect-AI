import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  ShoppingBag,
  Package,
  CheckCircle2,
  Clock,
  MapPin,
  Phone,
  User,
  RefreshCw,
  FileText,
  CreditCard,
  X,
  ExternalLink,
  ChevronRight,
  ShieldCheck,
  Receipt,
  Download
} from 'lucide-react';
import api from '../../services/api';
import invoiceService from '../../services/invoiceService';

const DELIVERY_STATUS_CONFIG = {
  PREPARING: { label: 'Farmer Preparing Order', color: 'bg-blue-100 text-blue-800' },
  READY_FOR_PICKUP: { label: 'Ready for Pickup / Dispatch', color: 'bg-amber-100 text-amber-800' },
  IN_TRANSIT: { label: 'In Transit', color: 'bg-purple-100 text-purple-800' },
  DELIVERED: { label: 'Delivered', color: 'bg-emerald-100 text-emerald-800' },
  COMPLETED: { label: 'Completed', color: 'bg-emerald-600 text-white' },
};

export default function BuyerPurchasesSection() {
  const [purchases, setPurchases] = useState([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');
  const [selectedReceipt, setSelectedReceipt] = useState(null);
  const [downloadingId, setDownloadingId] = useState(null);

  const handleDownloadInvoice = async (order) => {
    try {
      setDownloadingId(order.id);
      setErrorMsg('');
      if (order.invoice_id) {
        await invoiceService.downloadPdfBlob(order.invoice_id, `${order.invoice_number || order.order_number}.pdf`);
      } else {
        await invoiceService.downloadByCropOrder(order.id);
      }
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Verified paid invoice is not available yet for this order.');
    } finally {
      setDownloadingId(null);
    }
  };

  const fetchPurchases = async () => {
    try {
      setLoading(true);
      setErrorMsg('');
      const res = await api.get('/payments/buyer/purchases');
      setPurchases(res.data || []);
    } catch (err) {
      console.error('Failed to load buyer purchases:', err);
      setErrorMsg(err.response?.data?.detail || 'Failed to load purchases history.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPurchases();
  }, []);

  return (
    <div className="bg-white rounded-2xl border border-earth-border shadow-xs overflow-hidden space-y-4">
      {/* Header */}
      <div className="p-5 border-b border-earth-border bg-earth-subtle/30 flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-bold text-gray-900">My Crop Purchases & Orders</h3>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-forest text-white">
              {purchases.length} Orders
            </span>
          </div>
          <p className="text-[11px] text-gray-500 mt-0.5">
            Real orders processed securely through Cashfree Payment Gateway (Direct Purchases and Mandi Auctions).
          </p>
        </div>

        <button
          onClick={fetchPurchases}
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

      <div className="p-5 pt-0">
        {loading ? (
          <div className="py-8 text-center text-xs text-gray-500 flex items-center justify-center gap-2">
            <RefreshCw className="w-4 h-4 animate-spin text-forest" />
            Loading your crop purchase history...
          </div>
        ) : purchases.length === 0 ? (
          <div className="py-12 text-center bg-gray-50 rounded-2xl border border-dashed border-gray-200">
            <ShoppingBag className="w-10 h-10 mx-auto text-gray-400 mb-2" />
            <p className="text-xs font-bold text-gray-700">No crop purchases yet.</p>
            <p className="text-[11px] text-gray-400 mt-0.5 mb-4">
              Browse available produce in the crop marketplace to purchase directly using Cashfree Checkout.
            </p>
            <Link
              to="/marketplace"
              className="px-4 py-2 bg-forest hover:bg-forest-light text-white text-xs font-bold rounded-xl shadow-xs inline-flex items-center gap-1.5 transition-colors"
            >
              Browse Crop Marketplace
              <ChevronRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        ) : (
          <div className="space-y-3">
            {purchases.map((p) => {
              const deliveryCfg =
                DELIVERY_STATUS_CONFIG[p.delivery_status] || DELIVERY_STATUS_CONFIG.PREPARING;
              const isPaid = ['Paid', 'PAID'].includes(p.payment_status);

              return (
                <div
                  key={p.id}
                  className="p-4 rounded-xl border border-earth-border bg-white shadow-xs hover:border-forest/40 transition-all flex flex-col md:flex-row md:items-center justify-between gap-4"
                >
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold text-xs text-gray-900">{p.order_number}</span>
                      <span className="px-2 py-0.5 rounded-md text-[10px] font-black uppercase tracking-wider bg-forest/10 text-forest">
                        {p.order_source === 'DIRECT_PURCHASE' ? 'Direct Crop Purchase' : 'Auction Bid Deal'}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold flex items-center gap-1 ${
                          isPaid
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-amber-100 text-amber-800'
                        }`}
                      >
                        {isPaid && <CheckCircle2 className="w-3 h-3 text-emerald-600" />}
                        {p.payment_status} (Cashfree)
                      </span>
                    </div>

                    <div className="text-xs text-gray-800">
                      <strong>
                        {p.quantity} {p.unit} {p.crop_name}
                      </strong>{' '}
                      • ₹{Number(p.agreed_price || 0).toLocaleString()} / {p.unit}
                    </div>

                    <div className="flex flex-wrap items-center gap-3 text-[11px] text-gray-500">
                      <span className="flex items-center gap-1 font-medium text-gray-700">
                        <User className="w-3.5 h-3.5 text-forest" />
                        Farmer: {p.farmer_name}
                      </span>
                      {p.pickup_location && (
                        <span className="flex items-center gap-1 text-gray-600">
                          <MapPin className="w-3.5 h-3.5 text-amber-600" />
                          Location: {p.pickup_location}
                        </span>
                      )}
                      <span>•</span>
                      <span>{new Date(p.created_at).toLocaleDateString()}</span>
                    </div>
                  </div>

                  <div className="flex flex-col sm:flex-row items-start sm:items-center gap-3">
                    <div className="text-right">
                      <div className="text-xs font-black text-forest">
                        Total Paid: ₹{Number(p.payable_amount || p.total_amount || 0).toLocaleString()}
                      </div>
                      <span className={`inline-block mt-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold ${deliveryCfg.color}`}>
                        {deliveryCfg.label}
                      </span>
                    </div>

                    <div className="flex flex-wrap gap-2">
                      <button
                        onClick={() => setSelectedReceipt(p)}
                        className="px-3.5 py-2 bg-earth-subtle hover:bg-earth-subtle/80 text-gray-800 text-xs font-bold rounded-xl border border-earth-border flex items-center gap-1 transition-colors"
                      >
                        <Receipt className="w-3.5 h-3.5 text-forest" />
                        Transaction Details
                      </button>
                      {(p.invoice_id || (p.payment_status || '').toUpperCase().startsWith('PAID')) && (
                        <button
                          onClick={() => handleDownloadInvoice(p)}
                          disabled={downloadingId === p.id}
                          className="px-3.5 py-2 bg-forest hover:bg-forest-light text-white text-xs font-bold rounded-xl shadow-xs flex items-center gap-1 transition-colors disabled:opacity-50"
                        >
                          <Download className="w-3.5 h-3.5" />
                          {downloadingId === p.id ? 'Generating...' : 'Download Invoice (PDF)'}
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Invoice / Receipt Modal */}
      {selectedReceipt && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-gray-100 pb-3">
              <div>
                <div className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-forest"></span>
                  <h3 className="text-base font-black text-gray-900">Official Purchase Receipt</h3>
                </div>
                <p className="text-xs text-gray-500 mt-0.5">Order #{selectedReceipt.order_number}</p>
              </div>
              <button
                onClick={() => setSelectedReceipt(null)}
                className="p-1 rounded-lg text-gray-400 hover:text-gray-700"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="p-3 rounded-xl bg-forest-50 border border-forest-100 space-y-1">
                <div className="flex justify-between">
                  <span className="text-gray-500">Produce:</span>
                  <span className="font-bold text-gray-900">{selectedReceipt.crop_name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Quantity:</span>
                  <span className="font-bold text-gray-900">
                    {selectedReceipt.quantity} {selectedReceipt.unit}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Unit Price:</span>
                  <span className="font-bold text-gray-900">
                    ₹{Number(selectedReceipt.agreed_price).toLocaleString()} / {selectedReceipt.unit}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Farmer:</span>
                  <span className="font-bold text-gray-900">{selectedReceipt.farmer_name}</span>
                </div>
              </div>

              <div className="space-y-1.5 pt-2">
                <div className="flex justify-between text-gray-600">
                  <span>Crop Subtotal:</span>
                  <span>
                    ₹{(Number(selectedReceipt.quantity) * Number(selectedReceipt.agreed_price)).toLocaleString()}
                  </span>
                </div>
                <div className="flex justify-between text-gray-600">
                  <span>Delivery Charge:</span>
                  <span>₹{Number(selectedReceipt.delivery_charge || 0).toLocaleString()}</span>
                </div>
                <div className="flex justify-between text-gray-600">
                  <span>Platform Processing:</span>
                  <span>₹{Number(selectedReceipt.platform_charge || 0).toLocaleString()}</span>
                </div>
                <div className="flex justify-between text-sm font-black text-forest border-t border-gray-200 pt-2">
                  <span>Total Amount Paid:</span>
                  <span>₹{Number(selectedReceipt.payable_amount || selectedReceipt.total_amount).toLocaleString()}</span>
                </div>
              </div>

              <div className="p-3 rounded-xl bg-gray-50 border border-gray-100 space-y-1 text-[11px] text-gray-500">
                <div>
                  Payment Gateway: <strong>Cashfree Payments</strong>
                </div>
                {selectedReceipt.cashfree_order_id && (
                  <div>
                    Cashfree Order ID: <span className="font-mono">{selectedReceipt.cashfree_order_id}</span>
                  </div>
                )}
                {selectedReceipt.cashfree_payment_id && (
                  <div>
                    Payment Ref: <span className="font-mono">{selectedReceipt.cashfree_payment_id}</span>
                  </div>
                )}
                {selectedReceipt.invoice_number && (
                  <div>
                    Receipt / Invoice Number: <strong className="font-mono text-gray-900">{selectedReceipt.invoice_number}</strong>
                  </div>
                )}
                <div>
                  Payment Status: <strong className="text-gray-900">{selectedReceipt.payment_status}</strong>
                  {selectedReceipt.payment_method ? ` (${selectedReceipt.payment_method})` : ''}
                </div>
                <div>
                  Fulfillment Status: <strong>{selectedReceipt.delivery_status || 'PREPARING'}</strong>
                </div>
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              {(selectedReceipt.invoice_id || (selectedReceipt.payment_status || '').toUpperCase().startsWith('PAID')) ? (
                <button
                  onClick={() => handleDownloadInvoice(selectedReceipt)}
                  disabled={downloadingId === selectedReceipt.id}
                  className="px-4 py-2 bg-forest hover:bg-forest-light text-white text-xs font-bold rounded-xl inline-flex items-center gap-1.5 disabled:opacity-50"
                >
                  <Download className="w-3.5 h-3.5" />
                  {downloadingId === selectedReceipt.id ? 'Downloading...' : 'Download Invoice (PDF)'}
                </button>
              ) : (
                <span className="text-[11px] text-amber-700 font-semibold self-center">
                  PDF invoice available after verified Cashfree payment
                </span>
              )}
              <button
                onClick={() => setSelectedReceipt(null)}
                className="px-4 py-2 bg-gray-200 hover:bg-gray-300 text-gray-800 text-xs font-bold rounded-xl"
              >
                Close Receipt
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
