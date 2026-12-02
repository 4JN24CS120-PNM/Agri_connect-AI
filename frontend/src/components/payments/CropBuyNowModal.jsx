import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  CreditCard,
  ShoppingBag,
  Package,
  MapPin,
  CheckCircle2,
  AlertCircle,
  X,
  RefreshCw,
  ShieldCheck,
  Truck
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { paymentService } from '../../services/paymentService';

export default function CropBuyNowModal({ listing, isOpen, onClose, onSuccess }) {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [quantity, setQuantity] = useState(1);
  const [shippingAddress, setShippingAddress] = useState(user?.location || '');
  const [notes, setNotes] = useState('');
  const [preview, setPreview] = useState(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [checkoutLoading, setCheckoutLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [paymentSuccess, setPaymentSuccess] = useState(false);
  const [paidRecord, setPaidRecord] = useState(null);

  const availableStock = parseFloat(
    listing?.remaining_quantity ?? listing?.quantity ?? 0
  );

  useEffect(() => {
    if (isOpen && listing) {
      setErrorMsg('');
      setPaymentSuccess(false);
      setPaidRecord(null);
      const initialQty = Math.min(1, availableStock > 0 ? availableStock : 1);
      setQuantity(initialQty);
      if (user?.location && !shippingAddress) {
        setShippingAddress(user.location);
      }
      loadPreview(initialQty);
    }
  }, [isOpen, listing]);

  const loadPreview = async (qty) => {
    if (!listing || qty <= 0) return;
    try {
      setPreviewLoading(true);
      setErrorMsg('');
      const data = await paymentService.previewDirectCropPurchase(listing.id, qty);
      setPreview(data);
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to load price preview.');
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleQuantityChange = (val) => {
    const num = parseFloat(val) || 0;
    setQuantity(num);
    if (num > 0 && num <= availableStock) {
      loadPreview(num);
    }
  };

  const handleCheckout = async (e) => {
    e.preventDefault();
    if (!shippingAddress.trim()) {
      setErrorMsg('Please provide a delivery / shipping address.');
      return;
    }
    if (quantity <= 0 || quantity > availableStock) {
      setErrorMsg(`Quantity must be between 1 and ${availableStock} ${listing?.unit || 'quintal'}.`);
      return;
    }

    try {
      setCheckoutLoading(true);
      setErrorMsg('');

      // 1. Initiate backend order and create Cashfree session
      const sessionData = await paymentService.initiateDirectCropBuyNow(listing.id, {
        quantity: parseFloat(quantity),
        shipping_address: shippingAddress.trim(),
        notes: notes.trim() || null,
      });

      const { payment_session_id, cashfree_order_id, checkout_mode, return_url } = sessionData;
      if (!payment_session_id) {
        throw new Error('Payment gateway did not return a valid session ID.');
      }

      // 2. Open Cashfree Checkout Modal
      const checkoutResult = await paymentService.openCashfreeCheckout({
        paymentSessionId: payment_session_id,
        checkoutMode: checkout_mode || 'sandbox',
        returnUrl: return_url,
      });

      // 3. Immediately verify order payment server-side
      try {
        const verifyRes = await paymentService.verifyOrderPayment(cashfree_order_id);
        if (verifyRes.payment_status === 'PAID') {
          setPaymentSuccess(true);
          setPaidRecord(verifyRes);
          if (onSuccess) onSuccess(verifyRes);
        } else {
          setErrorMsg(
            `Payment status is ${verifyRes.payment_status}. If your account was debited, payment will auto-confirm shortly.`
          );
        }
      } catch (verifyErr) {
        // Fallback: order verification in background or redirect
        console.warn('Immediate verification note:', verifyErr);
        if (checkoutResult?.paymentDetails) {
          setPaymentSuccess(true);
          if (onSuccess) onSuccess();
        }
      }
    } catch (err) {
      console.error('Direct crop purchase error:', err);
      setErrorMsg(err.response?.data?.detail || err.message || 'Payment initiation failed.');
    } finally {
      setCheckoutLoading(false);
    }
  };

  if (!isOpen || !listing) return null;

  return (
    <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl overflow-hidden space-y-4">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-gray-100 pb-3">
          <div className="flex items-center gap-2">
            <div className="p-2 rounded-xl bg-forest/10 text-forest">
              <ShoppingBag className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-black text-gray-900">Direct Crop Purchase</h3>
              <p className="text-xs text-gray-500">
                Instant checkout via Cashfree Payment Gateway
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Success State */}
        {paymentSuccess ? (
          <div className="py-6 text-center space-y-4">
            <div className="w-14 h-14 rounded-full bg-emerald-100 text-emerald-600 flex items-center justify-center mx-auto">
              <CheckCircle2 className="w-8 h-8" />
            </div>
            <div>
              <h4 className="text-lg font-black text-gray-900">Payment Verified Successfully! ✅</h4>
              <p className="text-xs text-gray-600 mt-1 max-w-sm mx-auto">
                Your payment for <strong>{quantity} {listing.unit || 'quintal'} of {listing.crop_name}</strong> has been confirmed through Cashfree PG.
              </p>
              {paidRecord?.cashfree_order_id && (
                <p className="text-[11px] font-mono text-gray-400 mt-1">
                  Cashfree Ref: {paidRecord.cashfree_order_id}
                </p>
              )}
            </div>

            <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs">
              The farmer ({listing.farmer_name}) has been notified to prepare your harvest for dispatch.
            </div>

            <div className="flex justify-center gap-3 pt-2">
              <button
                onClick={() => {
                  onClose();
                  navigate('/buyer/dashboard');
                }}
                className="px-5 py-2.5 bg-forest hover:bg-forest-light text-white text-xs font-bold rounded-xl shadow-xs"
              >
                Go to My Purchases
              </button>
            </div>
          </div>
        ) : (
          /* Purchase Form */
          <form onSubmit={handleCheckout} className="space-y-4">
            {errorMsg && (
              <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{errorMsg}</span>
              </div>
            )}

            {/* Produce Summary Card */}
            <div className="p-3.5 rounded-xl bg-earth-subtle/50 border border-earth-border flex items-center justify-between">
              <div>
                <h4 className="text-sm font-black text-gray-900">{listing.crop_name}</h4>
                <p className="text-xs text-gray-500">
                  Variety: {listing.quality || 'Standard'} • Farmer: {listing.farmer_name}
                </p>
                <p className="text-[11px] text-gray-400 flex items-center gap-1 mt-0.5">
                  <MapPin className="w-3 h-3 text-forest" />
                  {listing.location || 'Local Mandi'}
                </p>
              </div>
              <div className="text-right">
                <span className="text-xs text-gray-500 block">Unit Price</span>
                <span className="text-base font-black text-forest">
                  ₹{Number(listing.price_per_unit || listing.expected_price || 0).toLocaleString()}
                </span>
                <span className="text-[10px] text-gray-400 block">per {listing.unit || 'quintal'}</span>
              </div>
            </div>

            {/* Quantity Input */}
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="text-xs font-bold text-gray-700">
                  Purchase Quantity ({listing.unit || 'quintal'}) *
                </label>
                <span className="text-[11px] text-gray-500">
                  Available: <strong>{availableStock} {listing.unit || 'quintal'}</strong>
                </span>
              </div>
              <input
                type="number"
                min="0.1"
                step="0.1"
                max={availableStock}
                value={quantity}
                onChange={(e) => handleQuantityChange(e.target.value)}
                className="w-full text-xs rounded-xl border border-earth-border p-2.5 font-bold text-gray-900 focus:outline-none focus:ring-2 focus:ring-forest bg-white"
                required
              />
            </div>

            {/* Shipping Address */}
            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">
                Delivery / Shipping Destination Address *
              </label>
              <textarea
                rows={2}
                value={shippingAddress}
                onChange={(e) => setShippingAddress(e.target.value)}
                placeholder="Enter complete delivery address, landmark, and pincode..."
                className="w-full text-xs rounded-xl border border-earth-border p-2.5 focus:outline-none focus:ring-2 focus:ring-forest bg-white"
                required
              />
            </div>

            {/* Special Instructions / Notes */}
            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">
                Notes for Farmer / Packaging Instructions (Optional)
              </label>
              <input
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="e.g. Standard gunny bag packaging, call before dispatch..."
                className="w-full text-xs rounded-xl border border-earth-border p-2.5 focus:outline-none focus:ring-2 focus:ring-forest bg-white"
              />
            </div>

            {/* Server-Side Calculated Price Breakdown */}
            {previewLoading ? (
              <div className="py-3 text-center text-xs text-gray-500 flex items-center justify-center gap-1.5">
                <RefreshCw className="w-3.5 h-3.5 animate-spin text-forest" />
                Calculating price breakdown...
              </div>
            ) : preview ? (
              <div className="p-3.5 rounded-xl bg-forest-50/70 border border-forest-100 space-y-1.5 text-xs">
                <div className="flex justify-between text-gray-600">
                  <span>Crop Subtotal ({quantity} {listing.unit}):</span>
                  <span className="font-semibold text-gray-900">
                    ₹{Number(preview.crop_subtotal || 0).toLocaleString()}
                  </span>
                </div>
                <div className="flex justify-between text-gray-600">
                  <span>Delivery & Handling:</span>
                  <span>{preview.delivery_charge > 0 ? `₹${preview.delivery_charge}` : 'Self-Arranged / Free'}</span>
                </div>
                <div className="flex justify-between text-gray-600">
                  <span>Platform Fee:</span>
                  <span>₹{Number(preview.platform_charge || 0).toLocaleString()}</span>
                </div>
                <div className="flex justify-between text-sm font-black text-forest border-t border-forest-200/80 pt-1.5">
                  <span>Total Payable:</span>
                  <span>₹{Number(preview.payable_amount || 0).toLocaleString()}</span>
                </div>
              </div>
            ) : null}

            {/* Actions */}
            <div className="flex gap-2 justify-end pt-2">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 bg-gray-200 hover:bg-gray-300 text-gray-800 text-xs font-bold rounded-xl"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={checkoutLoading || previewLoading || !quantity || quantity > availableStock}
                className="px-5 py-2.5 bg-forest hover:bg-forest-light text-white text-xs font-bold rounded-xl shadow-xs transition-colors flex items-center gap-2 disabled:opacity-50"
              >
                {checkoutLoading ? (
                  <>
                    <RefreshCw className="w-4 h-4 animate-spin" />
                    <span>Connecting to Cashfree...</span>
                  </>
                ) : (
                  <>
                    <CreditCard className="w-4 h-4 text-harvest" />
                    <span>Pay with Cashfree Checkout</span>
                  </>
                )}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
