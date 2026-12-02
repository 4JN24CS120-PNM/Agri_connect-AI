import React, { useState, useEffect } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  Wrench,
  Plus,
  Edit3,
  Trash2,
  Calendar,
  CheckCircle2,
  XCircle,
  Clock,
  Truck,
  RotateCcw,
  ShieldCheck,
  AlertCircle,
  ClipboardList,
  Settings,
  ArrowRight,
  Building2,
  Download
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { equipmentService } from '../../services/equipmentService';
import invoiceService from '../../services/invoiceService';
import EquipmentFormModal from '../../components/equipment/EquipmentFormModal';
import VendorOnboardingModal from '../../components/payments/VendorOnboardingModal';

export default function EquipmentOwnerDashboard() {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();

  const [myEquipment, setMyEquipment] = useState([]);
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState(searchParams.get('tab') || 'my-equipment');
  const [banner, setBanner] = useState({ type: '', text: '' });

  // Form Modal
  const [formOpen, setFormOpen] = useState(searchParams.get('tab') === 'add');
  const [editingEquipment, setEditingEquipment] = useState(null);
  const [vendorModalOpen, setVendorModalOpen] = useState(false);

  // Availability Modal
  const [availModalItem, setAvailModalItem] = useState(null);
  const [availStatus, setAvailStatus] = useState('AVAILABLE');
  const [availFrom, setAvailFrom] = useState('');
  const [availTo, setAvailTo] = useState('');
  const [blockedDates, setBlockedDates] = useState([]);
  const [newBlockStart, setNewBlockStart] = useState('');
  const [newBlockEnd, setNewBlockEnd] = useState('');
  const [newBlockReason, setNewBlockReason] = useState('');

  // Maintenance History
  const [selectedMaintEquipId, setSelectedMaintEquipId] = useState('');
  const [maintenanceLogs, setMaintenanceLogs] = useState([]);
  const [maintDate, setMaintDate] = useState(new Date().toISOString().split('T')[0]);
  const [maintTitle, setMaintTitle] = useState('');
  const [maintDesc, setMaintDesc] = useState('');
  const [maintCost, setMaintCost] = useState('');
  const [maintStatus, setMaintStatus] = useState('COMPLETED');

  useEffect(() => {
    const tabParam = searchParams.get('tab');
    if (tabParam === 'add') {
      setEditingEquipment(null);
      setFormOpen(true);
      setActiveTab('my-equipment');
    } else if (tabParam) {
      setActiveTab(tabParam);
    }
  }, [searchParams]);

  useEffect(() => {
    loadOwnerData();
  }, []);

  useEffect(() => {
    if (selectedMaintEquipId) {
      fetchMaintenanceLogs(selectedMaintEquipId);
    }
  }, [selectedMaintEquipId]);

  const loadOwnerData = async () => {
    setLoading(true);
    try {
      const [equipList, reqList] = await Promise.all([
        equipmentService.listMyEquipment(true),
        equipmentService.listIncomingRequests()
      ]);
      setMyEquipment(equipList);
      setRequests(reqList);
      if (equipList.length > 0 && !selectedMaintEquipId) {
        setSelectedMaintEquipId(String(equipList[0].id));
      }
    } catch (err) {
      setBanner({ type: 'error', text: err.response?.data?.detail || 'Failed to load owner dashboard data' });
    } finally {
      setLoading(false);
    }
  };

  const fetchMaintenanceLogs = async (equipId) => {
    try {
      const logs = await equipmentService.listMaintenanceLogs(equipId);
      setMaintenanceLogs(logs);
    } catch (err) {
      console.error(err);
    }
  };

  const rentalRequests = requests.filter(
    (r) => r.order_type === 'RENTAL' && ['REQUESTED', 'APPROVED'].includes(r.booking_status)
  );
  const purchaseRequests = requests.filter(
    (r) => r.order_type === 'PURCHASE' && ['REQUESTED', 'APPROVED', 'PAYMENT_PENDING', 'PAYMENT_FAILED'].includes(r.booking_status)
  );
  const activeRentals = requests.filter(
    (r) => ['CONFIRMED', 'PAYMENT_CONFIRMED', 'HANDOVER_COMPLETE', 'RETURNED'].includes(r.booking_status)
  );
  const completedBookings = requests.filter(
    (r) => ['COMPLETED', 'REJECTED', 'CANCELLED'].includes(r.booking_status)
  );

  const handleOpenAdd = () => {
    setEditingEquipment(null);
    setFormOpen(true);
  };

  const handleOpenEdit = (item) => {
    setEditingEquipment(item);
    setFormOpen(true);
  };

  const handleDeactivate = async (item) => {
    if (!window.confirm(`Deactivate "${item.name}" from the public Equipment Store?`)) return;
    setBanner({ type: '', text: '' });
    try {
      await equipmentService.deactivateEquipment(item.id);
      setBanner({ type: 'success', text: `"${item.name}" deactivated successfully.` });
      await loadOwnerData();
    } catch (err) {
      setBanner({ type: 'error', text: err.response?.data?.detail || 'Could not deactivate listing.' });
    }
  };

  const handleOpenAvailability = (item) => {
    setAvailModalItem(item);
    setAvailStatus(item.availability_status || 'AVAILABLE');
    setAvailFrom(item.available_from || '');
    setAvailTo(item.available_to || '');
    setBlockedDates(item.blocked_dates || []);
    setNewBlockStart('');
    setNewBlockEnd('');
    setNewBlockReason('');
  };

  const handleSaveAvailability = async (e) => {
    e.preventDefault();
    if (!availModalItem) return;
    try {
      await equipmentService.updateAvailability(availModalItem.id, {
        availability_status: availStatus,
        available_from: availFrom || null,
        available_to: availTo || null,
        blocked_dates: blockedDates
      });
      setAvailModalItem(null);
      setBanner({ type: 'success', text: 'Availability schedule updated cleanly.' });
      await loadOwnerData();
    } catch (err) {
      setBanner({ type: 'error', text: err.response?.data?.detail || 'Failed to update availability' });
    }
  };

  const runRequestAction = async (fn, successMsg) => {
    setBanner({ type: '', text: '' });
    try {
      await fn();
      setBanner({ type: 'success', text: successMsg });
      await loadOwnerData();
    } catch (err) {
      setBanner({ type: 'error', text: err.response?.data?.detail || 'Operation failed' });
    }
  };

  const handleAddMaintenance = async (e) => {
    e.preventDefault();
    if (!selectedMaintEquipId || !maintTitle.trim()) return;
    try {
      await equipmentService.addMaintenanceLog(selectedMaintEquipId, {
        maintenance_date: maintDate,
        title: maintTitle.trim(),
        description: maintDesc.trim() || undefined,
        cost: parseFloat(maintCost) || 0,
        status: maintStatus
      });
      setMaintTitle('');
      setMaintDesc('');
      setMaintCost('');
      setBanner({ type: 'success', text: 'Maintenance record added.' });
      await fetchMaintenanceLogs(selectedMaintEquipId);
    } catch (err) {
      setBanner({ type: 'error', text: err.response?.data?.detail || 'Failed to add maintenance record' });
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-gradient-to-r from-forest to-forest-light text-white p-6 rounded-2xl shadow-lg flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-forest-900 text-harvest text-xs font-bold mb-2">
            <Wrench className="w-3.5 h-3.5" />
            Equipment Owner Operations Hub
          </div>
          <h1 className="text-2xl font-black tracking-tight">
            {user?.name}&apos;s Equipment Storefront & Bookings
          </h1>
          <p className="text-xs text-gray-200 mt-0.5">
            Manage fleet listings, availability calendars, farmer rental approvals, purchases, handovers & maintenance logs
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setVendorModalOpen(true)}
            className="px-4 py-2.5 rounded-xl bg-white/15 hover:bg-white/25 text-white text-xs font-bold border border-white/25 inline-flex items-center gap-1.5"
          >
            <Building2 className="w-3.5 h-3.5 text-harvest" />
            <span>Payouts & Easy Split</span>
          </button>
          <Link
            to="/equipment"
            className="px-4 py-2.5 rounded-xl bg-forest-900/80 hover:bg-forest-900 text-white text-xs font-bold border border-forest-light inline-flex items-center gap-1.5"
          >
            <span>View Public Store</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
          <button
            type="button"
            onClick={handleOpenAdd}
            className="px-4 py-2.5 rounded-xl bg-harvest hover:bg-harvest-light text-forest text-xs font-black shadow-md inline-flex items-center gap-1.5"
          >
            <Plus className="w-4 h-4" />
            <span>Add Your Equipment</span>
          </button>
        </div>
      </div>

      {/* Metrics Summary */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-xs">
          <span className="text-[10px] font-bold text-gray-500 uppercase">My Equipment</span>
          <div className="text-2xl font-black text-gray-900 mt-1">{myEquipment.length}</div>
          <span className="text-[10px] text-forest font-semibold">
            {myEquipment.filter((e) => e.is_active).length} active listings
          </span>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-xs">
          <span className="text-[10px] font-bold text-gray-500 uppercase">Rental Requests</span>
          <div className="text-2xl font-black text-amber-700 mt-1">{rentalRequests.length}</div>
          <span className="text-[10px] text-gray-400">Pending / approved</span>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-xs">
          <span className="text-[10px] font-bold text-gray-500 uppercase">Purchase Requests</span>
          <div className="text-2xl font-black text-indigo-700 mt-1">{purchaseRequests.length}</div>
          <span className="text-[10px] text-gray-400">Awaiting review</span>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-xs">
          <span className="text-[10px] font-bold text-gray-500 uppercase">Active Rentals / Orders</span>
          <div className="text-2xl font-black text-emerald-700 mt-1">{activeRentals.length}</div>
          <span className="text-[10px] text-gray-400">Confirmed & out</span>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-xs">
          <span className="text-[10px] font-bold text-gray-500 uppercase">Completed / Closed</span>
          <div className="text-2xl font-black text-gray-700 mt-1">
            {completedBookings.filter((b) => b.booking_status === 'COMPLETED').length}
          </div>
          <span className="text-[10px] text-gray-400">Finished bookings</span>
        </div>
      </div>

      {banner.text && (
        <div
          className={`p-3.5 rounded-xl border text-xs flex items-center gap-2 ${
            banner.type === 'error'
              ? 'bg-red-50 border-red-200 text-red-700'
              : 'bg-green-50 border-green-200 text-green-800'
          }`}
        >
          {banner.type === 'error' ? <AlertCircle className="w-4 h-4 flex-shrink-0" /> : <CheckCircle2 className="w-4 h-4 flex-shrink-0" />}
          <span>{banner.text}</span>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-earth-border pb-2 text-xs">
        {[
          { id: 'my-equipment', label: `My Equipment (${myEquipment.length})` },
          { id: 'rental-requests', label: `Rental Requests (${rentalRequests.length})` },
          { id: 'purchase-requests', label: `Purchase Requests (${purchaseRequests.length})` },
          { id: 'active-rentals', label: `Active Bookings (${activeRentals.length})` },
          { id: 'completed', label: `Completed Bookings (${completedBookings.length})` },
          { id: 'maintenance', label: 'Maintenance History' }
        ].map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => {
              setActiveTab(tab.id);
              setSearchParams({ tab: tab.id });
            }}
            className={`px-3.5 py-2 rounded-xl font-bold transition-all ${
              activeTab === tab.id ? 'bg-forest text-white shadow-xs' : 'bg-white text-gray-700 border border-gray-200 hover:bg-gray-50'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="py-12 text-center text-sm text-gray-500">Loading your equipment records...</div>
      ) : (
        <>
          {/* TAB 1: MY EQUIPMENT */}
          {activeTab === 'my-equipment' && (
            myEquipment.length === 0 ? (
              <div className="bg-white rounded-2xl border border-earth-border p-10 text-center space-y-3">
                <Wrench className="w-10 h-10 text-forest mx-auto opacity-70" />
                <h3 className="text-base font-bold text-gray-900">No Equipment Listed Yet</h3>
                <p className="text-xs text-gray-500 max-w-md mx-auto">
                  Publish tractors, tillers, irrigation systems, sprayers, or harvesting equipment so nearby farmers can rent or purchase directly from you.
                </p>
                <button
                  type="button"
                  onClick={handleOpenAdd}
                  className="px-5 py-2.5 rounded-xl bg-forest text-white font-bold text-xs hover:bg-forest-light inline-flex items-center gap-1.5"
                >
                  <Plus className="w-4 h-4" /> Add Your Equipment
                </button>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {myEquipment.map((item) => (
                  <div
                    key={item.id}
                    className={`bg-white rounded-2xl border shadow-xs overflow-hidden flex flex-col justify-between ${
                      item.is_active ? 'border-earth-border' : 'border-red-200 opacity-75'
                    }`}
                  >
                    <div>
                      <div className="h-40 bg-gray-100 relative">
                        {item.image_url ? (
                          <img src={item.image_url} alt={item.name} className="w-full h-full object-cover" />
                        ) : (
                          <div className="w-full h-full flex items-center justify-center text-gray-400">
                            <Wrench className="w-8 h-8" />
                          </div>
                        )}
                        <span className="absolute top-2.5 left-2.5 px-2.5 py-0.5 rounded-lg bg-forest text-white text-[10px] font-bold">
                          {item.listing_mode}
                        </span>
                        <span
                          className={`absolute top-2.5 right-2.5 px-2 py-0.5 rounded-lg text-[10px] font-bold ${
                            !item.is_active
                              ? 'bg-red-600 text-white'
                              : item.availability_status === 'AVAILABLE'
                              ? 'bg-green-600 text-white'
                              : 'bg-amber-500 text-white'
                          }`}
                        >
                          {!item.is_active ? 'INACTIVE' : item.availability_status}
                        </span>
                      </div>
                      <div className="p-4 space-y-2 text-xs">
                        <div className="flex justify-between items-start gap-2">
                          <div>
                            <span className="text-[10px] font-bold uppercase text-gray-400">{item.category}</span>
                            <h3 className="font-bold text-sm text-gray-900">{item.name}</h3>
                            {(item.brand || item.model_name) && (
                              <p className="text-[11px] text-gray-500">
                                {[item.brand, item.model_name, item.manufacturing_year].filter(Boolean).join(' · ')}
                              </p>
                            )}
                          </div>
                          <span className="text-[10px] px-2 py-0.5 rounded bg-gray-100 text-gray-700 font-semibold">
                            Stock: {item.stock_quantity}
                          </span>
                        </div>
                        <div className="text-[11px] text-gray-700 space-y-0.5 pt-1">
                          {item.daily_rate && <p>Daily Rent: <strong>₹{item.daily_rate.toLocaleString()}</strong></p>}
                          {item.hourly_rate && <p>Hourly Rent: <strong>₹{item.hourly_rate.toLocaleString()}</strong></p>}
                          {item.weekly_rate && <p>Weekly Rent: <strong>₹{item.weekly_rate.toLocaleString()}</strong></p>}
                          {item.selling_price && <p>Selling Price: <strong>₹{item.selling_price.toLocaleString()}</strong></p>}
                          <p className="text-gray-500">Location: {item.location || 'Not set'}</p>
                        </div>
                      </div>
                    </div>

                    <div className="p-3 bg-gray-50 border-t border-gray-100 flex flex-wrap gap-1.5 text-[11px]">
                      <button
                        type="button"
                        onClick={() => handleOpenEdit(item)}
                        className="flex-1 px-2.5 py-1.5 rounded-lg bg-white border border-gray-300 font-bold text-gray-700 hover:bg-gray-100 inline-flex items-center justify-center gap-1"
                      >
                        <Edit3 className="w-3.5 h-3.5" /> Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => handleOpenAvailability(item)}
                        className="flex-1 px-2.5 py-1.5 rounded-lg bg-white border border-forest/40 font-bold text-forest hover:bg-forest-50 inline-flex items-center justify-center gap-1"
                      >
                        <Calendar className="w-3.5 h-3.5" /> Availability
                      </button>
                      {item.is_active && (
                        <button
                          type="button"
                          onClick={() => handleDeactivate(item)}
                          className="px-2.5 py-1.5 rounded-lg bg-red-50 border border-red-200 font-bold text-red-700 hover:bg-red-100 inline-flex items-center justify-center gap-1"
                          title="Deactivate Listing"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )
          )}

          {/* TAB 2 & 3: RENTAL OR PURCHASE REQUESTS */}
          {(activeTab === 'rental-requests' || activeTab === 'purchase-requests') && (
            <BookingList
              title={activeTab === 'rental-requests' ? 'Incoming Rental Requests' : 'Incoming Purchase Requests'}
              items={activeTab === 'rental-requests' ? rentalRequests : purchaseRequests}
              emptyText="No pending requests right now."
              renderActions={(req) => (
                <div className="flex flex-wrap gap-2">
                  {req.booking_status === 'REQUESTED' && (
                    <>
                      <button
                        type="button"
                        onClick={() =>
                          runRequestAction(
                            () => equipmentService.approveRequest(req.id, 'Approved by owner'),
                            `Request #${req.id} approved! Waiting for requester confirmation.`
                          )
                        }
                        className="px-3 py-1.5 rounded-lg bg-forest text-white font-bold text-xs hover:bg-forest-light inline-flex items-center gap-1"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" /> Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          const reason = window.prompt('Reason for rejecting this request:', 'Equipment unavailable for these dates');
                          if (reason !== null) {
                            runRequestAction(
                              () => equipmentService.rejectRequest(req.id, reason),
                              `Request #${req.id} rejected cleanly.`
                            );
                          }
                        }}
                        className="px-3 py-1.5 rounded-lg bg-red-50 border border-red-200 text-red-700 font-bold text-xs hover:bg-red-100 inline-flex items-center gap-1"
                      >
                        <XCircle className="w-3.5 h-3.5" /> Reject
                      </button>
                    </>
                  )}
                  {req.booking_status === 'APPROVED' && (
                    <span className="px-3 py-1.5 rounded-lg bg-amber-50 text-amber-800 border border-amber-200 font-semibold text-xs inline-flex items-center gap-1">
                      <Clock className="w-3.5 h-3.5" /> Approved — Awaiting Farmer Confirmation
                    </span>
                  )}
                </div>
              )}
            />
          )}

          {/* TAB 4: ACTIVE RENTALS & ORDERS */}
          {activeTab === 'active-rentals' && (
            <BookingList
              title="Active Confirmed Rentals & Purchase Orders"
              items={activeRentals}
              emptyText="No active confirmed rentals or handovers right now."
              renderActions={(req) => (
                <div className="flex flex-wrap gap-2">
                  {(req.booking_status === 'CONFIRMED' || req.booking_status === 'PAYMENT_CONFIRMED') && (
                    <button
                      type="button"
                      onClick={() =>
                        runRequestAction(
                          () => equipmentService.confirmHandover(req.id, 'Handed over in working condition'),
                          `Marked booking #${req.id} as Handed Over.`
                        )
                      }
                      className="px-3 py-1.5 rounded-lg bg-forest text-white font-bold text-xs hover:bg-forest-light inline-flex items-center gap-1"
                    >
                      <Truck className="w-3.5 h-3.5" /> Confirm Handover
                    </button>
                  )}
                  {req.booking_status === 'HANDOVER_COMPLETE' && req.order_type === 'RENTAL' && (
                    <button
                      type="button"
                      onClick={() => {
                        const cond = window.prompt('Equipment return condition:', 'Good Working Condition') || 'Good Condition';
                        runRequestAction(
                          () => equipmentService.confirmReturn(req.id, { return_condition: cond, notes: 'Returned on time' }),
                          `Return recorded for rental #${req.id}.`
                        );
                      }}
                      className="px-3 py-1.5 rounded-lg bg-amber-600 text-white font-bold text-xs hover:bg-amber-700 inline-flex items-center gap-1"
                    >
                      <RotateCcw className="w-3.5 h-3.5" /> Mark Returned
                    </button>
                  )}
                  {((req.order_type === 'RENTAL' && req.booking_status === 'RETURNED') ||
                    (req.order_type === 'PURCHASE' && ['CONFIRMED', 'PAYMENT_CONFIRMED', 'HANDOVER_COMPLETE'].includes(req.booking_status))) && (
                    <button
                      type="button"
                      onClick={() =>
                        runRequestAction(
                          () => equipmentService.completeBooking(req.id, 'Completed & settled on handover'),
                          `Booking #${req.id} closed & completed.`
                        )
                      }
                      className="px-3 py-1.5 rounded-lg bg-emerald-600 text-white font-bold text-xs hover:bg-emerald-700 inline-flex items-center gap-1"
                    >
                      <ShieldCheck className="w-3.5 h-3.5" /> Complete & Close Booking
                    </button>
                  )}
                </div>
              )}
            />
          )}

          {/* TAB 5: COMPLETED BOOKINGS */}
          {activeTab === 'completed' && (
            <BookingList
              title="Completed & Closed Bookings"
              items={completedBookings}
              emptyText="No completed bookings recorded yet."
            />
          )}

          {/* TAB 6: MAINTENANCE HISTORY */}
          {activeTab === 'maintenance' && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="bg-white rounded-2xl border border-earth-border p-5 shadow-xs space-y-4">
                <h3 className="text-sm font-bold text-gray-900 flex items-center gap-1.5">
                  <Settings className="w-4 h-4 text-forest" /> Log Equipment Service
                </h3>
                {myEquipment.length === 0 ? (
                  <p className="text-xs text-gray-500">Add equipment first to track maintenance records.</p>
                ) : (
                  <form onSubmit={handleAddMaintenance} className="space-y-3 text-xs">
                    <div>
                      <label className="block font-bold text-gray-700 mb-1">Select Equipment</label>
                      <select
                        value={selectedMaintEquipId}
                        onChange={(e) => setSelectedMaintEquipId(e.target.value)}
                        className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white"
                      >
                        {myEquipment.map((eq) => (
                          <option key={eq.id} value={String(eq.id)}>{eq.name}</option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="block font-bold text-gray-700 mb-1">Maintenance Date</label>
                      <input
                        type="date"
                        required
                        value={maintDate}
                        onChange={(e) => setMaintDate(e.target.value)}
                        className="w-full px-3 py-2 rounded-xl border border-gray-300"
                      />
                    </div>
                    <div>
                      <label className="block font-bold text-gray-700 mb-1">Service Title *</label>
                      <input
                        type="text"
                        required
                        value={maintTitle}
                        onChange={(e) => setMaintTitle(e.target.value)}
                        className="w-full px-3 py-2 rounded-xl border border-gray-300"
                        placeholder="e.g. Hydraulic Oil & Filter Replacement"
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                      <div>
                        <label className="block font-bold text-gray-700 mb-1">Cost (₹)</label>
                        <input
                          type="number"
                          min="0"
                          value={maintCost}
                          onChange={(e) => setMaintCost(e.target.value)}
                          className="w-full px-3 py-2 rounded-xl border border-gray-300"
                          placeholder="0"
                        />
                      </div>
                      <div>
                        <label className="block font-bold text-gray-700 mb-1">Status</label>
                        <select
                          value={maintStatus}
                          onChange={(e) => setMaintStatus(e.target.value)}
                          className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white"
                        >
                          <option value="COMPLETED">Completed</option>
                          <option value="SCHEDULED">Scheduled</option>
                          <option value="IN_PROGRESS">In Progress</option>
                        </select>
                      </div>
                    </div>
                    <div>
                      <label className="block font-bold text-gray-700 mb-1">Technician / Notes</label>
                      <textarea
                        rows={2}
                        value={maintDesc}
                        onChange={(e) => setMaintDesc(e.target.value)}
                        className="w-full px-3 py-2 rounded-xl border border-gray-300"
                        placeholder="Parts replaced, inspection notes..."
                      />
                    </div>
                    <button
                      type="submit"
                      className="w-full py-2.5 rounded-xl bg-forest text-white font-bold hover:bg-forest-light"
                    >
                      Save Maintenance Record
                    </button>
                  </form>
                )}
              </div>

              <div className="lg:col-span-2 bg-white rounded-2xl border border-earth-border p-5 shadow-xs space-y-3">
                <h3 className="text-sm font-bold text-gray-900 flex items-center gap-1.5">
                  <ClipboardList className="w-4 h-4 text-forest" /> Maintenance Logs
                </h3>
                {maintenanceLogs.length === 0 ? (
                  <p className="text-xs text-gray-500 py-8 text-center">No maintenance history logged for this equipment yet.</p>
                ) : (
                  <div className="space-y-2.5">
                    {maintenanceLogs.map((log) => (
                      <div key={log.id} className="p-3.5 rounded-xl border border-gray-200 bg-gray-50 flex justify-between items-start gap-3 text-xs">
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="font-bold text-gray-900">{log.title}</span>
                            <span className="px-2 py-0.5 rounded bg-forest-100 text-forest text-[10px] font-bold">
                              {log.status}
                            </span>
                          </div>
                          {log.description && <p className="text-gray-600 mt-1">{log.description}</p>}
                          <p className="text-[11px] text-gray-400 mt-1">Date: {log.maintenance_date}</p>
                        </div>
                        <span className="font-bold text-gray-800 whitespace-nowrap">
                          ₹{Number(log.cost || 0).toLocaleString()}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </>
      )}

      {/* Add / Edit Equipment Modal */}
      <EquipmentFormModal
        isOpen={formOpen}
        onClose={() => {
          setFormOpen(false);
          setEditingEquipment(null);
          if (searchParams.get('tab') === 'add') {
            setSearchParams({ tab: 'my-equipment' });
          }
        }}
        onSaved={() => {
          setBanner({ type: 'success', text: editingEquipment ? 'Equipment listing updated.' : 'New equipment listing published!' });
          loadOwnerData();
        }}
        initialEquipment={editingEquipment}
        defaultLocation={user?.location || ''}
      />

      {/* Availability & Blocked Dates Modal */}
      {availModalItem && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4 backdrop-blur-xs">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-earth-border space-y-4 text-xs">
            <h3 className="text-base font-bold text-gray-900">
              Availability Calendar — {availModalItem.name}
            </h3>
            <form onSubmit={handleSaveAvailability} className="space-y-3">
              <div>
                <label className="block font-bold text-gray-700 mb-1">Operational Status</label>
                <select
                  value={availStatus}
                  onChange={(e) => setAvailStatus(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white"
                >
                  <option value="AVAILABLE">AVAILABLE</option>
                  <option value="MAINTENANCE">MAINTENANCE (Temporarily Unavailable)</option>
                  <option value="UNAVAILABLE">UNAVAILABLE</option>
                </select>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block font-bold text-gray-700 mb-1">Available From</label>
                  <input type="date" value={availFrom} onChange={(e) => setAvailFrom(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300" />
                </div>
                <div>
                  <label className="block font-bold text-gray-700 mb-1">Available To</label>
                  <input type="date" value={availTo} onChange={(e) => setAvailTo(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300" />
                </div>
              </div>

              <div className="p-3 rounded-xl bg-gray-50 border border-gray-200 space-y-2">
                <p className="font-bold text-gray-700">Block Specific Maintenance / Hold Dates</p>
                <div className="grid grid-cols-3 gap-1.5">
                  <input type="date" value={newBlockStart} onChange={(e) => setNewBlockStart(e.target.value)} className="px-2 py-1.5 rounded-lg border border-gray-300 bg-white" />
                  <input type="date" value={newBlockEnd} onChange={(e) => setNewBlockEnd(e.target.value)} className="px-2 py-1.5 rounded-lg border border-gray-300 bg-white" />
                  <input type="text" value={newBlockReason} onChange={(e) => setNewBlockReason(e.target.value)} placeholder="Reason" className="px-2 py-1.5 rounded-lg border border-gray-300 bg-white" />
                </div>
                <button
                  type="button"
                  onClick={() => {
                    if (!newBlockStart || !newBlockEnd) return;
                    setBlockedDates((prev) => [...prev, { start: newBlockStart, end: newBlockEnd, reason: newBlockReason || 'Owner hold' }]);
                    setNewBlockStart('');
                    setNewBlockEnd('');
                    setNewBlockReason('');
                  }}
                  className="px-3 py-1 rounded-lg border border-forest text-forest font-bold hover:bg-forest-50"
                >
                  + Add Blocked Window
                </button>
                {blockedDates.length > 0 && (
                  <div className="space-y-1 pt-1">
                    {blockedDates.map((b, i) => (
                      <div key={i} className="flex justify-between items-center bg-white px-2.5 py-1 rounded border border-gray-200">
                        <span>{b.start} → {b.end} ({b.reason})</span>
                        <button type="button" onClick={() => setBlockedDates((prev) => prev.filter((_, idx) => idx !== i))} className="text-red-600 font-bold">Remove</button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setAvailModalItem(null)} className="px-4 py-2 rounded-xl border border-gray-300 font-semibold">Cancel</button>
                <button type="submit" className="px-4 py-2 rounded-xl bg-forest text-white font-bold">Save Availability</button>
              </div>
            </form>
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
}

function BookingList({ title, items, emptyText, renderActions }) {
  return (
    <div className="bg-white rounded-2xl border border-earth-border p-5 shadow-xs space-y-4">
      <h3 className="text-sm font-bold text-gray-900">{title}</h3>
      {items.length === 0 ? (
        <p className="text-xs text-gray-500 py-8 text-center">{emptyText}</p>
      ) : (
        <div className="space-y-3">
          {items.map((req) => (
            <div key={req.id} className="p-4 rounded-xl border border-gray-200 bg-gray-50/70 flex flex-col md:flex-row md:items-center justify-between gap-4 text-xs">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-bold text-sm text-gray-900">{req.product_name}</span>
                  <span className="px-2 py-0.5 rounded bg-forest-100 text-forest text-[10px] font-bold">
                    {req.order_type}
                  </span>
                  <span className="px-2 py-0.5 rounded bg-gray-200 text-gray-800 text-[10px] font-bold">
                    {req.booking_status}
                  </span>
                </div>
                <p className="text-gray-600">
                  Requester: <strong>{req.requester_name || `User #${req.user_id}`}</strong>
                  {req.requester_mobile ? ` (${req.requester_mobile})` : ''}
                  {' · '}Delivery: {req.shipping_address}
                </p>
                {req.order_type === 'RENTAL' ? (
                  <p className="text-gray-700">
                    Dates: <strong>{req.start_date}</strong> to <strong>{req.end_date}</strong> ({req.duration_count} {req.duration_unit})
                    {' · '}Total: <strong>₹{req.total_price?.toLocaleString()}</strong>
                  </p>
                ) : (
                  <p className="text-gray-700">
                    Qty: <strong>{req.quantity}</strong> · Net Payable: <strong>₹{req.cash_amount?.toLocaleString()}</strong>
                    {req.reward_points_used > 0 ? ` (${req.reward_points_used} loyalty pts redeemed)` : ''}
                  </p>
                )}
                <p className="text-[11px] text-gray-500">
                  Payment: <strong className={req.payment_status === 'PAID' ? 'text-emerald-700' : ''}>{req.payment_status}</strong>
                  {req.cashfree_order_id ? ` · CF Ref: ${req.cashfree_order_id}` : ''}
                  {req.settlement_status && req.settlement_status !== 'NOT_APPLICABLE' ? ` · Settlement: ${req.settlement_status}` : ''}
                  {req.seller_share_amount != null ? ` · Seller Share: ₹${Number(req.seller_share_amount).toLocaleString()} (Fee: ₹${Number(req.platform_commission_amount || 0).toLocaleString()})` : ''}
                </p>
                {req.return_condition && (
                  <p className="text-[11px] text-emerald-700 font-semibold">Return Condition: {req.return_condition}</p>
                )}
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {(req.invoice_id || (req.payment_status === 'PAID' && !req.is_demo_payment)) && (
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        if (req.invoice_id) {
                          await invoiceService.downloadPdfBlob(req.invoice_id, `${req.invoice_number || `EQ-${req.id}`}.pdf`);
                        } else {
                          await invoiceService.downloadByEquipmentOrder(req.id);
                        }
                      } catch (err) {
                        alert(err.response?.data?.detail || 'Verified transaction receipt unavailable.');
                      }
                    }}
                    className="px-3 py-1.5 rounded-lg bg-emerald-700 text-white font-bold text-xs hover:bg-emerald-800 inline-flex items-center gap-1"
                  >
                    <Download className="w-3.5 h-3.5" /> Receipt PDF
                  </button>
                )}
                {renderActions && <div>{renderActions(req)}</div>}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
