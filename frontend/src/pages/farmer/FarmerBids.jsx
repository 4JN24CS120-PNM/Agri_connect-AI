import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { biddingService } from '../../services/biddingService';
import socketService from '../../services/socketService';
import {
  Gavel,
  CheckCircle2,
  XCircle,
  ShieldCheck,
  Sparkles,
  ArrowRight,
  Truck,
  Calendar,
  AlertCircle
} from 'lucide-react';

const FarmerBids = () => {
  const [bids, setBids] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('ACTIVE');
  const [acceptModal, setAcceptModal] = useState(null);
  const [acceptNotes, setAcceptNotes] = useState('Agreed via AgriConnect Farmer Portal');
  const [partialQty, setPartialQty] = useState('');
  const [rejectModal, setRejectModal] = useState(null);
  const [rejectReason, setRejectReason] = useState('Selected a higher or better-aligned buyer offer');
  const [compareData, setCompareData] = useState(null);
  const [msg, setMsg] = useState('');
  const [errMsg, setErrMsg] = useState('');
  const [busy, setBusy] = useState(false);

  const fetchBids = async () => {
    try {
      setLoading(true);
      const data = await biddingService.getFarmerReceivedBids();
      setBids(data || []);
    } catch (err) {
      setErrMsg(err.response?.data?.detail || 'Failed to load incoming buyer bids');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBids();
    socketService.onNewBid(() => fetchBids());
    return () => socketService.off('new_bid');
  }, []);

  const handleOpenAccept = (bid) => {
    setAcceptModal(bid);
    setPartialQty(String(bid.requested_quantity));
  };

  const handleConfirmAccept = async (e) => {
    e.preventDefault();
    if (!acceptModal) return;
    setBusy(true);
    setErrMsg('');
    try {
      const payload = {
        notes: acceptNotes
      };
      if (acceptModal.listing_allow_partial_sales && partialQty) {
        payload.partial_quantity = parseFloat(partialQty);
      }
      const tx = await biddingService.acceptBid(acceptModal.id, payload);
      setMsg(
        `Bid #${acceptModal.id} accepted! Order ${tx.order_number || tx.receipt_number} generated (${tx.order_confirmation_status}).`
      );
      setAcceptModal(null);
      fetchBids();
    } catch (err) {
      setErrMsg(err.response?.data?.detail || 'Failed to accept bid');
    } finally {
      setBusy(false);
    }
  };

  const handleConfirmReject = async (e) => {
    e.preventDefault();
    if (!rejectModal) return;
    setBusy(true);
    setErrMsg('');
    try {
      await biddingService.rejectBid(rejectModal.id, rejectReason);
      setMsg(`Bid #${rejectModal.id} declined.`);
      setRejectModal(null);
      fetchBids();
    } catch (err) {
      setErrMsg(err.response?.data?.detail || 'Failed to reject bid');
    } finally {
      setBusy(false);
    }
  };

  const handleCompareListing = async (listingId) => {
    try {
      const res = await biddingService.compareListingBids(listingId);
      setCompareData(res);
    } catch (err) {
      setErrMsg(err.response?.data?.detail || 'Could not load comparison summary');
    }
  };

  const filtered = bids.filter((b) => statusFilter === 'ALL' || b.status === statusFilter);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-black text-gray-900 flex items-center gap-2">
            <Gavel className="w-6 h-6 text-forest" />
            Received Buyer Bids & Offer Management
          </h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Compare verified buyer bids side by side, check pickup & transport terms, and explicitly accept or reject offers
          </p>
        </div>
        <Link
          to="/farmer/transactions"
          className="px-4 py-2 rounded-xl bg-forest text-white text-xs font-bold flex items-center gap-1.5 self-start"
        >
          <span>View Orders & Settlements</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>

      {msg && (
        <div className="p-3 rounded-xl bg-green-50 border border-green-200 text-green-800 text-xs font-bold flex justify-between">
          <span>✅ {msg}</span>
          <button onClick={() => setMsg('')} className="underline">Dismiss</button>
        </div>
      )}
      {errMsg && (
        <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errMsg}</span>
        </div>
      )}

      {/* Filter Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-earth-border pb-2 text-xs">
        {['ACTIVE', 'ACCEPTED', 'REJECTED', 'ALL'].map((s) => (
          <button
            key={s}
            onClick={() => setStatusFilter(s)}
            className={`px-3 py-1.5 rounded-xl font-bold ${
              statusFilter === s ? 'bg-forest text-white' : 'bg-white border border-gray-200 text-gray-600'
            }`}
          >
            {s === 'ALL' ? `All (${bids.length})` : `${s} (${bids.filter((b) => b.status === s).length})`}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="py-12 text-center text-xs text-gray-500">Loading incoming bids...</div>
      ) : filtered.length === 0 ? (
        <div className="bg-white rounded-2xl border border-earth-border p-12 text-center text-xs text-gray-500">
          No {statusFilter.toLowerCase()} bids found across your crop listings.
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {filtered.map((b) => (
            <div
              key={b.id}
              className={`bg-white p-5 rounded-2xl border shadow-sm space-y-3 ${
                b.is_highest_bid && b.status === 'ACTIVE'
                  ? 'border-amber-300 ring-1 ring-amber-200'
                  : 'border-earth-border'
              }`}
            >
              <div className="flex justify-between items-start gap-2">
                <div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-[10px] font-bold text-gray-400 uppercase">
                      Lot #{b.listing_id} · Bid #{b.id}
                    </span>
                    {b.is_highest_bid && b.status === 'ACTIVE' && (
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-100 text-amber-800">
                        Highest Offer
                      </span>
                    )}
                    {b.listing_allow_partial_sales && (
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-50 text-blue-700">
                        Partial Sales Allowed
                      </span>
                    )}
                  </div>
                  <h3 className="text-base font-bold text-gray-900 mt-0.5">{b.crop_name}</h3>
                  <div className="flex flex-wrap items-center gap-2 text-xs text-gray-600 mt-0.5">
                    <span className="font-semibold text-gray-900">{b.buyer_business || b.buyer_name}</span>
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold inline-flex items-center gap-1 ${
                        b.buyer_verification_status === 'VERIFIED'
                          ? 'bg-emerald-100 text-emerald-800'
                          : 'bg-yellow-100 text-yellow-800'
                      }`}
                    >
                      <ShieldCheck className="w-3 h-3" />
                      {b.buyer_verification_status || 'PENDING'}
                    </span>
                  </div>
                </div>

                <span
                  className={`px-2.5 py-1 rounded-full text-[10px] font-bold ${
                    b.status === 'ACCEPTED'
                      ? 'bg-green-100 text-green-800'
                      : b.status === 'REJECTED'
                      ? 'bg-red-100 text-red-800'
                      : 'bg-emerald-100 text-emerald-800'
                  }`}
                >
                  {b.status}
                </span>
              </div>

              <div className="grid grid-cols-3 gap-2 p-3 rounded-xl bg-forest-50/70 border border-forest-100 text-xs">
                <div>
                  <span className="text-[10px] text-gray-500 block">Offered Rate</span>
                  <span className="text-sm font-black text-forest">
                    ₹{b.bid_amount?.toLocaleString()}
                  </span>
                  <span className="text-[10px] text-gray-500"> /{b.listing_unit}</span>
                </div>
                <div>
                  <span className="text-[10px] text-gray-500 block">Requested Qty</span>
                  <span className="text-sm font-bold text-gray-900">
                    {b.requested_quantity} {b.listing_unit}
                  </span>
                  <span className="text-[10px] text-gray-500 block">
                    ({b.listing_remaining_quantity} avail)
                  </span>
                </div>
                <div className="text-right">
                  <span className="text-[10px] text-gray-500 block">Total Value</span>
                  <span className="text-sm font-black text-gray-900">
                    ₹{b.total_bid_amount?.toLocaleString()}
                  </span>
                </div>
              </div>

              <div className="flex flex-wrap gap-3 text-[11px] text-gray-600">
                <span className="flex items-center gap-1">
                  <Calendar className="w-3.5 h-3.5 text-forest" /> Pickup: {b.pickup_date || 'Flexible'}
                </span>
                <span className="flex items-center gap-1">
                  <Truck className="w-3.5 h-3.5 text-forest" /> {b.transport_arrangement || 'Buyer Arranged'}
                </span>
                <span className="text-gray-400 ml-auto">
                  {new Date(b.created_at).toLocaleString()}
                </span>
              </div>

              {b.rejection_reason && (
                <div className="text-[11px] text-red-700 bg-red-50 px-2.5 py-1.5 rounded-lg">
                  Decline note: {b.rejection_reason}
                </div>
              )}

              <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-gray-100 text-xs">
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleCompareListing(b.listing_id)}
                    className="px-2.5 py-1.5 rounded-lg border border-earth-border hover:bg-earth-subtle text-[11px] font-semibold flex items-center gap-1"
                  >
                    <Sparkles className="w-3.5 h-3.5 text-harvest" /> Compare All
                  </button>
                  <Link to={`/farmer/bidding/${b.listing_id}`} className="text-[11px] font-bold text-forest hover:underline">
                    View Lot
                  </Link>
                </div>

                {b.status === 'ACTIVE' && (
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setRejectModal(b)}
                      className="px-3 py-1.5 rounded-xl border border-red-200 bg-red-50 text-red-700 font-bold hover:bg-red-100 inline-flex items-center gap-1"
                    >
                      <XCircle className="w-3.5 h-3.5" /> Reject
                    </button>
                    <button
                      type="button"
                      onClick={() => handleOpenAccept(b)}
                      className="px-3.5 py-1.5 rounded-xl bg-forest text-white font-bold hover:bg-forest-light shadow-sm inline-flex items-center gap-1"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" /> Accept Bid
                    </button>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Explicit Accept Modal */}
      {acceptModal && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <form onSubmit={handleConfirmAccept} className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-2xl border border-earth-border text-xs">
            <h3 className="text-base font-bold text-gray-900">Confirm Explicit Bid Acceptance</h3>
            <p className="text-gray-600">
              Accepting this bid reserves inventory and generates a buyer confirmation order (`24h` confirmation window). No bids are ever auto-accepted.
            </p>
            <div className="p-3 rounded-xl bg-forest-50 border border-forest-100 space-y-1">
              <div><strong>Buyer:</strong> {acceptModal.buyer_business} ({acceptModal.buyer_verification_status})</div>
              <div><strong>Rate:</strong> ₹{acceptModal.bid_amount.toLocaleString()} / {acceptModal.listing_unit}</div>
              <div><strong>Requested Qty:</strong> {acceptModal.requested_quantity} {acceptModal.listing_unit}</div>
            </div>
            {acceptModal.listing_allow_partial_sales && (
              <div>
                <label className="font-bold text-gray-700 block mb-1">
                  Accepted Quantity ({acceptModal.listing_unit}) — Partial Sales Enabled
                </label>
                <input
                  type="number"
                  step="0.5"
                  min="0.5"
                  max={Math.min(acceptModal.requested_quantity, acceptModal.listing_remaining_quantity)}
                  value={partialQty}
                  onChange={(e) => setPartialQty(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-gray-300"
                />
              </div>
            )}
            <div>
              <label className="font-bold text-gray-700 block mb-1">Farmer Notes</label>
              <input
                type="text"
                value={acceptNotes}
                onChange={(e) => setAcceptNotes(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300"
              />
            </div>
            <div className="flex gap-2 justify-end pt-2">
              <button type="button" onClick={() => setAcceptModal(null)} className="px-4 py-2 rounded-xl border border-gray-300">Cancel</button>
              <button type="submit" disabled={busy} className="px-4 py-2 rounded-xl bg-forest text-white font-bold">
                {busy ? 'Creating Order...' : 'Confirm & Create Order'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Reject Modal */}
      {rejectModal && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <form onSubmit={handleConfirmReject} className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-2xl border border-earth-border text-xs">
            <h3 className="text-base font-bold text-gray-900">Reject Bid #{rejectModal.id}</h3>
            <div>
              <label className="font-bold text-gray-700 block mb-1">Reason for Buyer</label>
              <input
                type="text"
                required
                value={rejectReason}
                onChange={(e) => setRejectReason(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300"
              />
            </div>
            <div className="flex gap-2 justify-end">
              <button type="button" onClick={() => setRejectModal(null)} className="px-4 py-2 rounded-xl border border-gray-300">Cancel</button>
              <button type="submit" disabled={busy} className="px-4 py-2 rounded-xl bg-red-600 text-white font-bold">
                Reject Bid
              </button>
            </div>
          </form>
        </div>
      )}

      {/* AI Comparison Insight Modal */}
      {compareData && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 space-y-3 shadow-2xl text-xs">
            <div className="flex justify-between items-center">
              <h3 className="text-base font-bold text-gray-900 flex items-center gap-1.5">
                <Sparkles className="w-4 h-4 text-harvest" /> Bid Comparison — {compareData.crop_name}
              </h3>
              <button onClick={() => setCompareData(null)} className="text-gray-500 underline">Close</button>
            </div>
            <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-900">
              {compareData.advisory_reason}
            </div>
            <div className="space-y-1.5 max-h-60 overflow-y-auto">
              {(compareData.bids || []).map((b) => (
                <div key={b.id} className="p-2.5 rounded-xl border border-gray-100 flex justify-between items-center">
                  <div>
                    <div className="font-bold">{b.buyer_business} ({b.buyer_verification_status})</div>
                    <div className="text-[11px] text-gray-500">
                      {b.requested_quantity} {compareData.unit} · {b.transport_arrangement}
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="font-black text-forest">₹{b.bid_amount.toLocaleString()}/{compareData.unit}</div>
                    <div className="text-[10px] text-gray-500">Total ₹{b.total_bid_amount.toLocaleString()}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default FarmerBids;
