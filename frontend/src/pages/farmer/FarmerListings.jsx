import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import { listingService } from '../../services/listingService';
import {
  Package,
  PlusCircle,
  Gavel,
  Calendar,
  MapPin,
  Trash2,
  ArrowRight,
  Sparkles
} from 'lucide-react';

const FarmerListings = () => {
  const { user } = useAuth();
  const { t } = useLanguage();

  const [listings, setListings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const currentUserId = user?.user_id || user?.id;

  useEffect(() => {
    if (currentUserId) {
      fetchMyListings();
    }
  }, [statusFilter, currentUserId]);

  const fetchMyListings = async () => {
    if (!currentUserId) return;
    setLoading(true);
    setError('');
    try {
      const data = await listingService.getListings({
        farmer_id: currentUserId,
        status_filter: statusFilter
      });
      setListings(Array.isArray(data) ? data : []);
    } catch (err) {
      console.error(err);
      setError(err?.response?.data?.detail || 'Failed to load your crop listings.');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteListing = async (id) => {
    if (!window.confirm('Are you sure you want to cancel this listing?')) return;
    try {
      await listingService.deleteListing(id);
      fetchMyListings();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to cancel listing');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-black text-gray-900 flex items-center gap-2">
            <Package className="w-6 h-6 text-forest" />
            {t('nav.listings')}
          </h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Manage your published harvests, monitor live buyer bids, and accept winning offers
          </p>
        </div>

        <Link
          to="/farmer/listings/create"
          className="px-4 py-2.5 rounded-xl bg-forest text-white font-bold text-xs hover:bg-forest-light shadow-sm flex items-center gap-2 self-start sm:self-auto"
        >
          <PlusCircle className="w-4 h-4 stroke-[2.5]" />
          {t('dashboard.list_crop')}
        </Link>
      </div>

      {/* Filter Tabs */}
      <div className="flex gap-2 border-b border-earth-border pb-2 text-xs">
        {['ALL', 'OPEN', 'CLOSED', 'CANCELLED'].map((s) => (
          <button
            key={s}
            onClick={() => setStatusFilter(s)}
            className={`px-3 py-1.5 rounded-xl font-bold transition-all ${
              statusFilter === s
                ? 'bg-forest text-white shadow-xs'
                : 'bg-white text-gray-600 hover:bg-gray-100 border border-gray-200'
            }`}
          >
            {s === 'ALL' ? 'All Listings' : s}
          </button>
        ))}
      </div>

      {/* Listings Table */}
      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        {loading ? (
          <div className="py-16 text-center text-gray-500 text-xs">Loading listings...</div>
        ) : error ? (
          <div className="py-12 px-4 text-center space-y-3">
            <p className="text-sm font-bold text-red-700">{error}</p>
            <button
              type="button"
              onClick={fetchMyListings}
              className="px-4 py-2 rounded-xl bg-forest text-white text-xs font-bold hover:bg-forest-light"
            >
              Retry
            </button>
          </div>
        ) : listings.length === 0 ? (
          <div className="py-16 text-center text-gray-500 text-xs">
            No crop listings found under this filter.{' '}
            <Link to="/farmer/listings/create" className="text-forest font-bold underline">
              Create a new listing
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
                <tr>
                  <th className="py-3 px-4 font-bold">Crop & Quality</th>
                  <th className="py-3 px-4 font-bold">Quantity</th>
                  <th className="py-3 px-4 font-bold">Floor / Expected</th>
                  <th className="py-3 px-4 font-bold text-forest">Current Highest Bid</th>
                  <th className="py-3 px-4 font-bold">Total Bids</th>
                  <th className="py-3 px-4 font-bold">Status</th>
                  <th className="py-3 px-4 font-bold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {listings.map((l) => (
                  <tr key={l.id} className="hover:bg-earth-subtle/30 transition-colors">
                    <td className="py-3.5 px-4">
                      <div className="font-bold text-gray-900">{l.crop_name}</div>
                      <div className="text-[10px] text-gray-500">{l.quality} • {l.category}</div>
                    </td>
                    <td className="py-3.5 px-4 font-medium text-gray-700">
                      {l.quantity} {l.unit}
                    </td>
                    <td className="py-3.5 px-4 text-gray-600">
                      <div>Min: ₹{l.minimum_price?.toLocaleString()}</div>
                      <div className="text-[10px] text-gray-400">Exp: ₹{l.expected_price?.toLocaleString()}</div>
                    </td>
                    <td className="py-3.5 px-4">
                      {l.current_highest_bid > 0 ? (
                        <span className="font-black text-forest bg-forest-50 px-2 py-0.5 rounded border border-forest-200">
                          ₹{l.current_highest_bid?.toLocaleString()} / {l.unit}
                        </span>
                      ) : (
                        <span className="text-gray-400 italic text-[11px]">No bids yet</span>
                      )}
                    </td>
                    <td className="py-3.5 px-4 font-semibold text-gray-700">
                      {l.total_bids_count} bids
                    </td>
                    <td className="py-3.5 px-4">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          l.status === 'OPEN'
                            ? 'bg-green-100 text-green-800'
                            : l.status === 'CLOSED'
                            ? 'bg-blue-100 text-blue-800'
                            : 'bg-gray-100 text-gray-800'
                        }`}
                      >
                        {l.status}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-right space-x-2">
                      <Link
                        to={`/farmer/bidding/${l.id}`}
                        className="px-3 py-1.5 rounded-lg bg-forest text-white font-bold text-[11px] hover:bg-forest-light inline-block shadow-xs"
                      >
                        {l.status === 'OPEN' && l.current_highest_bid > 0 ? 'Accept / View Bids' : 'View Auction'}
                      </Link>
                      {l.status === 'OPEN' && (
                        <button
                          onClick={() => handleDeleteListing(l.id)}
                          className="p-1.5 text-gray-400 hover:text-red-600 rounded-lg hover:bg-red-50"
                          title="Cancel Listing"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

export default FarmerListings;
