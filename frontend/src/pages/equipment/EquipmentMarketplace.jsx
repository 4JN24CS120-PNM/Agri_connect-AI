import React, { useState, useEffect, useMemo } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import api from '../../services/api';
import { paymentService } from '../../services/paymentService';
import invoiceService from '../../services/invoiceService';
import {
  equipmentService,
  EQUIPMENT_CATEGORIES
} from '../../services/equipmentService';
import EquipmentFormModal from '../../components/equipment/EquipmentFormModal';
import {
  Wrench,
  Search,
  Star,
  Award,
  CheckCircle2,
  AlertCircle,
  Sparkles,
  Plus,
  MapPin,
  Calendar,
  ShieldCheck,
  UserCheck,
  Info,
  Clock,
  X,
  ArrowRight,
  CreditCard,
  Download
} from 'lucide-react';

const EquipmentMarketplace = () => {
  const { user, isAuthenticated, isFarmer, isEquipmentOwner, isAdmin } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();
  const { id: routeEquipmentId } = useParams();

  const [products, setProducts] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [searchQuery, setSearchQuery] = useState('');
  const [locationFilter, setLocationFilter] = useState('');
  const [modeFilter, setModeFilter] = useState('ALL'); // ALL, RENT, SALE
  const [maxPriceFilter, setMaxPriceFilter] = useState('');
  const [loading, setLoading] = useState(true);

  // Store vs My Bookings tab
  const [activeView, setActiveView] = useState('store'); // store | bookings
  const [myBookings, setMyBookings] = useState([]);
  const [bookingsLoading, setBookingsLoading] = useState(false);

  // Add Equipment Modal / Role Prompt Modal
  const [addFormOpen, setAddFormOpen] = useState(false);
  const [ownerPromptOpen, setOwnerPromptOpen] = useState(false);

  // Details & Request Modals
  const [detailProduct, setDetailProduct] = useState(null);
  const [requestModalProduct, setRequestModalProduct] = useState(null);
  const [requestActionType, setRequestActionType] = useState('RENTAL'); // RENTAL | PURCHASE

  // Rental fields
  const [startDate, setStartDate] = useState(() => new Date().toISOString().split('T')[0]);
  const [endDate, setEndDate] = useState(() => new Date().toISOString().split('T')[0]);
  const [durationUnit, setDurationUnit] = useState('DAY');
  const [durationHours, setDurationHours] = useState(8);

  // Purchase fields
  const [orderQuantity, setOrderQuantity] = useState(1);
  const [pointsToRedeem, setPointsToRedeem] = useState(0);

  // Shared booking fields
  const [shippingAddress, setShippingAddress] = useState(user?.location || '');
  const [buyerNotes, setBuyerNotes] = useState('');
  const [farmerRewardsBalance, setFarmerRewardsBalance] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [cashfreePaying, setCashfreePaying] = useState(false);
  const [buyPreview, setBuyPreview] = useState(null);
  const [gatewayStatus, setGatewayStatus] = useState(null);
  const [bookingSuccess, setBookingSuccess] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');
  const [actionMsg, setActionMsg] = useState('');

  const categories = ['All', ...EQUIPMENT_CATEGORIES];

  useEffect(() => {
    paymentService.getGatewayStatus().then(setGatewayStatus).catch(() => {});
  }, []);

  useEffect(() => {
    fetchProducts();
    if (isFarmer) {
      fetchFarmerRewards();
    }
    if (isAuthenticated) {
      fetchMyBookings();
    }
  }, [selectedCategory, modeFilter]);

  useEffect(() => {
    if (user?.location && !shippingAddress) {
      setShippingAddress(user.location);
    }
  }, [user]);

  useEffect(() => {
    if (routeEquipmentId) {
      equipmentService
        .getEquipmentDetail(routeEquipmentId)
        .then((data) => setDetailProduct(data))
        .catch(() => {});
    }
  }, [routeEquipmentId]);

  const fetchProducts = async () => {
    setLoading(true);
    try {
      const params = {
        category: selectedCategory !== 'All' ? selectedCategory : undefined,
        search: searchQuery.trim() || undefined,
        location: locationFilter.trim() || undefined,
        listing_mode: modeFilter !== 'ALL' ? modeFilter : undefined,
        max_price: maxPriceFilter ? parseFloat(maxPriceFilter) : undefined
      };
      const data = await equipmentService.listEquipment(params);
      setProducts(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const fetchFarmerRewards = async () => {
    try {
      const res = await api.get('/rewards/summary');
      setFarmerRewardsBalance(res.data.available_points || 0);
    } catch (err) {
      console.error(err);
    }
  };

  const fetchMyBookings = async () => {
    setBookingsLoading(true);
    try {
      const data = await equipmentService.listMyBookings();
      setMyBookings(data);
    } catch (err) {
      console.error(err);
    } finally {
      setBookingsLoading(false);
    }
  };

  const handleAddEquipmentClick = () => {
    if (isEquipmentOwner || isAdmin) {
      setAddFormOpen(true);
    } else {
      setOwnerPromptOpen(true);
    }
  };

  const handleOpenRequestModal = (product, actionType) => {
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }
    const mode = product.listing_mode || 'BOTH';
    const resolvedType =
      actionType === 'RENTAL' && (mode === 'RENT' || mode === 'BOTH')
        ? 'RENTAL'
        : actionType === 'PURCHASE' && (mode === 'SALE' || mode === 'BOTH')
        ? 'PURCHASE'
        : mode === 'RENT'
        ? 'RENTAL'
        : 'PURCHASE';

    setDetailProduct(null);
    setRequestModalProduct(product);
    setRequestActionType(resolvedType);
    setOrderQuantity(1);
    setDurationUnit(product.daily_rate ? 'DAY' : product.weekly_rate ? 'WEEK' : 'HOUR');
    const today = new Date().toISOString().split('T')[0];
    setStartDate(product.available_from && product.available_from > today ? product.available_from : today);
    setEndDate(product.available_from && product.available_from > today ? product.available_from : today);
    const maxRedeem = isFarmer ? Math.min(product.reward_points_accepted || 0, farmerRewardsBalance) : 0;
    setPointsToRedeem(maxRedeem);
    setShippingAddress(user?.location || '');
    setBuyerNotes('');
    setErrorMsg('');
    setBookingSuccess(null);
  };

  const rentalEstimate = useMemo(() => {
    if (!requestModalProduct || requestActionType !== 'RENTAL') return null;
    if (!startDate || !endDate || endDate < startDate) {
      return { error: 'Return date must be on or after start date.' };
    }
    const s = new Date(startDate);
    const e = new Date(endDate);
    const days = Math.max(1, Math.round((e - s) / (1000 * 60 * 60 * 24)) + 1);
    const delivery = Number(requestModalProduct.delivery_charge || 0);

    if (durationUnit === 'HOUR' && requestModalProduct.hourly_rate) {
      const hrs = Math.max(1, Number(durationHours || days * 8));
      const base = Number(requestModalProduct.hourly_rate) * hrs;
      return { count: hrs, unitLabel: 'hour(s)', base, delivery, total: base + delivery };
    }
    if (durationUnit === 'WEEK' && requestModalProduct.weekly_rate) {
      const wks = Math.max(1, Math.ceil(days / 7));
      const base = Number(requestModalProduct.weekly_rate) * wks;
      return { count: wks, unitLabel: 'week(s)', base, delivery, total: base + delivery };
    }
    if (requestModalProduct.daily_rate) {
      const base = Number(requestModalProduct.daily_rate) * days;
      return { count: days, unitLabel: 'day(s)', base, delivery, total: base + delivery };
    }
    return { error: 'Select an available rate tier for this equipment.' };
  }, [requestModalProduct, requestActionType, startDate, endDate, durationUnit, durationHours]);

  useEffect(() => {
    if (requestModalProduct && requestActionType === 'PURCHASE') {
      paymentService
        .previewEquipmentPurchase(requestModalProduct.id, orderQuantity, isFarmer ? pointsToRedeem : 0)
        .then((data) => setBuyPreview(data))
        .catch((err) => {
          setBuyPreview(null);
          if (err.response?.data?.detail) {
            setErrorMsg(err.response.data.detail);
          }
        });
    } else {
      setBuyPreview(null);
    }
  }, [requestModalProduct, requestActionType, orderQuantity, pointsToRedeem, isFarmer]);

  const handlePayNowWithCashfree = async () => {
    if (!requestModalProduct) return;
    setErrorMsg('');
    if (!shippingAddress.trim() || shippingAddress.trim().length < 5) {
      setErrorMsg('Please enter a valid delivery or farm pickup address (at least 5 characters).');
      return;
    }
    setCashfreePaying(true);
    try {
      const session = await paymentService.initiateEquipmentBuyNow(requestModalProduct.id, {
        quantity: parseInt(orderQuantity, 10),
        points_to_redeem: isFarmer ? parseInt(pointsToRedeem, 10) || 0 : 0,
        shipping_address: shippingAddress.trim(),
        notes: buyerNotes.trim() || undefined
      });
      const sdkResult = await paymentService.openCashfreeCheckout({
        paymentSessionId: session.payment_session_id,
        checkoutMode: session.checkout_mode,
        returnUrl: session.return_url
      });
      if (sdkResult?.error) {
        setErrorMsg(sdkResult.error.message || 'Cashfree Checkout failed or was closed.');
      }
      const verified = await paymentService.verifyOrderPayment(session.cashfree_order_id);
      setActionMsg(
        verified.payment_status === 'PAID'
          ? `Cashfree payment ₹${verified.total_amount?.toLocaleString()} verified & confirmed (Order ${verified.cashfree_order_id})!`
          : `Payment status: ${verified.payment_status}${verified.failure_reason ? ` — ${verified.failure_reason}` : ''}.`
      );
      await fetchProducts();
      await fetchMyBookings();
      if (isFarmer) fetchFarmerRewards();
      if (verified.payment_status === 'PAID') {
        setRequestModalProduct(null);
        setActiveView('bookings');
      }
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to initiate Cashfree Checkout.');
    } finally {
      setCashfreePaying(false);
    }
  };

  const handleRetryCashfreePayment = async (order) => {
    setErrorMsg('');
    setActionMsg('');
    try {
      const session = await paymentService.retryEquipmentPayment(order.id);
      const sdkResult = await paymentService.openCashfreeCheckout({
        paymentSessionId: session.payment_session_id,
        checkoutMode: session.checkout_mode,
        returnUrl: session.return_url
      });
      if (sdkResult?.error) {
        setErrorMsg(sdkResult.error.message || 'Checkout closed before payment completion.');
      }
      const verified = await paymentService.verifyOrderPayment(session.cashfree_order_id);
      setActionMsg(`Updated order #${order.id} payment status: ${verified.payment_status}`);
      await fetchProducts();
      await fetchMyBookings();
    } catch (err) {
      setActionMsg('');
      alert(err.response?.data?.detail || 'Could not retry Cashfree payment.');
    }
  };

  const handleSubmitRequest = async (e) => {
    e.preventDefault();
    if (!requestModalProduct) return;
    setErrorMsg('');
    if (!shippingAddress.trim() || shippingAddress.trim().length < 5) {
      setErrorMsg('Please enter a valid delivery or farm pickup address (at least 5 characters).');
      return;
    }

    setSubmitting(true);
    try {
      let res;
      if (requestActionType === 'RENTAL') {
        if (rentalEstimate?.error) {
          setErrorMsg(rentalEstimate.error);
          setSubmitting(false);
          return;
        }
        res = await equipmentService.submitRentalRequest(requestModalProduct.id, {
          start_date: startDate,
          end_date: endDate,
          duration_unit: durationUnit,
          duration_count: durationUnit === 'HOUR' ? parseInt(durationHours || 8, 10) : undefined,
          shipping_address: shippingAddress.trim(),
          notes: buyerNotes.trim() || undefined
        });
      } else {
        res = await equipmentService.submitPurchaseRequest(requestModalProduct.id, {
          quantity: parseInt(orderQuantity, 10),
          points_to_redeem: isFarmer ? parseInt(pointsToRedeem, 10) || 0 : 0,
          shipping_address: shippingAddress.trim(),
          notes: buyerNotes.trim() || undefined
        });
        if (isFarmer) fetchFarmerRewards();
      }
      setBookingSuccess(res);
      await fetchMyBookings();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to submit equipment request.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleBookingLifecycleAction = async (fn, msg) => {
    setActionMsg('');
    try {
      await fn();
      setActionMsg(msg);
      await fetchMyBookings();
      await fetchProducts();
    } catch (err) {
      alert(err.response?.data?.detail || 'Action could not be completed.');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header (Preserved Design + "Add Your Equipment" Button) */}
      <div className="bg-gradient-to-r from-forest to-forest-light text-white p-6 sm:p-8 rounded-2xl shadow-lg relative overflow-hidden">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 relative z-10">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-forest-900 text-harvest text-xs font-bold mb-3">
              <Sparkles className="w-3.5 h-3.5" />
              Owner-Managed Agricultural Equipment & Inputs
            </div>
            <h1 className="text-2xl sm:text-3xl font-black tracking-tight">
              {t('equipment.title')}
            </h1>
            <p className="text-xs sm:text-sm text-gray-200 mt-1 leading-relaxed">
              {t('equipment.subtitle')}. Rent farm machinery by hour/day/week or buy equipment directly from verified owners.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {(isEquipmentOwner || isAdmin) && (
              <Link
                to="/equipment/owner"
                className="px-4 py-2.5 rounded-xl bg-forest-900/90 hover:bg-forest-900 text-white text-xs font-bold border border-forest-light inline-flex items-center gap-1.5 shadow-sm"
              >
                <span>Owner Dashboard</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            )}
            <button
              type="button"
              onClick={handleAddEquipmentClick}
              className="px-4 py-2.5 rounded-xl bg-harvest hover:bg-harvest-light text-forest text-xs font-black shadow-md inline-flex items-center gap-1.5 transition-all"
            >
              <Plus className="w-4 h-4" />
              <span>Add Your Equipment</span>
            </button>
          </div>
        </div>
      </div>

      {/* Farmer Available Reward Points Balance Banner */}
      {isFarmer && (
        <div className="p-4 rounded-xl bg-yellow-50 border border-yellow-200 flex items-center justify-between text-xs">
          <div className="flex items-center gap-2">
            <Award className="w-5 h-5 text-harvest-dark" />
            <span className="font-bold text-gray-900">
              Your Available Loyalty Balance:{' '}
              <span className="text-forest text-sm">{farmerRewardsBalance} Points</span>
            </span>
            <span className="text-gray-500 hidden sm:inline">(1 Point = ₹1 discount on eligible purchase requests)</span>
          </div>
          <Link to="/farmer/rewards" className="text-forest font-bold hover:underline">
            View Ledger →
          </Link>
        </div>
      )}

      {/* View Switcher (Browse Store vs My Requests & Bookings) */}
      {isAuthenticated && (
        <div className="flex gap-2 text-xs">
          <button
            type="button"
            onClick={() => setActiveView('store')}
            className={`px-4 py-2 rounded-xl font-bold transition-all ${
              activeView === 'store' ? 'bg-forest text-white shadow-xs' : 'bg-white text-gray-700 border border-earth-border hover:bg-gray-50'
            }`}
          >
            Browse Equipment Store ({products.length})
          </button>
          <button
            type="button"
            onClick={() => {
              setActiveView('bookings');
              fetchMyBookings();
            }}
            className={`px-4 py-2 rounded-xl font-bold transition-all ${
              activeView === 'bookings' ? 'bg-forest text-white shadow-xs' : 'bg-white text-gray-700 border border-earth-border hover:bg-gray-50'
            }`}
          >
            My Equipment Bookings & Orders ({myBookings.length})
          </button>
        </div>
      )}

      {actionMsg && (
        <div className="p-3 rounded-xl bg-green-50 border border-green-200 text-green-800 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          <span>{actionMsg}</span>
        </div>
      )}

      {activeView === 'bookings' && isAuthenticated ? (
        <div className="bg-white rounded-2xl border border-earth-border p-5 shadow-sm space-y-4">
          <h2 className="text-sm font-bold text-gray-900">My Rental & Purchase Requests</h2>
          {bookingsLoading ? (
            <p className="text-xs text-gray-500 py-8 text-center">Loading your requests...</p>
          ) : myBookings.length === 0 ? (
            <div className="text-center py-10 space-y-2 text-xs text-gray-500">
              <p>You have not submitted any equipment rental or purchase requests yet.</p>
              <button
                type="button"
                onClick={() => setActiveView('store')}
                className="px-4 py-2 rounded-xl bg-forest text-white font-bold"
              >
                Explore Equipment Store
              </button>
            </div>
          ) : (
            <div className="space-y-3">
              {myBookings.map((b) => (
                <div key={b.id} className="p-4 rounded-xl border border-gray-200 bg-gray-50/70 flex flex-col md:flex-row md:items-center justify-between gap-3 text-xs">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold text-sm text-gray-900">{b.product_name}</span>
                      <span className="px-2 py-0.5 rounded bg-forest-100 text-forest text-[10px] font-bold">
                        {b.order_type}
                      </span>
                      <span className="px-2 py-0.5 rounded bg-gray-200 text-gray-800 text-[10px] font-bold">
                        {b.booking_status}
                      </span>
                    </div>
                    {b.owner_business && (
                      <p className="text-gray-600">Owner: <strong>{b.owner_business}</strong></p>
                    )}
                    {b.order_type === 'RENTAL' ? (
                      <p className="text-gray-700">
                        Rental Window: <strong>{b.start_date}</strong> to <strong>{b.end_date}</strong> ({b.duration_count} {b.duration_unit}) · Total: <strong>₹{b.total_price?.toLocaleString()}</strong>
                      </p>
                    ) : (
                      <p className="text-gray-700">
                        Quantity: <strong>{b.quantity}</strong> · Net Payable: <strong>₹{b.cash_amount?.toLocaleString()}</strong>
                        {b.reward_points_used > 0 ? ` (${b.reward_points_used} points redeemed)` : ''}
                      </p>
                    )}
                    <p className="text-[11px] text-gray-500">
                      Payment: <strong>{b.payment_status}</strong>
                      {b.cashfree_order_id ? ` · CF Ref: ${b.cashfree_order_id}` : ''}
                      {b.settlement_status && b.settlement_status !== 'NOT_APPLICABLE' ? ` · Settlement: ${b.settlement_status}` : ''}
                      {' · '}Delivery: {b.shipping_address}
                    </p>
                    {b.rejection_reason && (
                      <p className="text-[11px] text-red-600 font-semibold">Note: {b.rejection_reason}</p>
                    )}
                  </div>

                  <div className="flex flex-wrap gap-2">
                    {(b.invoice_id || (b.payment_status === 'PAID' && !b.is_demo_payment)) && (
                      <button
                        type="button"
                        onClick={async () => {
                          try {
                            if (b.invoice_id) {
                              await invoiceService.downloadPdfBlob(b.invoice_id, `${b.invoice_number || `EQ-${b.id}`}.pdf`);
                            } else {
                              await invoiceService.downloadByEquipmentOrder(b.id);
                            }
                          } catch (err) {
                            setActionError(err.response?.data?.detail || 'Verified equipment invoice unavailable yet.');
                          }
                        }}
                        className="px-3.5 py-2 rounded-xl bg-forest text-white font-bold hover:bg-forest-light inline-flex items-center gap-1"
                      >
                        <Download className="w-3.5 h-3.5" /> Download Invoice (PDF)
                      </button>
                    )}
                    {b.order_type === 'PURCHASE' &&
                      b.payment_status !== 'PAID' &&
                      ['PAYMENT_PENDING', 'PAYMENT_FAILED', 'REQUESTED', 'APPROVED'].includes(b.booking_status) && (
                        <button
                          type="button"
                          onClick={() => handleRetryCashfreePayment(b)}
                          className="px-3.5 py-2 rounded-xl bg-emerald-700 text-white font-bold hover:bg-emerald-800 inline-flex items-center gap-1"
                        >
                          <CreditCard className="w-3.5 h-3.5" /> Pay / Retry with Cashfree
                        </button>
                      )}
                    {b.booking_status === 'APPROVED' && (
                      <button
                        type="button"
                        onClick={() =>
                          handleBookingLifecycleAction(
                            () => equipmentService.confirmBooking(b.id, 'Confirmed by requester'),
                            `Booking #${b.id} confirmed! Wait for owner handover.`
                          )
                        }
                        className="px-3.5 py-2 rounded-xl bg-forest text-white font-bold hover:bg-forest-light inline-flex items-center gap-1"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" /> Confirm Booking
                      </button>
                    )}
                    {['REQUESTED', 'APPROVED', 'CONFIRMED'].includes(b.booking_status) && (
                      <button
                        type="button"
                        onClick={() =>
                          handleBookingLifecycleAction(
                            () => equipmentService.cancelBooking(b.id, 'Cancelled by requester'),
                            `Booking #${b.id} cancelled cleanly.`
                          )
                        }
                        className="px-3 py-2 rounded-xl bg-white border border-red-200 text-red-700 font-bold hover:bg-red-50"
                      >
                        Cancel Request
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      ) : (
        <>
          {/* Search, Location, Mode, Price & Category Filters */}
          <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm space-y-3">
            <div className="grid grid-cols-1 md:grid-cols-12 gap-2.5 text-xs">
              <div className="relative md:col-span-5">
                <Search className="w-4 h-4 absolute left-3.5 top-2.5 text-gray-400" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && fetchProducts()}
                  placeholder="Search tractors, harvesters, sprayers, brand, model..."
                  className="w-full pl-9 pr-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
                />
              </div>

              <div className="relative md:col-span-3">
                <MapPin className="w-4 h-4 absolute left-3 top-2.5 text-gray-400" />
                <input
                  type="text"
                  value={locationFilter}
                  onChange={(e) => setLocationFilter(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && fetchProducts()}
                  placeholder="Location / district"
                  className="w-full pl-8 pr-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
                />
              </div>

              <div className="md:col-span-2">
                <select
                  value={modeFilter}
                  onChange={(e) => setModeFilter(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white focus:outline-none focus:ring-1 focus:ring-forest"
                >
                  <option value="ALL">Rent & Buy</option>
                  <option value="RENT">Rent Only</option>
                  <option value="SALE">Buy Only</option>
                </select>
              </div>

              <div className="md:col-span-2 flex gap-1.5">
                <input
                  type="number"
                  min="0"
                  value={maxPriceFilter}
                  onChange={(e) => setMaxPriceFilter(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && fetchProducts()}
                  placeholder="Max ₹"
                  className="w-full px-2.5 py-2 rounded-xl border border-gray-300"
                />
                <button
                  type="button"
                  onClick={fetchProducts}
                  className="px-3.5 py-2 bg-forest text-white rounded-xl font-bold hover:bg-forest-light"
                >
                  Go
                </button>
              </div>
            </div>

            <div className="flex gap-1.5 overflow-x-auto pb-1 text-xs">
              {categories.map((cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setSelectedCategory(cat)}
                  className={`px-3 py-1.5 rounded-xl whitespace-nowrap transition-all ${
                    selectedCategory === cat
                      ? 'bg-forest text-white font-bold shadow-sm'
                      : 'bg-earth-subtle text-gray-700 hover:bg-gray-200'
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
          </div>

          {/* Products Grid / Empty State */}
          {loading ? (
            <div className="flex justify-center items-center py-16 text-gray-500 text-sm">
              Loading equipment listings...
            </div>
          ) : products.length === 0 ? (
            <div className="bg-white p-10 rounded-2xl text-center border border-earth-border space-y-3">
              <Wrench className="w-10 h-10 text-forest mx-auto opacity-65" />
              <h3 className="text-base font-bold text-gray-900">
                No Real Equipment Listings Available Yet
              </h3>
              <p className="text-xs text-gray-500 max-w-md mx-auto">
                There are currently no owner-published equipment items matching your filters. Equipment Owners can list real machinery for rent or sale right now.
              </p>
              <button
                type="button"
                onClick={handleAddEquipmentClick}
                className="px-5 py-2.5 rounded-xl bg-forest text-white text-xs font-bold hover:bg-forest-light inline-flex items-center gap-1.5"
              >
                <Plus className="w-4 h-4" /> Add Your Equipment
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
              {products.map((p) => {
                const mode = p.listing_mode || 'BOTH';
                const canRent = mode === 'RENT' || mode === 'BOTH';
                const canSale = mode === 'SALE' || mode === 'BOTH';
                const salePrice = p.selling_price != null ? p.selling_price : p.price;
                const discountedSale = Math.round(salePrice * (1 - (p.discount_percentage || 0) / 100));

                return (
                  <div
                    key={p.id}
                    className="bg-white rounded-2xl border border-earth-border shadow-sm hover:shadow-md transition-all overflow-hidden flex flex-col justify-between group"
                  >
                    <div>
                      <div
                        className="h-44 bg-gray-100 relative overflow-hidden cursor-pointer"
                        onClick={() => setDetailProduct(p)}
                      >
                        {p.image_url ? (
                          <img
                            src={p.image_url}
                            alt={p.name}
                            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                          />
                        ) : (
                          <div className="w-full h-full flex flex-col items-center justify-center text-gray-400 text-xs gap-1">
                            <Wrench className="w-8 h-8 opacity-60" />
                            <span>{p.category}</span>
                          </div>
                        )}
                        <div className="absolute top-2.5 left-2.5 px-2.5 py-0.5 rounded-lg bg-forest/90 text-white text-[10px] font-bold shadow">
                          {mode === 'BOTH' ? 'Rent & Sale' : mode === 'RENT' ? 'For Rent' : 'For Sale'}
                        </div>
                        <div
                          className={`absolute top-2.5 right-2.5 px-2 py-0.5 rounded-lg text-[10px] font-bold ${
                            p.availability_status === 'AVAILABLE'
                              ? 'bg-emerald-600 text-white'
                              : 'bg-amber-500 text-white'
                          }`}
                        >
                          {p.availability_status || 'AVAILABLE'}
                        </div>
                      </div>

                      <div className="p-4 space-y-2 text-xs">
                        <div className="flex justify-between items-center">
                          <span className="text-[10px] uppercase font-bold text-gray-400">{p.category}</span>
                          {p.condition && (
                            <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-earth-subtle text-gray-700">
                              {p.condition}
                            </span>
                          )}
                        </div>
                        <h3
                          onClick={() => setDetailProduct(p)}
                          className="text-sm font-bold text-gray-900 group-hover:text-forest transition-colors leading-snug cursor-pointer"
                        >
                          {p.name}
                        </h3>
                        {(p.brand || p.model_name || p.manufacturing_year) && (
                          <p className="text-[11px] font-semibold text-gray-600">
                            {[p.brand, p.model_name, p.manufacturing_year].filter(Boolean).join(' · ')}
                          </p>
                        )}
                        <p className="text-[11px] text-gray-600 line-clamp-2 leading-relaxed">
                          {p.description || 'Owner-listed agricultural equipment ready for direct booking.'}
                        </p>

                        <div className="flex items-center justify-between text-[11px] text-gray-500 pt-1">
                          <span className="flex items-center gap-1 truncate">
                            <MapPin className="w-3.5 h-3.5 text-forest flex-shrink-0" />
                            <span className="truncate">{p.location || 'India'}</span>
                          </span>
                          <span className="flex items-center gap-1 text-amber-500">
                            <Star className="w-3.5 h-3.5 fill-current" />
                            <span className="font-bold text-gray-800">{p.rating}</span>
                          </span>
                        </div>

                        {p.owner && (
                          <div className="p-2 rounded-lg bg-gray-50 border border-gray-100 flex items-center justify-between text-[11px]">
                            <span className="text-gray-700 font-semibold truncate">
                              Owner: {p.owner.business_name || p.owner.name}
                            </span>
                            {p.owner.is_verified && (
                              <span className="text-emerald-700 font-bold flex items-center gap-0.5">
                                <ShieldCheck className="w-3.5 h-3.5" /> Verified
                              </span>
                            )}
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="p-4 pt-0 space-y-2.5 text-xs">
                      {/* Rates */}
                      <div className="pt-2 border-t border-gray-100 flex flex-wrap justify-between gap-2 items-end">
                        <div>
                          {canRent && (p.daily_rate || p.hourly_rate || p.weekly_rate) && (
                            <p className="text-forest font-black text-sm">
                              {p.daily_rate
                                ? `₹${p.daily_rate.toLocaleString()}/day`
                                : p.hourly_rate
                                ? `₹${p.hourly_rate.toLocaleString()}/hr`
                                : `₹${p.weekly_rate.toLocaleString()}/wk`}
                            </p>
                          )}
                          {canSale && salePrice > 0 && (
                            <p className="text-gray-900 font-bold text-xs">
                              Buy: ₹{discountedSale.toLocaleString()}
                              {p.discount_percentage > 0 && (
                                <span className="text-[10px] text-gray-400 line-through ml-1">
                                  ₹{salePrice.toLocaleString()}
                                </span>
                              )}
                            </p>
                          )}
                        </div>

                        <button
                          type="button"
                          onClick={() => setDetailProduct(p)}
                          className="text-[11px] font-bold text-forest hover:underline inline-flex items-center gap-1"
                        >
                          <Info className="w-3.5 h-3.5" /> Details
                        </button>
                      </div>

                      {/* Rent / Buy Action Buttons */}
                      <div className="flex gap-2">
                        {canRent && (
                          <button
                            type="button"
                            onClick={() => handleOpenRequestModal(p, 'RENTAL')}
                            className="flex-1 py-2 rounded-xl bg-forest text-white font-bold hover:bg-forest-light transition-all"
                          >
                            Book Rental
                          </button>
                        )}
                        {canSale && (
                          <button
                            type="button"
                            disabled={p.availability_status === 'SOLD' || (p.stock_quantity || 0) <= 0}
                            onClick={() => handleOpenRequestModal(p, 'PURCHASE')}
                            className="flex-1 py-2 rounded-xl bg-harvest text-forest font-extrabold hover:bg-harvest-light transition-all disabled:opacity-50"
                          >
                            {p.availability_status === 'SOLD' || (p.stock_quantity || 0) <= 0 ? 'Sold Out' : t('equipment.buy_now')}
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </>
      )}

      {/* Equipment Detail & Owner Modal */}
      {detailProduct && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4 backdrop-blur-xs overflow-y-auto">
          <div className="bg-white rounded-2xl max-w-2xl w-full max-h-[90vh] overflow-y-auto p-6 shadow-2xl border border-earth-border space-y-4 text-xs">
            <div className="flex justify-between items-start border-b border-gray-100 pb-3">
              <div>
                <span className="text-[10px] font-bold uppercase text-forest">{detailProduct.category}</span>
                <h2 className="text-lg font-black text-gray-900">{detailProduct.name}</h2>
                <p className="text-gray-500">
                  {[detailProduct.brand, detailProduct.model_name, detailProduct.manufacturing_year, detailProduct.condition]
                    .filter(Boolean)
                    .join(' · ')}
                </p>
              </div>
              <button type="button" onClick={() => setDetailProduct(null)} className="text-gray-400 hover:text-gray-700">
                <X className="w-5 h-5" />
              </button>
            </div>

            {detailProduct.photos && detailProduct.photos.length > 0 && (
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                {detailProduct.photos.map((url, idx) => (
                  <img key={idx} src={url} alt={`${detailProduct.name} ${idx + 1}`} className="w-full h-32 object-cover rounded-xl border border-gray-200" />
                ))}
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="p-3.5 rounded-xl bg-gray-50 border border-gray-200 space-y-1.5">
                <p className="font-bold text-gray-900">Pricing & Delivery</p>
                {detailProduct.hourly_rate && <p>Hourly Rent: <strong>₹{detailProduct.hourly_rate.toLocaleString()}</strong></p>}
                {detailProduct.daily_rate && <p>Daily Rent: <strong>₹{detailProduct.daily_rate.toLocaleString()}</strong></p>}
                {detailProduct.weekly_rate && <p>Weekly Rent: <strong>₹{detailProduct.weekly_rate.toLocaleString()}</strong></p>}
                {detailProduct.selling_price && <p>Selling Price: <strong>₹{detailProduct.selling_price.toLocaleString()}</strong></p>}
                <p>Delivery Charge: <strong>₹{Number(detailProduct.delivery_charge || 0).toLocaleString()}</strong></p>
                <p>Availability Window: {detailProduct.available_from || 'Flexible'} → {detailProduct.available_to || 'Open'}</p>
                <p>Service Areas: {detailProduct.service_areas || detailProduct.location}</p>
              </div>

              <div className="p-3.5 rounded-xl bg-forest-50 border border-forest-100 space-y-1.5">
                <p className="font-bold text-forest flex items-center gap-1">
                  <UserCheck className="w-4 h-4" /> Equipment Owner Details
                </p>
                {detailProduct.owner ? (
                  <>
                    <p><strong>{detailProduct.owner.business_name || detailProduct.owner.name}</strong></p>
                    <p>Contact Person: {detailProduct.owner.name}</p>
                    <p>Type: {detailProduct.owner.owner_type}</p>
                    <p>Location: {detailProduct.owner.location}</p>
                    <p>Mobile: {detailProduct.owner.mobile}</p>
                    <span className={`inline-block px-2 py-0.5 rounded font-bold text-[10px] ${detailProduct.owner.is_verified ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-800'}`}>
                      {detailProduct.owner.verification_status}
                    </span>
                  </>
                ) : (
                  <p className="text-gray-500">Registered Equipment Owner</p>
                )}
              </div>
            </div>

            {detailProduct.description && (
              <div>
                <p className="font-bold text-gray-800 mb-1">Description</p>
                <p className="text-gray-600 leading-relaxed">{detailProduct.description}</p>
              </div>
            )}

            {(detailProduct.specifications || detailProduct.specifications_text) && (
              <div>
                <p className="font-bold text-gray-800 mb-1">Technical Specifications</p>
                {detailProduct.specifications ? (
                  <div className="grid grid-cols-2 gap-1.5 bg-gray-50 p-3 rounded-xl border border-gray-200">
                    {Object.entries(detailProduct.specifications).map(([k, v]) => (
                      <div key={k}>
                        <span className="text-gray-500">{k}:</span>{' '}
                        <strong className="text-gray-900">{String(v)}</strong>
                      </div>
                    ))}
                  </div>
                ) : (
                  <pre className="bg-gray-50 p-3 rounded-xl border border-gray-200 whitespace-pre-wrap text-gray-700">
                    {detailProduct.specifications_text}
                  </pre>
                )}
              </div>
            )}

            {detailProduct.booked_ranges && detailProduct.booked_ranges.length > 0 && (
              <div className="p-3 rounded-xl bg-amber-50 border border-amber-200">
                <p className="font-bold text-amber-900 mb-1 flex items-center gap-1">
                  <Calendar className="w-3.5 h-3.5" /> Existing Reserved Rental Dates
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {detailProduct.booked_ranges.map((r, i) => (
                    <span key={i} className="px-2 py-0.5 rounded bg-white border border-amber-300 text-amber-900 font-semibold">
                      {r.start_date} → {r.end_date} ({r.status})
                    </span>
                  ))}
                </div>
              </div>
            )}

            <div className="flex gap-2 pt-2 border-t border-gray-100">
              {(detailProduct.listing_mode === 'RENT' || detailProduct.listing_mode === 'BOTH') && (
                <button
                  type="button"
                  onClick={() => handleOpenRequestModal(detailProduct, 'RENTAL')}
                  className="flex-1 py-2.5 rounded-xl bg-forest text-white font-bold hover:bg-forest-light"
                >
                  Request Rental Booking
                </button>
              )}
              {(detailProduct.listing_mode === 'SALE' || detailProduct.listing_mode === 'BOTH') && (
                <button
                  type="button"
                  onClick={() => handleOpenRequestModal(detailProduct, 'PURCHASE')}
                  className="flex-1 py-2.5 rounded-xl bg-harvest text-forest font-black hover:bg-harvest-light"
                >
                  Request Purchase
                </button>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Rental / Purchase Request Modal */}
      {requestModalProduct && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4 backdrop-blur-xs">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl border border-earth-border space-y-4">
            <div className="flex justify-between items-start">
              <div>
                <span className="text-[10px] text-forest uppercase font-bold">
                  {requestActionType === 'RENTAL' ? 'Equipment Rental Request' : 'Equipment Purchase Request'}
                </span>
                <h3 className="text-base font-bold text-gray-900">{requestModalProduct.name}</h3>
              </div>
              <button type="button" onClick={() => setRequestModalProduct(null)} className="text-gray-400 hover:text-gray-600 text-lg">
                ✕
              </button>
            </div>

            {errorMsg && (
              <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
                <AlertCircle className="w-4 h-4 flex-shrink-0" />
                <span>{errorMsg}</span>
              </div>
            )}

            {bookingSuccess ? (
              <div className="space-y-3 text-center py-4 text-xs">
                <CheckCircle2 className="w-12 h-12 text-green-600 mx-auto" />
                <h4 className="text-sm font-bold text-forest">
                  {requestActionType === 'RENTAL' ? 'Rental Request Submitted!' : 'Purchase Request Submitted!'}
                </h4>
                <p className="text-gray-600">
                  Sent to owner for approval. Status: <strong>{bookingSuccess.booking_status}</strong> · Estimated Payable on Handover: <strong>₹{bookingSuccess.cash_amount?.toLocaleString()}</strong>.
                </p>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      setRequestModalProduct(null);
                      setActiveView('bookings');
                    }}
                    className="flex-1 py-2 bg-forest text-white rounded-xl font-bold"
                  >
                    Track Request Status
                  </button>
                  <button
                    type="button"
                    onClick={() => setRequestModalProduct(null)}
                    className="flex-1 py-2 border border-gray-300 rounded-xl font-semibold"
                  >
                    Close
                  </button>
                </div>
              </div>
            ) : (
              <form onSubmit={handleSubmitRequest} className="space-y-3.5 text-xs">
                {requestActionType === 'RENTAL' ? (
                  <>
                    <div className="grid grid-cols-2 gap-2.5">
                      <div>
                        <label className="block font-bold text-gray-700 mb-1">Start Date *</label>
                        <input
                          type="date"
                          required
                          value={startDate}
                          onChange={(e) => setStartDate(e.target.value)}
                          className="w-full px-3 py-2 rounded-xl border border-gray-300"
                        />
                      </div>
                      <div>
                        <label className="block font-bold text-gray-700 mb-1">Return Date *</label>
                        <input
                          type="date"
                          required
                          value={endDate}
                          onChange={(e) => setEndDate(e.target.value)}
                          className="w-full px-3 py-2 rounded-xl border border-gray-300"
                        />
                      </div>
                    </div>

                    <div className="grid grid-cols-2 gap-2.5">
                      <div>
                        <label className="block font-bold text-gray-700 mb-1">Billing Unit</label>
                        <select
                          value={durationUnit}
                          onChange={(e) => setDurationUnit(e.target.value)}
                          className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white"
                        >
                          {requestModalProduct.daily_rate && <option value="DAY">Daily (₹{requestModalProduct.daily_rate}/day)</option>}
                          {requestModalProduct.weekly_rate && <option value="WEEK">Weekly (₹{requestModalProduct.weekly_rate}/wk)</option>}
                          {requestModalProduct.hourly_rate && <option value="HOUR">Hourly (₹{requestModalProduct.hourly_rate}/hr)</option>}
                        </select>
                      </div>
                      {durationUnit === 'HOUR' && (
                        <div>
                          <label className="block font-bold text-gray-700 mb-1">Total Hours</label>
                          <input
                            type="number"
                            min="1"
                            value={durationHours}
                            onChange={(e) => setDurationHours(e.target.value)}
                            className="w-full px-3 py-2 rounded-xl border border-gray-300"
                          />
                        </div>
                      )}
                    </div>

                    {rentalEstimate && !rentalEstimate.error && (
                      <div className="p-3 rounded-xl bg-forest-50 border border-forest-100 space-y-1">
                        <div className="flex justify-between">
                          <span>Duration:</span>
                          <strong>{rentalEstimate.count} {rentalEstimate.unitLabel}</strong>
                        </div>
                        <div className="flex justify-between">
                          <span>Rental Base:</span>
                          <span>₹{rentalEstimate.base.toLocaleString()}</span>
                        </div>
                        <div className="flex justify-between">
                          <span>Delivery Fee:</span>
                          <span>₹{rentalEstimate.delivery.toLocaleString()}</span>
                        </div>
                        <div className="flex justify-between font-black text-forest border-t border-forest-200 pt-1">
                          <span>Estimated Total:</span>
                          <span>₹{rentalEstimate.total.toLocaleString()}</span>
                        </div>
                      </div>
                    )}
                    {rentalEstimate?.error && (
                      <p className="text-red-600 font-semibold">{rentalEstimate.error}</p>
                    )}
                  </>
                ) : (
                  <>
                    <div className="flex justify-between items-center p-3 bg-gray-50 rounded-xl">
                      <span className="font-semibold text-gray-700">Quantity (Stock: {requestModalProduct.stock_quantity})</span>
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          disabled={orderQuantity <= 1}
                          onClick={() => setOrderQuantity((q) => Math.max(1, q - 1))}
                          className="w-7 h-7 rounded-lg bg-white border border-gray-300 font-bold disabled:opacity-40"
                        >
                          -
                        </button>
                        <span className="font-bold text-sm w-6 text-center">{orderQuantity}</span>
                        <button
                          type="button"
                          disabled={orderQuantity >= (requestModalProduct.stock_quantity || 1)}
                          onClick={() => setOrderQuantity((q) => q + 1)}
                          className="w-7 h-7 rounded-lg bg-white border border-gray-300 font-bold disabled:opacity-40"
                        >
                          +
                        </button>
                      </div>
                    </div>

                    {isFarmer && (requestModalProduct.reward_points_accepted || 0) > 0 && (
                      <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 space-y-2">
                        <div className="flex justify-between items-center font-bold text-amber-900">
                          <span>Redeem Loyalty Points</span>
                          <span>Max {requestModalProduct.reward_points_accepted * orderQuantity} pts</span>
                        </div>
                        <div className="flex items-center gap-2">
                          <input
                            type="range"
                            min="0"
                            max={Math.min(requestModalProduct.reward_points_accepted * orderQuantity, farmerRewardsBalance)}
                            value={pointsToRedeem}
                            onChange={(e) => setPointsToRedeem(parseInt(e.target.value, 10))}
                            className="flex-1 accent-forest"
                          />
                          <span className="font-mono font-bold text-forest w-14 text-right">{pointsToRedeem} pts</span>
                        </div>
                      </div>
                    )}

                    {buyPreview && (
                      <div className="p-3 rounded-xl bg-forest-50 border border-forest-100 space-y-1">
                        <div className="font-bold text-forest-dark mb-1">Complete Price Breakdown</div>
                        <div className="flex justify-between"><span>Unit Price × {buyPreview.quantity}:</span><strong>₹{buyPreview.subtotal.toLocaleString()}</strong></div>
                        <div className="flex justify-between"><span>Delivery Charge:</span><span>₹{buyPreview.delivery_charge.toLocaleString()}</span></div>
                        {buyPreview.platform_charge > 0 && (
                          <div className="flex justify-between"><span>Platform Fee:</span><span>₹{buyPreview.platform_charge.toLocaleString()}</span></div>
                        )}
                        {buyPreview.reward_points_used > 0 && (
                          <div className="flex justify-between text-emerald-700"><span>Loyalty Discount:</span><span>−₹{buyPreview.reward_points_used.toLocaleString()}</span></div>
                        )}
                        <div className="flex justify-between font-black text-forest border-t border-forest-200 pt-1 text-sm">
                          <span>Payable Total ({buyPreview.currency}):</span>
                          <span>₹{buyPreview.payable_amount.toLocaleString()}</span>
                        </div>
                        <p className="text-[10px] text-gray-500">
                          Seller: {buyPreview.seller_name} · Easy Split: {buyPreview.easy_split_enabled ? 'Enabled' : 'Standard Merchant Collection'}
                        </p>
                      </div>
                    )}
                  </>
                )}

                <div>
                  <label className="block font-bold text-gray-700 mb-1">Delivery / Pickup Address *</label>
                  <input
                    type="text"
                    required
                    value={shippingAddress}
                    onChange={(e) => setShippingAddress(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-gray-300"
                    placeholder="Enter farm village, taluk, district"
                  />
                </div>

                <div>
                  <label className="block font-bold text-gray-700 mb-1">Notes for Owner (optional)</label>
                  <input
                    type="text"
                    value={buyerNotes}
                    onChange={(e) => setBuyerNotes(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl border border-gray-300"
                    placeholder="e.g. Need operator or morning delivery"
                  />
                </div>

                {requestActionType === 'PURCHASE' ? (
                  <div className="space-y-2.5 pt-1">
                    <div className="p-3 rounded-xl bg-emerald-50/70 border border-emerald-200 space-y-1.5">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-gray-800">Payment Methods Available</span>
                        <span
                          className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                            gatewayStatus?.configured
                              ? 'bg-emerald-100 text-emerald-800'
                              : 'bg-amber-100 text-amber-800'
                          }`}
                        >
                          {gatewayStatus?.configured
                            ? `Cashfree ${gatewayStatus.environment} Active`
                            : 'Cashfree Keys Pending'}
                        </span>
                      </div>
                      <p className="text-[11px] text-gray-700">
                        • <strong>Cashfree Online Checkout:</strong> UPI, Debit/Credit Cards, NetBanking, Wallets (instant verification).
                      </p>
                      <p className="text-[11px] text-gray-600">
                        • <strong>Pay on Handover:</strong> Submit purchase request for owner approval and offline settlement.
                      </p>
                      {gatewayStatus && !gatewayStatus.configured && (
                        <p className="text-[11px] text-amber-800 font-semibold pt-0.5">
                          Cashfree UPI/Card/NetBanking screen cannot open until <code>CASHFREE_APP_ID</code> and <code>CASHFREE_SECRET_KEY</code> are set in <code>backend/.env</code>.
                        </p>
                      )}
                    </div>
                    <button
                      type="button"
                      disabled={cashfreePaying || submitting}
                      onClick={handlePayNowWithCashfree}
                      className="w-full py-2.5 rounded-xl bg-emerald-700 text-white font-black hover:bg-emerald-800 disabled:opacity-50 inline-flex items-center justify-center gap-1.5 shadow-sm"
                    >
                      <CreditCard className="w-4 h-4" />
                      {cashfreePaying ? 'Opening Cashfree Checkout...' : `Pay Now via Cashfree (₹${(buyPreview?.payable_amount || requestModalProduct.selling_price || requestModalProduct.price || 0).toLocaleString()})`}
                    </button>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => setRequestModalProduct(null)}
                        className="flex-1 py-2 rounded-xl border border-gray-300 font-semibold text-gray-700"
                      >
                        Cancel
                      </button>
                      <button
                        type="submit"
                        disabled={submitting || cashfreePaying}
                        className="flex-1 py-2 rounded-xl bg-forest text-white font-bold hover:bg-forest-light disabled:opacity-50"
                      >
                        {submitting ? 'Submitting...' : 'Request Offline Handover'}
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="space-y-2 pt-1">
                    <p className="text-[11px] text-gray-500 bg-gray-50 p-2 rounded-lg">
                      Rental Workflow: Owner reviews & approves your dates → Confirm booking → Settle directly on handover.
                    </p>
                    <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => setRequestModalProduct(null)}
                      className="flex-1 py-2 rounded-xl border border-gray-300 font-semibold text-gray-700"
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      disabled={submitting}
                      className="flex-1 py-2 rounded-xl bg-forest text-white font-bold hover:bg-forest-light disabled:opacity-50"
                    >
                      {submitting ? 'Submitting...' : 'Submit Request to Owner'}
                    </button>
                    </div>
                  </div>
                )}
              </form>
            )}
          </div>
        </div>
      )}

      {/* Non-Owner Prompt Modal when clicking Add Your Equipment */}
      {ownerPromptOpen && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4 backdrop-blur-xs">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl border border-earth-border space-y-4 text-xs">
            <div className="flex justify-between items-start">
              <h3 className="text-base font-bold text-gray-900">List Equipment as an Equipment Owner</h3>
              <button type="button" onClick={() => setOwnerPromptOpen(false)} className="text-gray-400 hover:text-gray-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <p className="text-gray-600 leading-relaxed">
              Only registered <strong>Equipment Owner</strong> accounts can publish and manage equipment listings, set rental/sale rates, approve bookings, and track maintenance history. Your existing {user ? user.role : 'account'} permissions remain unchanged.
            </p>
            <div className="flex flex-col sm:flex-row gap-2">
              <Link
                to="/register?role=EQUIPMENT_OWNER"
                onClick={() => setOwnerPromptOpen(false)}
                className="flex-1 py-2.5 rounded-xl bg-forest text-white font-bold text-center hover:bg-forest-light"
              >
                Register Equipment Owner Account
              </Link>
              {!isAuthenticated && (
                <Link
                  to="/login"
                  onClick={() => setOwnerPromptOpen(false)}
                  className="flex-1 py-2.5 rounded-xl border border-forest text-forest font-bold text-center hover:bg-forest-50"
                >
                  Sign In as Owner
                </Link>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Owner Add Equipment Modal directly from /equipment */}
      <EquipmentFormModal
        isOpen={addFormOpen}
        onClose={() => setAddFormOpen(false)}
        onSaved={() => {
          setActionMsg('Equipment listing published successfully!');
          fetchProducts();
        }}
        defaultLocation={user?.location || ''}
      />
    </div>
  );
};

export default EquipmentMarketplace;
