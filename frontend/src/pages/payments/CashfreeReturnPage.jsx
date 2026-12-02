import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { CheckCircle2, AlertTriangle, Clock, Loader2, ArrowRight, ShieldCheck } from 'lucide-react';
import { paymentService } from '../../services/paymentService';

const CashfreeReturnPage = () => {
  const [searchParams] = useSearchParams();
  const orderId = searchParams.get('order_id') || '';
  const paymentType = searchParams.get('type') || '';

  const [verifying, setVerifying] = useState(true);
  const [payment, setPayment] = useState(null);
  const [error, setError] = useState('');

  const verifyFromBackend = async () => {
    if (!orderId) {
      setError('Missing Cashfree order_id in return URL.');
      setVerifying(false);
      return;
    }
    setVerifying(true);
    setError('');
    try {
      const data = await paymentService.verifyOrderPayment(orderId);
      setPayment(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to verify payment status with backend.');
    } finally {
      setVerifying(false);
    }
  };

  useEffect(() => {
    verifyFromBackend();
  }, [orderId]);

  const status = payment?.payment_status;
  const isPaid = status === 'PAID';
  const isPending = status === 'PENDING' || status === 'CREATED';

  return (
    <div className="max-w-xl mx-auto my-8">
      <div className="bg-white rounded-2xl border border-earth-border shadow-md p-6 md:p-8 space-y-5">
        <div className="flex items-center gap-2 text-xs font-bold uppercase text-forest">
          <ShieldCheck className="w-4 h-4" />
          Cashfree Server-Side Verification
        </div>

        {verifying ? (
          <div className="py-10 text-center space-y-3">
            <Loader2 className="w-10 h-10 text-forest animate-spin mx-auto" />
            <h2 className="text-lg font-bold text-gray-900">Verifying Payment Status via Cashfree Backend...</h2>
            <p className="text-xs text-gray-500">
              Checking authoritative transaction status for order <span className="font-mono font-bold">{orderId}</span>
            </p>
          </div>
        ) : error ? (
          <div className="space-y-4">
            <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-red-800 text-xs flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
              <div>
                <p className="font-bold">Verification Failed</p>
                <p className="mt-0.5">{error}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={verifyFromBackend}
              className="px-4 py-2 rounded-xl bg-forest text-white text-xs font-bold"
            >
              Retry Backend Verification
            </button>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="flex items-center gap-3">
              {isPaid ? (
                <CheckCircle2 className="w-10 h-10 text-emerald-600 shrink-0" />
              ) : isPending ? (
                <Clock className="w-10 h-10 text-amber-600 shrink-0" />
              ) : (
                <AlertTriangle className="w-10 h-10 text-red-600 shrink-0" />
              )}
              <div>
                <h1 className="text-xl font-black text-gray-900">
                  {isPaid
                    ? 'Payment Verified & Confirmed!'
                    : isPending
                    ? 'Payment Status Pending'
                    : `Payment ${status || 'Failed'}`}
                </h1>
                <p className="text-xs text-gray-600">
                  Order Ref: <span className="font-mono font-bold">{payment.cashfree_order_id}</span>
                </p>
              </div>
            </div>

            <div className="p-4 rounded-xl bg-gray-50 border border-gray-200 text-xs space-y-1.5">
              <div className="flex justify-between">
                <span className="text-gray-500">Payment Type:</span>
                <strong>{payment.payment_type}</strong>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Verified Status:</span>
                <strong className={isPaid ? 'text-emerald-700' : isPending ? 'text-amber-700' : 'text-red-700'}>
                  {payment.payment_status}
                </strong>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Amount:</span>
                <strong>₹{Number(payment.total_amount || 0).toLocaleString()} {payment.currency}</strong>
              </div>
              {payment.cf_payment_id && (
                <div className="flex justify-between">
                  <span className="text-gray-500">Cashfree Payment ID:</span>
                  <strong className="font-mono">{payment.cf_payment_id}</strong>
                </div>
              )}
              <div className="flex justify-between">
                <span className="text-gray-500">Seller Settlement Status:</span>
                <strong>{payment.settlement_status}</strong>
              </div>
              {payment.settlement_note && (
                <p className="text-[11px] text-amber-800 pt-1 border-t border-gray-200">{payment.settlement_note}</p>
              )}
              {payment.failure_reason && (
                <p className="text-[11px] text-red-700 pt-1 border-t border-gray-200">Reason: {payment.failure_reason}</p>
              )}
            </div>

            <div className="flex flex-wrap gap-2">
              {isPending && (
                <button
                  type="button"
                  onClick={verifyFromBackend}
                  className="px-4 py-2 rounded-xl bg-amber-600 text-white text-xs font-bold"
                >
                  Re-check Status
                </button>
              )}
              {paymentType === 'EQUIPMENT_PURCHASE' || payment.payment_type === 'EQUIPMENT_PURCHASE' ? (
                <Link
                  to="/equipment"
                  className="px-4 py-2 rounded-xl bg-forest text-white text-xs font-bold inline-flex items-center gap-1"
                >
                  <span>Go to Equipment Bookings</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              ) : (
                <Link
                  to="/buyer/transactions"
                  className="px-4 py-2 rounded-xl bg-forest text-white text-xs font-bold inline-flex items-center gap-1"
                >
                  <span>Go to Auction Orders</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default CashfreeReturnPage;
