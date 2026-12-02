import React, { useState, useEffect } from 'react';
import {
  X,
  Upload,
  Plus,
  Trash2,
  AlertCircle,
  Wrench,
  Calendar,
  MapPin,
  DollarSign,
  CheckCircle2
} from 'lucide-react';
import {
  equipmentService,
  EQUIPMENT_CATEGORIES,
  EQUIPMENT_CONDITIONS
} from '../../services/equipmentService';
import VoiceFieldButton from '../voice/VoiceFieldButton';
import { useLanguage } from '../../i18n';

export default function EquipmentFormModal({
  isOpen,
  onClose,
  onSaved,
  initialEquipment = null,
  defaultLocation = ''
}) {
  const { currentLang } = useLanguage();
  const isEditing = Boolean(initialEquipment?.id);

  const [name, setName] = useState('');
  const [category, setCategory] = useState('Tractors & Machinery');
  const [brand, setBrand] = useState('');
  const [modelName, setModelName] = useState('');
  const [manufacturingYear, setManufacturingYear] = useState('');
  const [condition, setCondition] = useState('Good');
  const [description, setDescription] = useState('');
  const [specificationsText, setSpecificationsText] = useState('');
  const [photos, setPhotos] = useState([]);
  const [photoUrlInput, setPhotoUrlInput] = useState('');
  const [uploadingPhoto, setUploadingPhoto] = useState(false);

  const [listingMode, setListingMode] = useState('BOTH');
  const [hourlyRate, setHourlyRate] = useState('');
  const [dailyRate, setDailyRate] = useState('');
  const [weeklyRate, setWeeklyRate] = useState('');
  const [sellingPrice, setSellingPrice] = useState('');
  const [deliveryCharge, setDeliveryCharge] = useState('0');
  const [stockQuantity, setStockQuantity] = useState('1');
  const [rewardPointsAccepted, setRewardPointsAccepted] = useState('500');
  const [discountPercentage, setDiscountPercentage] = useState('0');

  const [availableFrom, setAvailableFrom] = useState('');
  const [availableTo, setAvailableTo] = useState('');
  const [availabilityStatus, setAvailabilityStatus] = useState('AVAILABLE');
  const [location, setLocation] = useState(defaultLocation || '');
  const [serviceAreas, setServiceAreas] = useState('');

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!isOpen) return;
    setError('');
    if (initialEquipment) {
      setName(initialEquipment.name || '');
      setCategory(initialEquipment.category || 'Tractors & Machinery');
      setBrand(initialEquipment.brand || '');
      setModelName(initialEquipment.model_name || '');
      setManufacturingYear(initialEquipment.manufacturing_year ? String(initialEquipment.manufacturing_year) : '');
      setCondition(initialEquipment.condition || 'Good');
      setDescription(initialEquipment.description || '');
      if (initialEquipment.specifications_text) {
        setSpecificationsText(initialEquipment.specifications_text);
      } else if (initialEquipment.specifications) {
        const lines = Object.entries(initialEquipment.specifications).map(([k, v]) => `${k}: ${v}`);
        setSpecificationsText(lines.join('\n'));
      } else {
        setSpecificationsText('');
      }
      const existingPhotos = Array.isArray(initialEquipment.photos) && initialEquipment.photos.length > 0
        ? initialEquipment.photos
        : (initialEquipment.image_url ? [initialEquipment.image_url] : []);
      setPhotos(existingPhotos);
      setListingMode(initialEquipment.listing_mode || 'BOTH');
      setHourlyRate(initialEquipment.hourly_rate ? String(initialEquipment.hourly_rate) : '');
      setDailyRate(initialEquipment.daily_rate ? String(initialEquipment.daily_rate) : '');
      setWeeklyRate(initialEquipment.weekly_rate ? String(initialEquipment.weekly_rate) : '');
      setSellingPrice(initialEquipment.selling_price ? String(initialEquipment.selling_price) : '');
      setDeliveryCharge(initialEquipment.delivery_charge != null ? String(initialEquipment.delivery_charge) : '0');
      setStockQuantity(initialEquipment.stock_quantity != null ? String(initialEquipment.stock_quantity) : '1');
      setRewardPointsAccepted(initialEquipment.reward_points_accepted != null ? String(initialEquipment.reward_points_accepted) : '500');
      setDiscountPercentage(initialEquipment.discount_percentage != null ? String(initialEquipment.discount_percentage) : '0');
      setAvailableFrom(initialEquipment.available_from || '');
      setAvailableTo(initialEquipment.available_to || '');
      setAvailabilityStatus(initialEquipment.availability_status || 'AVAILABLE');
      setLocation(initialEquipment.location || defaultLocation || '');
      setServiceAreas(initialEquipment.service_areas || '');
    } else {
      setName('');
      setCategory('Tractors & Machinery');
      setBrand('');
      setModelName('');
      setManufacturingYear('');
      setCondition('Good');
      setDescription('');
      setSpecificationsText('');
      setPhotos([]);
      setPhotoUrlInput('');
      setListingMode('BOTH');
      setHourlyRate('');
      setDailyRate('');
      setWeeklyRate('');
      setSellingPrice('');
      setDeliveryCharge('0');
      setStockQuantity('1');
      setRewardPointsAccepted('500');
      setDiscountPercentage('0');
      setAvailableFrom('');
      setAvailableTo('');
      setAvailabilityStatus('AVAILABLE');
      setLocation(defaultLocation || '');
      setServiceAreas('');
    }
  }, [isOpen, initialEquipment, defaultLocation]);

  if (!isOpen) return null;

  const handlePhotoUpload = async (e) => {
    const files = Array.from(e.target.files || []);
    if (!files.length) return;
    setUploadingPhoto(true);
    setError('');
    try {
      const uploadedUrls = [];
      for (const file of files) {
        const res = await equipmentService.uploadPhoto(file);
        if (res.image_url) uploadedUrls.push(res.image_url);
      }
      setPhotos((prev) => [...prev, ...uploadedUrls]);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to upload equipment photograph');
    } finally {
      setUploadingPhoto(false);
    }
  };

  const handleAddPhotoUrl = () => {
    const trimmed = photoUrlInput.trim();
    if (!trimmed) return;
    setPhotos((prev) => (prev.includes(trimmed) ? prev : [...prev, trimmed]));
    setPhotoUrlInput('');
  };

  const parseSpecifications = (raw) => {
    const trimmed = (raw || '').trim();
    if (!trimmed) return { specs: null, specsText: null };
    const dict = {};
    trimmed.split('\n').forEach((line) => {
      const idx = line.indexOf(':');
      if (idx > 0) {
        const k = line.slice(0, idx).trim();
        const v = line.slice(idx + 1).trim();
        if (k && v) dict[k] = v;
      }
    });
    if (Object.keys(dict).length > 0) {
      return { specs: dict, specsText: trimmed };
    }
    return { specs: null, specsText: trimmed };
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!name.trim()) {
      setError('Please enter the equipment name.');
      return;
    }
    if (!location.trim()) {
      setError('Please enter equipment location.');
      return;
    }

    const needRent = listingMode === 'RENT' || listingMode === 'BOTH';
    const needSale = listingMode === 'SALE' || listingMode === 'BOTH';
    const hr = hourlyRate ? parseFloat(hourlyRate) : null;
    const dr = dailyRate ? parseFloat(dailyRate) : null;
    const wr = weeklyRate ? parseFloat(weeklyRate) : null;
    const sp = sellingPrice ? parseFloat(sellingPrice) : null;

    if (needRent && !(hr > 0 || dr > 0 || wr > 0)) {
      setError('Rental listings require at least one positive rate (hourly, daily, or weekly).');
      return;
    }
    if (needSale && !(sp > 0)) {
      setError('Sale listings require a positive selling price.');
      return;
    }
    if (availableFrom && availableTo && availableTo < availableFrom) {
      setError('Availability end date cannot be earlier than start date.');
      return;
    }

    const { specs, specsText } = parseSpecifications(specificationsText);

    const payload = {
      name: name.trim(),
      category,
      brand: brand.trim() || undefined,
      model_name: modelName.trim() || undefined,
      manufacturing_year: manufacturingYear ? parseInt(manufacturingYear, 10) : undefined,
      description: description.trim() || undefined,
      condition,
      specifications: specs || undefined,
      specifications_text: specsText || undefined,
      photos,
      image_url: photos[0] || undefined,
      listing_mode: listingMode,
      hourly_rate: hr || undefined,
      daily_rate: dr || undefined,
      weekly_rate: wr || undefined,
      selling_price: sp || undefined,
      delivery_charge: parseFloat(deliveryCharge) || 0,
      stock_quantity: Math.max(0, parseInt(stockQuantity || '1', 10)),
      reward_points_accepted: Math.max(0, parseInt(rewardPointsAccepted || '0', 10)),
      discount_percentage: Math.min(90, Math.max(0, parseFloat(discountPercentage) || 0)),
      available_from: availableFrom || undefined,
      available_to: availableTo || undefined,
      availability_status: availabilityStatus,
      location: location.trim(),
      service_areas: serviceAreas.trim() || location.trim()
    };

    setSaving(true);
    try {
      const saved = isEditing
        ? await equipmentService.updateEquipment(initialEquipment.id, payload)
        : await equipmentService.createEquipment(payload);
      if (onSaved) onSaved(saved);
      onClose();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save equipment listing');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4 backdrop-blur-xs overflow-y-auto">
      <div className="bg-white rounded-2xl max-w-3xl w-full max-h-[92vh] overflow-y-auto p-6 shadow-2xl border border-earth-border space-y-5 my-4">
        <div className="flex justify-between items-start border-b border-gray-100 pb-3">
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-forest flex items-center gap-1">
              <Wrench className="w-3.5 h-3.5" />
              {isEditing ? 'Update Owner Equipment Listing' : 'Publish Real Farm Equipment'}
            </span>
            <h2 className="text-lg font-black text-gray-900 mt-0.5">
              {isEditing ? `Edit: ${initialEquipment.name}` : 'Add Your Equipment'}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4 text-xs">
          {/* Core details */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="font-bold text-gray-700">Equipment Name *</label>
                <VoiceFieldButton language={currentLang} label="Equipment Name" onTranscriptChange={setName} />
              </div>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
                placeholder="e.g. Mahindra 575 DI Tractor 45 HP"
              />
            </div>

            <div>
              <label className="block font-bold text-gray-700 mb-1">Category *</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white focus:outline-none focus:ring-1 focus:ring-forest"
              >
                {EQUIPMENT_CATEGORIES.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block font-bold text-gray-700 mb-1">Brand</label>
              <input
                type="text"
                value={brand}
                onChange={(e) => setBrand(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300"
                placeholder="e.g. Mahindra, John Deere, Kubota"
              />
            </div>

            <div>
              <label className="block font-bold text-gray-700 mb-1">Model Name / Number</label>
              <input
                type="text"
                value={modelName}
                onChange={(e) => setModelName(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300"
                placeholder="e.g. 575 DI XP Plus"
              />
            </div>

            <div>
              <label className="block font-bold text-gray-700 mb-1">Manufacturing Year</label>
              <input
                type="number"
                min="1950"
                max="2030"
                value={manufacturingYear}
                onChange={(e) => setManufacturingYear(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300"
                placeholder="e.g. 2023"
              />
            </div>

            <div>
              <label className="block font-bold text-gray-700 mb-1">Condition *</label>
              <select
                value={condition}
                onChange={(e) => setCondition(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white"
              >
                {EQUIPMENT_CONDITIONS.map((cond) => (
                  <option key={cond} value={cond}>{cond}</option>
                ))}
              </select>
            </div>
          </div>

          {/* Rent / Sale / Both selection */}
          <div className="p-3.5 rounded-xl bg-forest-50/70 border border-forest-100 space-y-3">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <label className="font-bold text-forest flex items-center gap-1.5">
                <DollarSign className="w-4 h-4" />
                Listing Type (Rent / Sale / Both) *
              </label>
              <div className="inline-flex rounded-xl bg-white border border-gray-200 p-0.5">
                {[
                  { id: 'RENT', label: 'Rent Only' },
                  { id: 'SALE', label: 'Sale Only' },
                  { id: 'BOTH', label: 'Rent & Sale' }
                ].map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setListingMode(opt.id)}
                    className={`px-3 py-1 rounded-lg font-bold transition-all ${
                      listingMode === opt.id ? 'bg-forest text-white shadow-xs' : 'text-gray-600 hover:bg-gray-50'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
              {(listingMode === 'RENT' || listingMode === 'BOTH') && (
                <>
                  <div>
                    <label className="block font-semibold text-gray-700 mb-1">Hourly Rate (₹/hr)</label>
                    <input
                      type="number"
                      min="0"
                      step="1"
                      value={hourlyRate}
                      onChange={(e) => setHourlyRate(e.target.value)}
                      className="w-full px-2.5 py-1.5 rounded-lg border border-gray-300 bg-white"
                      placeholder="e.g. 600"
                    />
                  </div>
                  <div>
                    <label className="block font-semibold text-gray-700 mb-1">Daily Rate (₹/day)</label>
                    <input
                      type="number"
                      min="0"
                      step="1"
                      value={dailyRate}
                      onChange={(e) => setDailyRate(e.target.value)}
                      className="w-full px-2.5 py-1.5 rounded-lg border border-gray-300 bg-white"
                      placeholder="e.g. 2800"
                    />
                  </div>
                  <div>
                    <label className="block font-semibold text-gray-700 mb-1">Weekly Rate (₹/wk)</label>
                    <input
                      type="number"
                      min="0"
                      step="1"
                      value={weeklyRate}
                      onChange={(e) => setWeeklyRate(e.target.value)}
                      className="w-full px-2.5 py-1.5 rounded-lg border border-gray-300 bg-white"
                      placeholder="e.g. 16500"
                    />
                  </div>
                </>
              )}

              {(listingMode === 'SALE' || listingMode === 'BOTH') && (
                <div>
                  <label className="block font-semibold text-gray-700 mb-1">Selling Price (₹) *</label>
                  <input
                    type="number"
                    min="0"
                    step="1"
                    value={sellingPrice}
                    onChange={(e) => setSellingPrice(e.target.value)}
                    className="w-full px-2.5 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. 485000"
                  />
                </div>
              )}

              <div>
                <label className="block font-semibold text-gray-700 mb-1">Delivery Charge (₹)</label>
                <input
                  type="number"
                  min="0"
                  step="1"
                  value={deliveryCharge}
                  onChange={(e) => setDeliveryCharge(e.target.value)}
                  className="w-full px-2.5 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="0"
                />
              </div>

              <div>
                <label className="block font-semibold text-gray-700 mb-1">Units / Stock</label>
                <input
                  type="number"
                  min="0"
                  value={stockQuantity}
                  onChange={(e) => setStockQuantity(e.target.value)}
                  className="w-full px-2.5 py-1.5 rounded-lg border border-gray-300 bg-white"
                />
              </div>

              {(listingMode === 'SALE' || listingMode === 'BOTH') && (
                <>
                  <div>
                    <label className="block font-semibold text-gray-700 mb-1">Discount (%)</label>
                    <input
                      type="number"
                      min="0"
                      max="90"
                      value={discountPercentage}
                      onChange={(e) => setDiscountPercentage(e.target.value)}
                      className="w-full px-2.5 py-1.5 rounded-lg border border-gray-300 bg-white"
                    />
                  </div>
                  <div>
                    <label className="block font-semibold text-gray-700 mb-1">Max Loyalty Points</label>
                    <input
                      type="number"
                      min="0"
                      value={rewardPointsAccepted}
                      onChange={(e) => setRewardPointsAccepted(e.target.value)}
                      className="w-full px-2.5 py-1.5 rounded-lg border border-gray-300 bg-white"
                    />
                  </div>
                </>
              )}
            </div>
          </div>

          {/* Location, Service Areas & Availability */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="font-bold text-gray-700 flex items-center gap-1">
                  <MapPin className="w-3.5 h-3.5 text-forest" /> Location (Village/Taluk/District) *
                </label>
                <VoiceFieldButton language={currentLang} label="Location" onTranscriptChange={setLocation} />
              </div>
              <input
                type="text"
                required
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300"
                placeholder="e.g. Kolar, Karnataka"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="font-bold text-gray-700">Service Areas / Delivery Radius</label>
                <VoiceFieldButton language={currentLang} label="Service Areas" onTranscriptChange={setServiceAreas} />
              </div>
              <input
                type="text"
                value={serviceAreas}
                onChange={(e) => setServiceAreas(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300"
                placeholder="e.g. Kolar, Malur, Mulbagal (up to 40 km)"
              />
            </div>

            <div>
              <label className="block font-bold text-gray-700 mb-1 flex items-center gap-1">
                <Calendar className="w-3.5 h-3.5 text-forest" /> Available From
              </label>
              <input
                type="date"
                value={availableFrom}
                onChange={(e) => setAvailableFrom(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300"
              />
            </div>

            <div>
              <label className="block font-bold text-gray-700 mb-1">Available To</label>
              <input
                type="date"
                value={availableTo}
                onChange={(e) => setAvailableTo(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300"
              />
            </div>
          </div>

          {/* Description & Specs */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="font-bold text-gray-700">Description</label>
                <VoiceFieldButton language={currentLang} label="Description" onTranscriptChange={setDescription} />
              </div>
              <textarea
                rows={3}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300"
                placeholder="Condition, maintenance history, operator inclusion, fuel policy..."
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="font-bold text-gray-700">Technical Specifications (Key: Value per line)</label>
                <VoiceFieldButton language={currentLang} label="Technical Specs" onTranscriptChange={setSpecificationsText} />
              </div>
              <textarea
                rows={3}
                value={specificationsText}
                onChange={(e) => setSpecificationsText(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300 font-mono text-[11px]"
                placeholder={"Engine Power: 45 HP\nDrive Type: 4WD\nPTO Speed: 540 RPM"}
              />
            </div>
          </div>

          {/* Equipment Photographs */}
          <div className="p-3.5 rounded-xl border border-dashed border-gray-300 bg-gray-50/70 space-y-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-bold text-gray-700">Equipment Photographs</span>
              <label className="px-3 py-1.5 rounded-lg bg-forest text-white font-bold cursor-pointer hover:bg-forest-light inline-flex items-center gap-1.5">
                <Upload className="w-3.5 h-3.5" />
                <span>{uploadingPhoto ? 'Uploading...' : 'Upload Photo(s)'}</span>
                <input
                  type="file"
                  accept="image/*"
                  multiple
                  onChange={handlePhotoUpload}
                  className="hidden"
                />
              </label>
            </div>

            <div className="flex gap-2">
              <input
                type="text"
                value={photoUrlInput}
                onChange={(e) => setPhotoUrlInput(e.target.value)}
                className="flex-1 px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                placeholder="Or paste photo URL (/uploads/... or https://...)"
              />
              <button
                type="button"
                onClick={handleAddPhotoUrl}
                className="px-3 py-1.5 rounded-lg border border-forest text-forest font-bold hover:bg-forest-50 inline-flex items-center gap-1"
              >
                <Plus className="w-3.5 h-3.5" /> Add URL
              </button>
            </div>

            {photos.length > 0 && (
              <div className="flex flex-wrap gap-2 pt-1">
                {photos.map((url, idx) => (
                  <div key={`${url}-${idx}`} className="relative w-20 h-16 rounded-lg overflow-hidden border border-gray-200 bg-white">
                    <img src={url} alt={`Equipment ${idx + 1}`} className="w-full h-full object-cover" />
                    <button
                      type="button"
                      onClick={() => setPhotos((prev) => prev.filter((_, i) => i !== idx))}
                      className="absolute top-0.5 right-0.5 w-5 h-5 rounded-full bg-red-600 text-white flex items-center justify-center shadow"
                      title="Remove photo"
                    >
                      <Trash2 className="w-3 h-3" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="flex justify-end gap-2 pt-2 border-t border-gray-100">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-xl border border-gray-300 font-semibold text-gray-700 hover:bg-gray-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving || uploadingPhoto}
              className="px-5 py-2 rounded-xl bg-forest text-white font-bold hover:bg-forest-light transition-all disabled:opacity-50 inline-flex items-center gap-1.5 shadow-sm"
            >
              <CheckCircle2 className="w-4 h-4" />
              <span>{saving ? 'Saving...' : isEditing ? 'Save Listing Changes' : 'Publish Equipment'}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
