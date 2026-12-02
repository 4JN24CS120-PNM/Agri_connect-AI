import React, { useState, useEffect } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import { listingService } from '../../services/listingService';
import { biddingService } from '../../services/biddingService';
import socketService from '../../services/socketService';
import VoiceFieldButton from '../../components/voice/VoiceFieldButton';
import CropBuyNowModal from '../../components/payments/CropBuyNowModal';
import {
  Gavel,
  MapPin,
  CheckCircle2,
  XCircle,
  AlertCircle,
  ArrowLeft,
  TrendingUp,
  ShieldCheck,
  ShieldAlert,
  RotateCcw,
  Sparkles,
  Calendar,
  Truck,
  CreditCard,
  ShoppingBag
} from 'lucide-react';

const ListingDetail = ({ farmerAuctionOnly = false }) => {
  const { id } = useParams();
  const { user, isBuyer } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const [listing, setListing] = useState(null);
  const [bids, setBids] = useState([]);
  const [compareInsight, setCompareInsight] = useState(null);
  const [loading, setLoading] = useState(true);
  const [fetchError, setFetchError] = useState(null);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  // Bid Form
  const [bidAmount, setBidAmount] = useState('');
  const [requestedQty, setRequestedQty] = useState('');
  const [pickupDate, setPickupDate] = useState(new Date().toISOString().split('T')[0]);
  const [transportArrangement, setTransportArrangement] = useState('Buyer Arranged');
  const [deliveryReq, setDeliveryReq] = useState('Standard APMC / Farm Pickup');
  const [submittingBid, setSubmittingBid] = useState(false);

  // Farmer Accept/Reject Modals
  const [selectedBidToAccept, setSelectedBidToAccept] = useState(null);
  const [partialQtyAccept, setPartialQtyAccept] = useState('');
  const [acceptNotes, setAcceptNotes] = useState('Agreed via AgriConnect Live Auction');
  const [accepting, setAccepting] = useState(false);
  const [tradeReceipt, setTradeReceipt] = useState(null);
  const [buyModalOpen, setBuyModalOpen] = useState(false);

  const currentUserId = user?.user_id || user?.id;
  const trimmedId = String(id ?? '').trim();
  const isValidNumericId = /^\d+$/.test(trimmedId) && parseInt(trimmedId, 10) > 0;
  const listingNumericId = isValidNumericId ? parseInt(trimmedId, 10) : null;

  useEffect(() => {
    setLoading(true);
    setFetchError(null);
    setError('');
    setSuccessMsg('');
    setListing(null);
    setBids([]);
    setCompareInsight(null);
    setSelectedBidToAccept(null);
    setTradeReceipt(null);
    setBidAmount('');
    setRequestedQty('');

    if (!listingNumericId) {
      setFetchError({
        type: 'NOT_FOUND',
        message: 'Auction not found. The requested auction ID is invalid.'
      });
      setLoading(false);
      return undefined;
    }

    let isMounted = true;
    const handleNewBid = (newBid) => {
      if (isMounted && newBid && Number(newBid.listing_id) === listingNumericId) {
        fetchListingAndBids();
      }
    };
    const handleBidAccepted = (txData) => {
      if (isMounted && txData && Number(txData.listing_id) === listingNumericId) {
        fetchListingAndBids();
      }
    };

    fetchListingAndBids();
    socketService.connect();
    socketService.joinListing(listingNumericId);
    socketService.onNewBid(handleNewBid);
    socketService.onBidAccepted(handleBidAccepted);

    return () => {
      isMounted = false;
      socketService.leaveListing(listingNumericId);
      socketService.off('new_bid');
      socketService.off('bid_accepted');
    };
  }, [id, farmerAuctionOnly, currentUserId, user?.role]);

  const fetchListingAndBids = async () => {
    if (!listingNumericId) {
      setFetchError({
        type: 'NOT_FOUND',
        message: 'Auction not found. The requested auction ID is invalid.'
      });
      setLoading(false);
      return;
    }

    setFetchError(null);
    try {
      let listingRes = null;
      let bidsRes = [];

      if (farmerAuctionOnly) {
        const auctionData = await listingService.getFarmerAuctionDetail(listingNumericId);
        listingRes = auctionData?.listing || null;
        bidsRes = Array.isArray(auctionData?.bids) ? auctionData.bids : [];
      } else {
        const [rawListing, rawBids] = await Promise.all([
          listingService.getListingDetail(listingNumericId),
          biddingService.getListingBids(listingNumericId)
        ]);
        listingRes = rawListing || null;
        bidsRes = Array.isArray(rawBids) ? rawBids : [];
      }

      if (!listingRes) {
        setFetchError({ type: 'NOT_FOUND', message: 'Auction not found.' });
        setListing(null);
        setBids([]);
        return;
      }

      const userRole = (user?.role || '').toUpperCase();
      if (
        farmerAuctionOnly &&
        userRole !== 'ADMIN' &&
        (!currentUserId || Number(currentUserId) !== Number(listingRes.farmer_id))
      ) {
        setFetchError({
          type: 'FORBIDDEN',
          message: 'Access denied: you do not own this auction.'
        });
        setListing(null);
        setBids([]);
        return;
      }

      setListing(listingRes);
      setBids(bidsRes);

      const avail = Number(listingRes.remaining_quantity ?? listingRes.quantity ?? 0);
      const minPriceVal = Number(listingRes.minimum_price ?? 0);
      const curHighest = Number(listingRes.current_highest_bid ?? 0);

      setBidAmount((prev) => {
        if (prev) return prev;
        const nextSuggested = curHighest > 0 ? curHighest + 50 : minPriceVal + 50;
        return String(nextSuggested);
      });
      setRequestedQty((prev) => prev || String(avail));

      if (currentUserId && Number(currentUserId) === Number(listingRes.farmer_id)) {
        try {
          const cmp = await biddingService.compareListingBids(listingNumericId);
          setCompareInsight(cmp);
        } catch {
          // Optional advisory info should not fail page render
        }
      }
    } catch (err) {
      const status = err?.response?.status;
      const detail = err?.response?.data?.detail;
      if (status === 404) {
        setFetchError({
          type: 'NOT_FOUND',
          message: detail || 'Auction not found. It may have been removed.'
        });
      } else if (status === 403 || status === 401) {
        setFetchError({
          type: 'FORBIDDEN',
          message: detail || 'Access denied: you do not have permission to view this auction.'
        });
      } else {
        setFetchError({
          type: 'NETWORK',
          message: detail || err?.message || 'Unable to load auction details. Please retry.'
        });
      }
      setListing(null);
    } finally {
      setLoading(false);
    }
  };

  const handlePlaceBid = async (e) => {
    e.preventDefault();
    setError('');
    setSuccessMsg('');

    const amt = parseFloat(bidAmount);
    const reqQ = parseFloat(requestedQty) || (listing.remaining_quantity ?? listing.quantity);
    if (isNaN(amt) || amt <= 0) {
      setError('Please enter a valid positive bid amount');
      return;
    }
    if (amt < Number(listing.minimum_price ?? 0)) {
      setError(`Bid cannot be lower than farmer's floor price of ₹${Number(listing.minimum_price ?? 0).toLocaleString()}`);
      return;
    }
    if (!listing.allow_partial_sales && listing.current_highest_bid && amt <= listing.current_highest_bid) {
      setError(`Bid must be strictly higher than current highest bid of ₹${Number(listing.current_highest_bid ?? 0).toLocaleString()}`);
      return;
    }

    setSubmittingBid(true);
    try {
      await biddingService.placeBid({
        listing_id: parseInt(id, 10),
        bid_amount: amt,
        requested_quantity: reqQ,
        pickup_date: pickupDate,
        transport_arrangement: transportArrangement,
        delivery_requirements: deliveryReq
      });
      setSuccessMsg('Your competitive bid has been broadcast live!');
      setBidAmount((amt + 50).toString());
      fetchListingAndBids();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to submit bid');
    } finally {
      setSubmittingBid(false);
    }
  };

  const handleAcceptBid = async () => {
    if (!selectedBidToAccept) return;
    setAccepting(true);
    setError('');
    try {
      const payload = { notes: acceptNotes };
      if (listing.allow_partial_sales && partialQtyAccept) {
        payload.partial_quantity = parseFloat(partialQtyAccept);
      }
      const tx = await biddingService.acceptBid(selectedBidToAccept.id, payload);
      setTradeReceipt(tx);
      setSelectedBidToAccept(null);
      fetchListingAndBids();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to accept bid');
    } finally {
      setAccepting(false);
    }
  };

  const handleRejectBid = async (bid) => {
    const reason = window.prompt('Optional reason for declining this bid:', 'Farmer declined offer');
    if (reason === null) return;
    try {
      await biddingService.rejectBid(bid.id, reason);
      setSuccessMsg(`Bid #${bid.id} rejected.`);
      fetchListingAndBids();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to reject bid');
    }
  };

  const fallbackDestination =
    (user?.role || '').toUpperCase() === 'FARMER'
      ? '/farmer/listings'
      : (user?.role || '').toUpperCase() === 'BUYER'
      ? '/buyer/marketplace'
      : '/';

  if (loading) {
    return (
      <div className="max-w-3xl mx-auto my-12 bg-white rounded-2xl border border-earth-border shadow-sm p-10 text-center space-y-3">
        <div className="w-8 h-8 border-4 border-forest border-t-transparent rounded-full animate-spin mx-auto" />
        <p className="text-sm font-semibold text-gray-600">Loading auction details...</p>
      </div>
    );
  }

  if (fetchError?.type === 'FORBIDDEN') {
    return (
      <div className="max-w-xl mx-auto my-12 bg-white rounded-2xl border border-amber-200 shadow-sm p-8 text-center space-y-4">
        <div className="w-12 h-12 rounded-full bg-amber-50 text-amber-700 flex items-center justify-center mx-auto">
          <ShieldAlert className="w-6 h-6" />
        </div>
        <h2 className="text-xl font-bold text-gray-900">Access denied</h2>
        <p className="text-sm text-gray-600">
          {fetchError.message || 'You do not have permission to view this auction.'}
        </p>
        <div className="flex flex-wrap justify-center gap-3 pt-2">
          <Link
            to={fallbackDestination}
            className="px-4 py-2 rounded-xl bg-forest text-white text-xs font-bold hover:bg-forest-light"
          >
            Back to Listings
          </Link>
        </div>
      </div>
    );
  }

  if (fetchError?.type === 'NETWORK') {
    return (
      <div className="max-w-xl mx-auto my-12 bg-white rounded-2xl border border-red-200 shadow-sm p-8 text-center space-y-4">
        <div className="w-12 h-12 rounded-full bg-red-50 text-red-600 flex items-center justify-center mx-auto">
          <AlertCircle className="w-6 h-6" />
        </div>
        <h2 className="text-xl font-bold text-gray-900">Failed to load auction</h2>
        <p className="text-sm text-gray-600">
          {fetchError.message || 'Could not reach the auction server. Please try again.'}
        </p>
        <div className="flex flex-wrap justify-center gap-3 pt-2">
          <button
            type="button"
            onClick={() => {
              setLoading(true);
              fetchListingAndBids();
            }}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-forest text-white text-xs font-bold hover:bg-forest-light"
          >
            <RotateCcw className="w-4 h-4" /> Retry
          </button>
          <Link
            to={fallbackDestination}
            className="px-4 py-2 rounded-xl border border-gray-200 text-xs font-semibold text-gray-700 hover:bg-gray-50"
          >
            Back to Listings
          </Link>
        </div>
      </div>
    );
  }

  if (fetchError?.type === 'NOT_FOUND' || !listing) {
    return (
      <div className="max-w-xl mx-auto my-12 bg-white rounded-2xl border border-red-200 shadow-sm p-8 text-center space-y-4">
        <div className="w-12 h-12 rounded-full bg-red-50 text-red-600 flex items-center justify-center mx-auto">
          <XCircle className="w-6 h-6" />
        </div>
        <h2 className="text-xl font-bold text-gray-900">Auction not found</h2>
        <p className="text-sm text-gray-600">
          {fetchError?.message || 'The requested auction could not be found or has been deleted.'}
        </p>
        <div className="flex flex-wrap justify-center gap-3 pt-2">
          <Link
            to={fallbackDestination}
            className="px-4 py-2 rounded-xl bg-forest text-white text-xs font-bold hover:bg-forest-light"
          >
            Back to Listings
          </Link>
        </div>
      </div>
    );
  }

  const isOwner = Boolean(currentUserId && Number(currentUserId) === Number(listing.farmer_id));
  const isAuctionOpen = listing.status === 'OPEN' || listing.status === 'PARTIALLY_SOLD';
  const totalQty = Number(listing.quantity ?? 0);
  const remainingQty = Number(listing.remaining_quantity ?? listing.quantity ?? 0);
  const minimumPriceVal = Number(listing.minimum_price ?? 0);
  const expectedPriceVal = Number(listing.expected_price ?? listing.minimum_price ?? 0);
  const highestBidValue = Number(listing.current_highest_bid || (bids.length > 0 ? bids[0]?.bid_amount : 0) || 0);

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <button onClick={() => navigate(-1)} className="inline-flex items-center gap-1.5 text-xs font-bold text-gray-600 hover:text-forest">
          <ArrowLeft className="w-4 h-4" /> Back
        </button>
        <div className="flex items-center gap-2">
          {listing.allow_partial_sales && (
            <span className="px-3 py-1 rounded-full text-xs font-bold bg-blue-100 text-blue-800">Partial Quantity Allowed</span>
          )}
          <span className={`px-3 py-1 rounded-full text-xs font-bold ${isAuctionOpen ? 'bg-green-100 text-green-800' : 'bg-gray-200 text-gray-800'}`}>
            Status: {listing.status}
          </span>
        </div>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {successMsg && (
        <div className="p-3.5 rounded-xl bg-green-50 border border-green-200 text-green-800 text-xs flex items-center gap-2 font-bold">
          <CheckCircle2 className="w-4 h-4 text-green-600 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 space-y-5">
          <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
            <div className="h-56 bg-gray-100 relative overflow-hidden">
              <img
                src={listing.image_url || '/images/crops/tomato.jpg'}
                alt={listing.crop_name || 'Crop Produce'}
                onError={(e) => {
                  if (e.currentTarget.dataset.fallbackApplied) return;
                  e.currentTarget.dataset.fallbackApplied = '1';
                  e.currentTarget.src = '/images/crops/tomato.jpg';
                }}
                className="w-full h-full object-cover"
              />
              <div className="absolute top-3 left-3 px-2.5 py-1 rounded-lg bg-forest/90 text-white text-[11px] font-bold">{listing.category || 'Produce'}</div>
              <div className="absolute bottom-3 right-3 px-2.5 py-1 rounded-lg bg-white/95 text-forest text-[11px] font-extrabold shadow">{listing.quality || 'Standard'}</div>
            </div>
            <div className="p-5 space-y-4 text-xs">
              <div>
                <h1 className="text-xl font-black text-gray-900">{listing.crop_name}</h1>
                <p className="text-gray-500 text-[11px] mt-0.5 flex items-center gap-1"><MapPin className="w-3.5 h-3.5" /> {listing.location || 'Farm Location'}</p>
              </div>
              <div className="grid grid-cols-2 gap-3 p-3.5 rounded-xl bg-earth-subtle/50 border border-earth-border">
                <div>
                  <span className="text-[10px] text-gray-500 block uppercase font-bold">Min Floor Price</span>
                  <span className="text-base font-bold text-gray-900">₹{minimumPriceVal.toLocaleString()}/{listing.unit || 'unit'}</span>
                </div>
                <div>
                  <span className="text-[10px] text-gray-500 block uppercase font-bold">Expected Price</span>
                  <span className="text-base font-bold text-forest">₹{expectedPriceVal.toLocaleString()}/{listing.unit || 'unit'}</span>
                </div>
              </div>
              <div className="space-y-2 border-t border-gray-100 pt-3 text-gray-700">
                <div className="flex justify-between py-1"><span>Total Listed Qty:</span><span className="font-bold">{totalQty} {listing.unit}</span></div>
                <div className="flex justify-between py-1"><span>Remaining Available:</span><span className="font-bold text-forest">{remainingQty} {listing.unit}</span></div>
                <div className="flex justify-between py-1"><span>Harvest Date:</span><span>{listing.harvest_date || 'N/A'}</span></div>
                <div className="flex justify-between py-1"><span>Farmer:</span><span>{listing.farmer_name || 'Farmer'}</span></div>
              </div>
            </div>
          </div>
        </div>

        <div className="lg:col-span-7 space-y-5">
          <div className="bg-gradient-to-r from-forest to-forest-light text-white p-5 rounded-2xl shadow-md flex items-center justify-between">
            <div>
              <span className="text-[11px] text-harvest font-bold uppercase flex items-center gap-1.5">
                <Gavel className="w-4 h-4 text-harvest" /> Highest Active Bid
              </span>
              <div className="text-3xl font-black mt-1">
                {highestBidValue > 0 ? `₹${highestBidValue.toLocaleString()} / ${listing.unit}` : 'No bids yet'}
              </div>
            </div>
            <span className="text-xs font-bold px-3 py-1 rounded-full bg-forest-900 text-harvest">{bids.length} Total Bids</span>
          </div>

          {compareInsight && isOwner && (
            <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-xs flex items-start gap-2">
              <Sparkles className="w-4 h-4 shrink-0 mt-0.5 text-amber-700" />
              <div>
                <strong>AI Bid Advisory (No Auto-Accept):</strong> {compareInsight.advisory_reason}
              </div>
            </div>
          )}

          {/* Instant Direct Buy Now via Cashfree */}
          {isBuyer && isAuctionOpen && !isOwner && remainingQty > 0 && (
            <div className="bg-gradient-to-r from-harvest/20 via-forest-50 to-emerald-50 p-5 rounded-2xl border-2 border-harvest shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <div className="flex items-center gap-1.5 text-xs font-black text-forest uppercase tracking-wider mb-1">
                  <CreditCard className="w-4 h-4 text-harvest-dark" />
                  Instant Direct Crop Purchase
                </div>
                <h3 className="text-base font-black text-gray-900">
                  Buy directly at ₹{Number(listing.expected_price || listing.minimum_price).toLocaleString()} / {listing.unit}
                </h3>
                <p className="text-xs text-gray-600 mt-0.5">
                  Skip auction bidding and purchase available stock instantly with Cashfree Checkout.
                </p>
              </div>

              <button
                type="button"
                onClick={() => setBuyModalOpen(true)}
                className="px-5 py-2.5 rounded-xl bg-forest hover:bg-forest-light text-white font-black text-xs shadow-md transition-all flex items-center gap-2 whitespace-nowrap self-start sm:self-auto"
              >
                <ShoppingBag className="w-4 h-4 text-harvest" />
                <span>Buy Now via Cashfree</span>
              </button>
            </div>
          )}

          {isBuyer && isAuctionOpen && !isOwner && remainingQty > 0 && (
            <form onSubmit={handlePlaceBid} className="bg-white p-5 rounded-2xl border-2 border-forest shadow-sm space-y-3 text-xs">
              <h3 className="text-sm font-bold text-gray-900 flex items-center gap-1.5"><Gavel className="w-4 h-4 text-forest" /> {t('bidding.place_bid')}</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="font-bold text-gray-700">Bid Offer (₹/{listing.unit})</label>
                    <VoiceFieldButton label="Bid" onTranscript={(val) => setBidAmount(val.replace(/[^\d.]/g, ''))} />
                  </div>
                  <input type="number" step="10" required value={bidAmount} onChange={(e) => setBidAmount(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300 font-bold text-forest" />
                </div>
                <div>
                  <label className="font-bold text-gray-700 block mb-1">
                    Quantity ({listing.unit}) {listing.allow_partial_sales ? `(Max ${remainingQty})` : '(Full Lot)'}
                  </label>
                  <input
                    type="number"
                    step="0.5"
                    min="0.5"
                    max={remainingQty}
                    disabled={!listing.allow_partial_sales}
                    value={requestedQty}
                    onChange={(e) => setRequestedQty(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-gray-300 disabled:bg-gray-100"
                  />
                </div>
                <div>
                  <label className="font-bold text-gray-700 block mb-1">Proposed Pickup Date</label>
                  <input type="date" value={pickupDate} onChange={(e) => setPickupDate(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300" />
                </div>
                <div>
                  <label className="font-bold text-gray-700 block mb-1">Transport Arrangement</label>
                  <select value={transportArrangement} onChange={(e) => setTransportArrangement(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white">
                    <option value="Buyer Arranged">Buyer Arranged</option>
                    <option value="Platform Logistics">Platform Logistics</option>
                    <option value="Farmer Assisted">Farmer Assisted</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="font-bold text-gray-700 block mb-1">Delivery Requirements</label>
                <input type="text" value={deliveryReq} onChange={(e) => setDeliveryReq(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300" />
              </div>
              <button type="submit" disabled={submittingBid} className="w-full py-2.5 rounded-xl bg-forest text-white font-bold hover:bg-forest-light disabled:opacity-50">
                {submittingBid ? 'Submitting...' : 'Submit Competitive Bid'}
              </button>
            </form>
          )}

          <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
            <div className="p-4 border-b border-earth-border flex justify-between items-center">
              <h3 className="text-sm font-bold text-gray-900 flex items-center gap-1.5"><TrendingUp className="w-4 h-4 text-forest" /> Live Competitive Bids</h3>
              <span className="text-xs text-gray-500">{bids.length} offers</span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
                  <tr>
                    <th className="py-2.5 px-4 font-bold">Buyer & Verification</th>
                    <th className="py-2.5 px-4 font-bold">Rate & Qty</th>
                    <th className="py-2.5 px-4 font-bold">Pickup / Transport</th>
                    <th className="py-2.5 px-4 font-bold">Status</th>
                    {isOwner && isAuctionOpen && <th className="py-2.5 px-4 font-bold text-right">Actions</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {bids.length === 0 ? (
                    <tr><td colSpan="5" className="py-8 text-center text-gray-500 italic">{t('bidding.no_bids_yet')}</td></tr>
                  ) : (
                    bids.map((b) => (
                      <tr key={b.id} className={b.is_highest_bid && b.status === 'ACTIVE' ? 'bg-amber-50/40' : ''}>
                        <td className="py-3 px-4">
                          <div className="font-bold text-gray-900">
                            {b.is_highest_bid && b.status === 'ACTIVE' && <span className="mr-1">👑</span>}
                            {b.buyer_business || b.buyer_name}
                          </div>
                          <span className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-bold ${b.buyer_verification_status === 'VERIFIED' ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'}`}>
                            <ShieldCheck className="w-3 h-3" /> {b.buyer_verification_status || 'PENDING'}
                          </span>
                        </td>
                        <td className="py-3 px-4">
                          <div className="font-black text-forest">₹{Number(b.bid_amount ?? 0).toLocaleString()}/{listing.unit}</div>
                          <div className="text-[11px] text-gray-600">{b.requested_quantity ?? 0} {listing.unit} (₹{Number(b.total_bid_amount ?? 0).toLocaleString()})</div>
                        </td>
                        <td className="py-3 px-4 text-[11px] text-gray-600">
                          <div className="flex items-center gap-1"><Calendar className="w-3 h-3" /> {b.pickup_date || 'TBD'}</div>
                          <div className="flex items-center gap-1"><Truck className="w-3 h-3" /> {b.transport_arrangement}</div>
                        </td>
                        <td className="py-3 px-4">
                          <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${b.status === 'ACCEPTED' ? 'bg-green-100 text-green-800' : b.status === 'REJECTED' ? 'bg-red-100 text-red-800' : 'bg-emerald-100 text-emerald-800'}`}>
                            {b.status}
                          </span>
                        </td>
                        {isOwner && isAuctionOpen && (
                          <td className="py-3 px-4 text-right space-x-1">
                            {b.status === 'ACTIVE' && (
                              <>
                                <button
                                  onClick={() => {
                                    setSelectedBidToAccept(b);
                                    setPartialQtyAccept(String(Math.min(b.requested_quantity, remainingQty)));
                                  }}
                                  className="px-2.5 py-1 rounded-lg bg-forest text-white font-bold text-[11px] hover:bg-forest-light"
                                >
                                  Accept
                                </button>
                                <button
                                  onClick={() => handleRejectBid(b)}
                                  className="px-2 py-1 rounded-lg border border-red-200 bg-red-50 text-red-700 font-bold text-[11px]"
                                >
                                  Reject
                                </button>
                              </>
                            )}
                          </td>
                        )}
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      {/* Accept Modal */}
      {selectedBidToAccept && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-2xl border border-earth-border text-xs">
            <h3 className="text-base font-bold text-gray-900">Confirm Bid Acceptance & Order Creation</h3>
            <div className="p-3.5 rounded-xl bg-forest-50 border border-forest-100 space-y-1.5">
              <div><strong>Buyer:</strong> {selectedBidToAccept.buyer_business || selectedBidToAccept.buyer_name}</div>
              <div><strong>Agreed Rate:</strong> ₹{Number(selectedBidToAccept.bid_amount ?? 0).toLocaleString()} / {listing.unit}</div>
              <div><strong>Pickup / Transport:</strong> {selectedBidToAccept.pickup_date || 'Flexible'} · {selectedBidToAccept.transport_arrangement || 'Buyer Arranged'}</div>
            </div>
            {listing.allow_partial_sales && (
              <div>
                <label className="font-bold text-gray-700 block mb-1">Accept Quantity ({listing.unit})</label>
                <input type="number" step="0.5" min="0.5" max={Math.min(selectedBidToAccept.requested_quantity, remainingQty)} value={partialQtyAccept} onChange={(e) => setPartialQtyAccept(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300" />
              </div>
            )}
            <div>
              <label className="font-bold text-gray-700 block mb-1">Notes</label>
              <input type="text" value={acceptNotes} onChange={(e) => setAcceptNotes(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300" />
            </div>
            <div className="flex gap-2 justify-end">
              <button onClick={() => setSelectedBidToAccept(null)} className="px-4 py-2 rounded-xl border border-gray-300">Cancel</button>
              <button onClick={handleAcceptBid} disabled={accepting} className="px-4 py-2 rounded-xl bg-forest text-white font-bold">
                {accepting ? 'Confirming...' : 'Confirm & Create Order'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Order Confirmation Modal */}
      {tradeReceipt && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-2xl border border-earth-border text-xs">
            <h3 className="text-base font-bold text-green-800 flex items-center gap-2"><CheckCircle2 className="w-5 h-5" /> Order Generated!</h3>
            <div className="p-3 rounded-xl bg-gray-50 border space-y-1">
              <div><strong>Order Number:</strong> {tradeReceipt.order_number || tradeReceipt.receipt_number}</div>
              <div><strong>Buyer Confirmation:</strong> {tradeReceipt.order_confirmation_status}</div>
              <div><strong>Payment Status:</strong> {tradeReceipt.payment_status} ({tradeReceipt.is_demo_payment ? 'DEMO' : 'Verified'})</div>
              <div><strong>Delivery Status:</strong> {tradeReceipt.delivery_status}</div>
            </div>
            <Link to="/farmer/transactions" className="block w-full text-center py-2.5 rounded-xl bg-forest text-white font-bold">
              Manage Orders & Pickup
            </Link>
          </div>
        </div>
      )}
      {/* Cashfree Direct Crop Checkout Modal */}
      {buyModalOpen && listing && (
        <CropBuyNowModal
          listing={listing}
          isOpen={buyModalOpen}
          onClose={() => setBuyModalOpen(false)}
          onSuccess={() => {
            fetchListingAndBids();
          }}
        />
      )}
    </div>
  );
};

export default ListingDetail;
