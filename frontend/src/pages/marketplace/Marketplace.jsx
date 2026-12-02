import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import { listingService } from '../../services/listingService';
import VoiceFieldButton from '../../components/voice/VoiceFieldButton';
import CropBuyNowModal from '../../components/payments/CropBuyNowModal';
import {
  Search,
  Filter,
  MapPin,
  Calendar,
  Gavel,
  Package,
  TrendingUp,
  Tag,
  ArrowRight,
  Sparkles,
  CreditCard
} from 'lucide-react';

const Marketplace = () => {
  const { user, isBuyer } = useAuth();
  const { t } = useLanguage();

  const [listings, setListings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [buyModalListing, setBuyModalListing] = useState(null);

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [selectedLocation, setSelectedLocation] = useState('');
  const [statusFilter, setStatusFilter] = useState('OPEN');
  const [minPrice, setMinPrice] = useState('');
  const [maxPrice, setMaxPrice] = useState('');

  useEffect(() => {
    fetchListings();
  }, [selectedCategory, statusFilter]);

  const fetchListings = async () => {
    setLoading(true);
    try {
      const params = {
        crop_name: searchTerm || undefined,
        category: selectedCategory !== 'All' ? selectedCategory : undefined,
        location: selectedLocation || undefined,
        status_filter: statusFilter,
        min_price: minPrice ? parseFloat(minPrice) : undefined,
        max_price: maxPrice ? parseFloat(maxPrice) : undefined
      };
      const data = await listingService.getListings(params);
      setListings(data);
    } catch (err) {
      console.error('Failed to fetch listings', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchListings();
  };

  const categories = ['All', 'Vegetables', 'Cereals', 'Pulses', 'Fruits', 'Cash Crops', 'Oilseeds'];

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-forest to-forest-light text-white p-6 sm:p-8 rounded-2xl shadow-lg relative overflow-hidden">
        <div className="max-w-2xl relative z-10">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-forest-900 text-harvest text-xs font-bold mb-3">
            <Sparkles className="w-3.5 h-3.5" />
            Direct Farm Sourcing & Live Bidding
          </div>
          <h1 className="text-2xl sm:text-3xl font-black tracking-tight">
            {t('nav.marketplace')}
          </h1>
          <p className="text-xs sm:text-sm text-gray-200 mt-1 leading-relaxed">
            Discover verified crop harvests directly from farmers across India. Submit competitive live bids with real-time settlement receipts.
          </p>
        </div>
      </div>

      {/* Search & Filter Bar */}
      <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm space-y-3">
        <form onSubmit={handleSearchSubmit} className="flex flex-col sm:flex-row gap-2.5">
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3.5 top-3 text-gray-400" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search by crop name (e.g. Tomato, Rice, Wheat, Onion)..."
              className="w-full pl-9 pr-9 py-2 text-xs rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
            />
            <div className="absolute right-1.5 top-1.5">
              <VoiceFieldButton label="Crop Search" onTranscript={(val) => setSearchTerm(val)} />
            </div>
          </div>

          <div className="relative w-full sm:w-52">
            <MapPin className="w-4 h-4 absolute left-3 top-3 text-gray-400" />
            <input
              type="text"
              value={selectedLocation}
              onChange={(e) => setSelectedLocation(e.target.value)}
              placeholder="State / District"
              className="w-full pl-9 pr-9 py-2 text-xs rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
            />
            <div className="absolute right-1.5 top-1.5">
              <VoiceFieldButton label="Location Filter" onTranscript={(val) => setSelectedLocation(val)} />
            </div>
          </div>

          <button
            type="submit"
            className="px-5 py-2 rounded-xl bg-forest text-white text-xs font-bold hover:bg-forest-light shadow transition-all flex items-center justify-center gap-1.5"
          >
            <Filter className="w-3.5 h-3.5" />
            Filter
          </button>
        </form>

        {/* Category Pills & Status Toggle */}
        <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-gray-100 text-xs">
          <div className="flex gap-1.5 overflow-x-auto pb-1 max-w-full">
            {categories.map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setSelectedCategory(cat)}
                className={`px-3 py-1 rounded-xl whitespace-nowrap transition-all ${
                  selectedCategory === cat
                    ? 'bg-forest text-white font-bold shadow-sm'
                    : 'bg-earth-subtle text-gray-600 hover:bg-gray-200'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setStatusFilter(statusFilter === 'OPEN' ? 'ALL' : 'OPEN')}
              className={`px-3 py-1 rounded-xl text-xs font-semibold border ${
                statusFilter === 'OPEN'
                  ? 'bg-green-50 border-green-300 text-green-800'
                  : 'bg-gray-50 border-gray-300 text-gray-700'
              }`}
            >
              {statusFilter === 'OPEN' ? '🟢 Showing Open Auctions' : '⚪ Showing All Listings'}
            </button>
          </div>
        </div>
      </div>

      {/* Produce Listings Cards Grid */}
      {loading ? (
        <div className="flex justify-center items-center py-16 text-gray-500 text-sm">
          <div className="w-8 h-8 border-4 border-forest border-t-transparent rounded-full animate-spin mb-2"></div>
        </div>
      ) : listings.length === 0 ? (
        <div className="bg-white rounded-2xl p-12 text-center border border-earth-border shadow-sm">
          <Package className="w-12 h-12 text-gray-300 mx-auto mb-3" />
          <h3 className="text-sm font-bold text-gray-800">No produce listings found matching your criteria</h3>
          <p className="text-xs text-gray-500 mt-1">Try resetting the filters or searching for another crop.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {listings.map((item) => (
            <div
              key={item.id}
              className="bg-white rounded-2xl border border-earth-border shadow-sm hover:shadow-md transition-all overflow-hidden flex flex-col group"
            >
              {/* Image & Header Tags */}
              <div className="h-44 bg-gray-100 relative overflow-hidden">
                <img
                  src={item.image_url || '/images/crops/tomato.jpg'}
                  alt={item.crop_name}
                  className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                  onError={(e) => {
                    e.target.src = 'https://images.unsplash.com/photo-1592924357228-91a4daadcfea?w=600&auto=format&fit=crop&q=80';
                  }}
                />
                <div className="absolute top-2.5 left-2.5 px-2 py-0.5 rounded-lg bg-forest/90 text-white text-[10px] font-bold backdrop-blur-xs">
                  {item.category}
                </div>
                <div className="absolute top-2.5 right-2.5 px-2 py-0.5 rounded-lg bg-white/90 text-forest text-[10px] font-extrabold shadow">
                  {item.quality}
                </div>
                <div className="absolute bottom-2.5 left-2.5 px-2 py-0.5 rounded-md bg-black/60 text-white text-[10px] font-medium backdrop-blur-xs flex items-center gap-1">
                  <MapPin className="w-3 h-3 text-harvest" />
                  {item.location}
                </div>
              </div>

              {/* Body */}
              <div className="p-4 flex-1 flex flex-col justify-between space-y-3 text-xs">
                <div>
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="text-base font-black text-gray-900 group-hover:text-forest transition-colors">
                        {item.crop_name}
                      </h3>
                      <p className="text-[11px] text-gray-500">
                        Farmer: <span className="font-semibold text-gray-700">{item.farmer_name}</span>
                      </p>
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        item.status === 'OPEN' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'
                      }`}
                    >
                      {item.status}
                    </span>
                  </div>

                  {/* Quantity and Harvest date */}
                  <div className="flex items-center gap-3 mt-2 text-gray-600 text-[11px]">
                    <span className="font-bold text-gray-900 bg-gray-100 px-2 py-0.5 rounded">
                      {item.quantity} {item.unit}
                    </span>
                    <span className="flex items-center gap-1 text-gray-500">
                      <Calendar className="w-3 h-3" />
                      {item.harvest_date}
                    </span>
                  </div>
                </div>

                {/* Pricing & Bids Banner */}
                <div className="p-2.5 rounded-xl bg-forest-50/60 border border-forest-100 flex items-center justify-between">
                  <div>
                    <span className="text-[10px] text-gray-500 block">Expected Price</span>
                    <span className="text-xs font-bold text-gray-800">
                      ₹{item.expected_price.toLocaleString()}/{item.unit}
                    </span>
                  </div>
                  <div className="text-right">
                    <span className="text-[10px] text-forest block font-bold">Highest Bid</span>
                    <span className="text-sm font-black text-forest">
                      {item.current_highest_bid > 0 ? (
                        `₹${item.current_highest_bid.toLocaleString()}`
                      ) : (
                        <span className="text-xs text-gray-400 font-normal">None yet</span>
                      )}
                    </span>
                  </div>
                </div>

                {/* Footer Buttons */}
                <div className="pt-2 border-t border-gray-100 flex items-center justify-between gap-1.5">
                  <span className="text-[10px] text-gray-500 flex items-center gap-1">
                    <Gavel className="w-3 h-3 text-harvest-dark" />
                    {item.total_bids_count} bids
                  </span>

                  <div className="flex items-center gap-1.5">
                    {isBuyer && item.status === 'OPEN' && (
                      <button
                        onClick={() => setBuyModalListing(item)}
                        className="px-2.5 py-1.5 rounded-xl bg-harvest hover:bg-harvest-light text-forest font-bold text-xs transition-all flex items-center gap-1 shadow-xs"
                      >
                        <CreditCard className="w-3 h-3" />
                        <span>Buy Now</span>
                      </button>
                    )}

                    <Link
                      to={`/buyer/listings/${item.id}`}
                      className="px-2.5 py-1.5 rounded-xl bg-forest text-white font-bold text-xs hover:bg-forest-light transition-all flex items-center gap-1 shadow-xs"
                    >
                      <span>{isBuyer ? 'Bid' : 'View'}</span>
                      <ArrowRight className="w-3 h-3" />
                    </Link>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Cashfree Direct Crop Checkout Modal */}
      {buyModalListing && (
        <CropBuyNowModal
          listing={buyModalListing}
          isOpen={!!buyModalListing}
          onClose={() => setBuyModalListing(null)}
          onSuccess={() => {
            fetchListings();
          }}
        />
      )}
    </div>
  );
};

export default Marketplace;
