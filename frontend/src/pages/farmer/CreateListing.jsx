import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import { listingService } from '../../services/listingService';
import VoiceFieldButton from '../../components/voice/VoiceFieldButton';
import {
  Sprout,
  Upload,
  CheckCircle2,
  AlertCircle,
  Award,
  Calendar,
  MapPin,
  Tag,
  DollarSign,
  Mic
} from 'lucide-react';

const COMMON_CROPS = [
  { name: 'Tomato', category: 'Vegetables', defaultPrice: 2300, minPrice: 2000, img: '/images/crops/tomato.jpg' },
  { name: 'Basmati Rice', category: 'Cereals', defaultPrice: 3800, minPrice: 3500, img: '/images/crops/rice.jpg' },
  { name: 'Wheat (Sharbati)', category: 'Cereals', defaultPrice: 2600, minPrice: 2400, img: '/images/crops/wheat.jpg' },
  { name: 'Red Onion', category: 'Vegetables', defaultPrice: 1900, minPrice: 1700, img: '/images/crops/onion.jpg' },
  { name: 'Cotton', category: 'Cash Crops', defaultPrice: 7200, minPrice: 6800, img: '/images/crops/cotton.jpg' },
  { name: 'Sugarcane', category: 'Cash Crops', defaultPrice: 380, minPrice: 350, img: '/images/crops/sugarcane.jpg' },
  { name: 'Maize / Corn', category: 'Cereals', defaultPrice: 2150, minPrice: 1950, img: '/images/crops/maize.jpg' },
  { name: 'Potato (Kufri)', category: 'Vegetables', defaultPrice: 1650, minPrice: 1450, img: '/images/crops/potato.jpg' },
  { name: 'Groundnut', category: 'Oilseeds', defaultPrice: 6500, minPrice: 6000, img: '/images/crops/groundnut.jpg' }
];

const CreateListing = () => {
  const { user } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const [cropName, setCropName] = useState('');
  const [category, setCategory] = useState('Vegetables');
  const [quantity, setQuantity] = useState('');
  const [unit, setUnit] = useState('quintal');
  const [quality, setQuality] = useState('Grade A');
  const [expectedPrice, setExpectedPrice] = useState('');
  const [minimumPrice, setMinimumPrice] = useState('');
  const [harvestDate, setHarvestDate] = useState(new Date().toISOString().split('T')[0]);
  const [allowPartialSales, setAllowPartialSales] = useState(false);
  const [description, setDescription] = useState('');
  const [location, setLocation] = useState(user?.location || '');
  const [imageUrl, setImageUrl] = useState('');
  const [previewImage, setPreviewImage] = useState('');

  const [loading, setLoading] = useState(false);
  const [uploadingImage, setUploadingImage] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);

  const handleSelectPreset = (crop) => {
    setCropName(crop.name);
    setCategory(crop.category);
    setExpectedPrice(crop.defaultPrice.toString());
    setMinimumPrice(crop.minPrice.toString());
    setImageUrl(crop.img);
    setPreviewImage(crop.img);
  };

  const handleImageFileChange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setUploadingImage(true);
    try {
      const res = await listingService.uploadImage(file);
      setImageUrl(res.image_url);
      setPreviewImage(res.image_url);
    } catch (err) {
      console.error('Image upload failed, using default', err);
      setError('Image upload failed. Using default crop illustration.');
    } finally {
      setUploadingImage(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    const exp = parseFloat(expectedPrice);
    const min = parseFloat(minimumPrice);
    const qty = parseFloat(quantity);

    if (isNaN(exp) || isNaN(min) || isNaN(qty) || qty <= 0 || exp <= 0 || min <= 0) {
      setError('Please enter valid positive numbers for quantity and prices');
      return;
    }

    if (min > exp) {
      setError('Minimum acceptable floor price cannot exceed expected price');
      return;
    }

    setLoading(true);

    try {
      const payload = {
        crop_name: cropName,
        category,
        quantity: qty,
        allow_partial_sales: allowPartialSales,
        unit,
        quality,
        expected_price: exp,
        minimum_price: min,
        harvest_date: harvestDate,
        description,
        location,
        image_url: imageUrl
      };

      const res = await listingService.createListing(payload);
      setSuccess(true);
      setTimeout(() => {
        navigate(`/farmer/bidding/${res.id}`);
      }, 1500);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to publish crop listing');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* Header */}
      <div className="bg-white p-6 rounded-2xl border border-earth-border shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-black text-gray-900 flex items-center gap-2">
            <Sprout className="w-6 h-6 text-forest" />
            {t('dashboard.list_crop')}
          </h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Create an auction-ready produce listing to receive competitive bids from buyers across India
          </p>
        </div>

        <div className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-forest-50 border border-forest-200 text-forest text-xs font-bold">
          <Award className="w-4 h-4 text-harvest" />
          Earn +20 Loyalty Points on publish!
        </div>
      </div>

      {/* Preset Common Crops Picker */}
      <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm">
        <label className="block text-xs font-bold text-gray-700 mb-2">Quick Select Common Crops</label>
        <div className="flex gap-2 overflow-x-auto pb-1 text-xs">
          {COMMON_CROPS.map((crop) => (
            <button
              key={crop.name}
              type="button"
              onClick={() => handleSelectPreset(crop)}
              className={`px-3 py-1.5 rounded-xl border flex items-center gap-1.5 whitespace-nowrap transition-all ${
                cropName === crop.name
                  ? 'bg-forest text-white border-forest font-bold shadow-sm'
                  : 'bg-earth-subtle/50 text-gray-700 border-gray-200 hover:bg-gray-100'
              }`}
            >
              <span>{crop.name}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Main Listing Form */}
      <form onSubmit={handleSubmit} className="bg-white p-6 rounded-2xl border border-earth-border shadow-sm space-y-5 text-xs">
        {error && (
          <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {success && (
          <div className="p-3.5 rounded-xl bg-green-50 border border-green-200 text-green-800 font-bold flex items-center gap-2">
            <CheckCircle2 className="w-5 h-5 text-green-600" />
            <span>Listing published successfully! +20 Loyalty Points credited to your account. Redirecting to auction room...</span>
          </div>
        )}

        {/* Crop Name & Category */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="font-bold text-gray-700">Crop Produce Name</label>
              <VoiceFieldButton
                value={cropName}
                onTranscriptChange={(val) => setCropName(val)}
                label="Crop Name"
              />
            </div>
            <input
              type="text"
              required
              value={cropName}
              onChange={(e) => setCropName(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest text-xs font-medium"
              placeholder="e.g. Tomato, Basmati Rice"
            />
          </div>

          <div>
            <label className="block font-bold text-gray-700 mb-1">Crop Category</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-gray-300 bg-white focus:outline-none focus:ring-1 focus:ring-forest text-xs font-medium"
            >
              <option value="Vegetables">Vegetables</option>
              <option value="Cereals">Cereals</option>
              <option value="Pulses">Pulses</option>
              <option value="Fruits">Fruits</option>
              <option value="Cash Crops">Cash Crops</option>
              <option value="Oilseeds">Oilseeds</option>
              <option value="Spices">Spices</option>
            </select>
          </div>
        </div>

        {/* Quantity, Unit & Quality Grade */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="font-bold text-gray-700">Total Quantity Available</label>
              <VoiceFieldButton
                value={quantity}
                onTranscriptChange={(val) => setQuantity(val.replace(/[^\d.]/g, ''))}
                label="Quantity"
              />
            </div>
            <input
              type="number"
              step="0.1"
              required
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest text-xs font-medium"
              placeholder="e.g. 20"
            />
          </div>

          <div>
            <label className="block font-bold text-gray-700 mb-1">Unit of Measurement</label>
            <select
              value={unit}
              onChange={(e) => setUnit(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-gray-300 bg-white focus:outline-none focus:ring-1 focus:ring-forest text-xs font-medium"
            >
              <option value="quintal">Quintal (100 kg)</option>
              <option value="tonne">Tonne (1,000 kg)</option>
              <option value="kg">Kilogram (kg)</option>
            </select>
          </div>

          <div>
            <label className="block font-bold text-gray-700 mb-1">Crop Quality & Grading</label>
            <select
              value={quality}
              onChange={(e) => setQuality(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-gray-300 bg-white focus:outline-none focus:ring-1 focus:ring-forest text-xs font-medium"
            >
              <option value="Grade A">Grade A (Export / Top Quality)</option>
              <option value="Grade B">Grade B (Standard Market Grade)</option>
              <option value="Grade C">Grade C (Processing Grade)</option>
              <option value="Organic Certified">Organic Certified</option>
            </select>
          </div>
        </div>

        {/* Pricing Fields */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 p-4 rounded-xl bg-forest-50/50 border border-forest-100">
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="font-bold text-forest">
                Minimum Floor Price (₹ per {unit})
              </label>
              <VoiceFieldButton
                value={minimumPrice}
                onTranscriptChange={(val) => setMinimumPrice(val.replace(/[^\d.]/g, ''))}
                label="Floor Price"
              />
            </div>
            <p className="text-[10px] text-gray-500 mb-1">The system will reject any bid lower than this amount.</p>
            <div className="relative">
              <span className="absolute left-3 top-2.5 text-gray-400 font-bold">₹</span>
              <input
                type="number"
                step="10"
                required
                value={minimumPrice}
                onChange={(e) => setMinimumPrice(e.target.value)}
                className="w-full pl-7 pr-3 py-2 rounded-xl border border-gray-300 bg-white focus:outline-none focus:ring-1 focus:ring-forest text-xs font-bold text-forest"
                placeholder="e.g. 2000"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="font-bold text-forest">
                Expected Target Price (₹ per {unit})
              </label>
              <VoiceFieldButton
                value={expectedPrice}
                onTranscriptChange={(val) => setExpectedPrice(val.replace(/[^\d.]/g, ''))}
                label="Target Price"
              />
            </div>
            <p className="text-[10px] text-gray-500 mb-1">Your target price to encourage competitive buyer bidding.</p>
            <div className="relative">
              <span className="absolute left-3 top-2.5 text-gray-400 font-bold">₹</span>
              <input
                type="number"
                step="10"
                required
                value={expectedPrice}
                onChange={(e) => setExpectedPrice(e.target.value)}
                className="w-full pl-7 pr-3 py-2 rounded-xl border border-gray-300 bg-white focus:outline-none focus:ring-1 focus:ring-forest text-xs font-bold text-gray-900"
                placeholder="e.g. 2300"
              />
            </div>
          </div>
        </div>

        {/* Harvest Date & Pickup Location */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block font-bold text-gray-700 mb-1">Harvest / Availability Date</label>
            <div className="relative">
              <input
                type="date"
                required
                value={harvestDate}
                onChange={(e) => setHarvestDate(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest text-xs"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="font-bold text-gray-700">Farm / Mandi Pickup Location</label>
              <VoiceFieldButton
                value={location}
                onTranscriptChange={(val) => setLocation(val)}
                label="Pickup Location"
              />
            </div>
            <input
              type="text"
              required
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest text-xs"
              placeholder="e.g. Kolar APMC Yard, Karnataka"
            />
          </div>
        </div>

        {/* Partial Quantity Sales Toggle */}
        <label className="flex items-start gap-2.5 p-3.5 rounded-xl border border-earth-border bg-earth-subtle/40 cursor-pointer">
          <input
            type="checkbox"
            checked={allowPartialSales}
            onChange={(e) => setAllowPartialSales(e.target.checked)}
            className="mt-0.5 w-4 h-4 accent-forest rounded"
          />
          <div>
            <span className="font-bold text-gray-900 block">Allow Partial Quantity Sales</span>
            <span className="text-[11px] text-gray-500">
              Let buyers bid for smaller portions of this lot (remaining quantity stays open until sold out).
            </span>
          </div>
        </label>

        {/* Description */}
        <div>
          <div className="flex items-center justify-between mb-1">
            <label className="font-bold text-gray-700">Produce Description & Special Notes</label>
            <VoiceFieldButton
              value={description}
              onTranscriptChange={(val) => setDescription(val)}
              label="Description"
            />
          </div>
          <textarea
            rows="3"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest text-xs leading-relaxed"
            placeholder="Describe harvest method, moisture level, packing condition, etc."
          ></textarea>
        </div>

        {/* Produce Image Upload & Preview */}
        <div>
          <label className="block font-bold text-gray-700 mb-1">Produce Photo</label>
          <div className="flex items-center gap-4">
            <div className="w-24 h-24 rounded-xl border border-gray-200 overflow-hidden bg-gray-50 flex items-center justify-center flex-shrink-0">
              {previewImage ? (
                <img src={previewImage} alt="Crop preview" className="w-full h-full object-cover" />
              ) : (
                <Sprout className="w-8 h-8 text-gray-300" />
              )}
            </div>

            <div className="space-y-1.5 flex-1">
              <input
                type="file"
                accept="image/*"
                onChange={handleImageFileChange}
                className="text-xs file:mr-3 file:py-2 file:px-3.5 file:rounded-xl file:border-0 file:text-xs file:font-bold file:bg-forest file:text-white hover:file:bg-forest-light cursor-pointer"
              />
              <p className="text-[10px] text-gray-500">
                Upload clear image of harvest or crate packing (PNG, JPG up to 5MB).
              </p>
            </div>
          </div>
        </div>

        {/* Submit Button */}
        <div className="pt-3 border-t border-gray-100 flex items-center justify-end gap-3">
          <button
            type="button"
            onClick={() => navigate('/farmer/dashboard')}
            className="px-4 py-2.5 rounded-xl text-xs font-semibold text-gray-600 hover:bg-gray-100"
          >
            {t('common.cancel')}
          </button>

          <button
            type="submit"
            disabled={loading || uploadingImage}
            className="px-6 py-2.5 rounded-xl bg-forest text-white font-bold text-xs hover:bg-forest-light transition-all shadow-md disabled:opacity-50"
          >
            {loading ? 'Publishing & Broadcasting...' : 'Publish Listing & Start Live Auction'}
          </button>
        </div>
      </form>
    </div>
  );
};

export default CreateListing;
