import React, { useState, useEffect, useMemo } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import api from '../../services/api';
import { marketService } from '../../services/marketService';
import { authService } from '../../services/authService';
import MarketLocationSelector from '../../components/market/MarketLocationSelector';
import SearchableDropdown from '../../components/market/SearchableDropdown';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  CartesianGrid
} from 'recharts';
import {
  TrendingUp,
  Database,
  Calculator,
  Upload,
  CheckCircle2,
  AlertCircle,
  MapPin,
  Store,
  Calendar,
  ArrowRight,
  AlertTriangle
} from 'lucide-react';

const DEFAULT_QUICK_CROPS = ['Tomato', 'Basmati Rice', 'Wheat', 'Onion', 'Cotton'];

const stripPrivateCoordinates = (loc) => {
  if (!loc) return null;
  const { coordinates, ...rest } = loc;
  return rest;
};

const MarketIntelligence = () => {
  const { user, updateUser } = useAuth();
  const { t } = useLanguage();

  const storageKey = `agriconnect_mi_location_${user?.user_id || user?.id || 'guest'}`;

  const [prices, setPrices] = useState([]);
  const [selectedCrop, setSelectedCrop] = useState('Tomato');
  const [catalogCrops, setCatalogCrops] = useState([]);
  const [loading, setLoading] = useState(true);

  // Location & Nearby Mandis State
  const [activeLocation, setActiveLocation] = useState(() => {
    try {
      const saved = localStorage.getItem(storageKey);
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [locationIntel, setLocationIntel] = useState(null);
  const [nearbyMandisResult, setNearbyMandisResult] = useState(null);
  const [loadingNearby, setLoadingNearby] = useState(false);

  // AI Recommendation State
  const [recQuantity, setRecQuantity] = useState('20');
  const [recDistance, setRecDistance] = useState('40');
  const [recTransportRate, setRecTransportRate] = useState('2.5');
  const [recOtherCosts, setRecOtherCosts] = useState('400');
  const [recommendation, setRecommendation] = useState(null);
  const [recUnavailableMsg, setRecUnavailableMsg] = useState('');
  const [computingRec, setComputingRec] = useState(false);

  // CSV Fallback Upload State
  const [csvUploadSuccess, setCsvUploadSuccess] = useState('');

  // Load catalog crops & separately saved Market Intelligence location preference
  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const cat = await marketService.getLocationCatalog();
        if (mounted && Array.isArray(cat.available_crops)) {
          setCatalogCrops(cat.available_crops);
        }
      } catch {
        // ignore
      }
      if (user) {
        try {
          const pref = await marketService.getSavedLocationPreference();
          if (mounted && pref?.has_saved_preference && pref.state) {
            const restored = {
              selectionMode: pref.selection_mode || 'manual',
              isGpsVerified: Boolean(pref.is_gps_verified) && pref.selection_mode === 'gps',
              state: pref.state || '',
              district: pref.district || '',
              taluk: pref.taluk || '',
              village: pref.village || '',
              marketName: pref.market_name || '',
              displayAddress:
                pref.location_label ||
                [pref.market_name, pref.village, pref.taluk, pref.district, pref.state]
                  .filter(Boolean)
                  .join(', '),
              coordinates: null
            };
            setActiveLocation((prev) => prev || restored);
          }
        } catch {
          // fallback to localStorage silently
        }
      }
    })();
    return () => {
      mounted = false;
    };
  }, [user?.user_id, user?.id]);

  // Fetch market data & recommendation whenever crop or activeLocation changes
  useEffect(() => {
    fetchMarketData();
    handleComputeRecommendation();
  }, [
    selectedCrop,
    activeLocation?.state,
    activeLocation?.district,
    activeLocation?.marketName
  ]);

  const fetchMarketData = async () => {
    setLoading(true);
    try {
      if (activeLocation && activeLocation.state) {
        const intel = await marketService.getLocationIntelligence({
          cropName: selectedCrop || undefined,
          state: activeLocation.state,
          district: activeLocation.district || undefined,
          marketName: activeLocation.marketName || undefined,
          taluk: activeLocation.taluk || undefined,
          village: activeLocation.village || undefined
        });
        setLocationIntel(intel);
        setPrices(intel.records || []);
      } else {
        setLocationIntel(null);
        const res = await api.get('/market-prices', {
          params: {
            crop_name: selectedCrop || undefined
          }
        });
        setPrices(res.data || []);
      }
    } catch (err) {
      console.error('Failed loading market prices:', err);
      setPrices([]);
    } finally {
      setLoading(false);
    }
  };

  const handleComputeRecommendation = async (e) => {
    e?.preventDefault();
    setComputingRec(true);
    setRecUnavailableMsg('');
    try {
      const payload = {
        crop_name: selectedCrop,
        quantity: parseFloat(recQuantity) || 20,
        farmer_location:
          activeLocation?.displayAddress || user?.location || 'India',
        estimated_distance_km: parseFloat(recDistance) || 40,
        transport_rate_per_km_quintal: parseFloat(recTransportRate) || 2.5,
        other_costs: parseFloat(recOtherCosts) || 400
      };
      if (activeLocation?.state) {
        payload.state = activeLocation.state;
        if (activeLocation.district) payload.district = activeLocation.district;
        if (activeLocation.marketName) payload.market_name = activeLocation.marketName;
      }

      const res = await api.post('/market-prices/recommend', payload);
      setRecommendation(res.data);
    } catch (err) {
      if (err.response?.status === 404) {
        setRecommendation(null);
        setRecUnavailableMsg(
          err.response?.data?.detail ||
            `No verified price data exists for ${selectedCrop} at the selected market/location.`
        );
      } else {
        console.error(err);
      }
    } finally {
      setComputingRec(false);
    }
  };

  const handleApplyLocation = async (locationPayload, { updateProfile = false } = {}) => {
    setActiveLocation(locationPayload);

    // Persist Market Intelligence location separately (without raw GPS coordinates)
    const cleanForStorage = stripPrivateCoordinates(locationPayload);
    try {
      localStorage.setItem(storageKey, JSON.stringify(cleanForStorage));
    } catch {
      // ignore storage errors
    }

    if (user) {
      try {
        await marketService.saveLocationPreference({
          selection_mode: cleanForStorage.selectionMode || 'manual',
          is_gps_verified:
            Boolean(cleanForStorage.isGpsVerified) && cleanForStorage.selectionMode === 'gps',
          state: cleanForStorage.state || null,
          district: cleanForStorage.district || null,
          taluk: cleanForStorage.taluk || null,
          village: cleanForStorage.village || null,
          market_name: cleanForStorage.marketName || null,
          location_label: cleanForStorage.displayAddress || null
        });
      } catch (err) {
        console.warn('Could not persist location preference on server:', err);
      }

      // Only update farmer's saved profile address when explicitly opted-in
      if (updateProfile) {
        try {
          const profLabel = [
            cleanForStorage.village,
            cleanForStorage.taluk,
            cleanForStorage.district,
            cleanForStorage.state
          ]
            .filter(Boolean)
            .join(', ');
          const updated = await authService.updateProfile({
            location: profLabel || cleanForStorage.displayAddress || undefined,
            ...(user.role === 'FARMER'
              ? {
                  village: cleanForStorage.village || undefined,
                  taluk: cleanForStorage.taluk || undefined,
                  district: cleanForStorage.district || undefined,
                  state: cleanForStorage.state || undefined
                }
              : {})
          });
          updateUser(updated);
        } catch (err) {
          console.warn('Explicit profile address update failed:', err);
        }
      }
    }
  };

  const handleFindNearbyMandis = async ({
    state,
    district,
    cropName,
    latitude,
    longitude
  }) => {
    setLoadingNearby(true);
    try {
      const res = await marketService.findNearbyMandis({
        state,
        district,
        cropName: cropName || selectedCrop,
        latitude,
        longitude,
        limit: 18
      });
      setNearbyMandisResult(res);

      // If user has an active market or nearest mandi with actual measured distance, reflect real distance
      const matchedNearby = res?.mandis?.find(
        (m) =>
          m.coordinates_available &&
          m.distance_km != null &&
          (!activeLocation?.marketName ||
            m.market_name.toLowerCase() === activeLocation.marketName.toLowerCase())
      );
      if (matchedNearby && matchedNearby.distance_km > 0) {
        setRecDistance(String(matchedNearby.distance_km));
      }
    } catch (err) {
      console.error('Nearby mandis lookup failed:', err);
      setNearbyMandisResult({
        status: 'NO_MANDIS',
        message: 'Unable to query nearby mandis right now.',
        coordinates_used: false,
        mandis: []
      });
    } finally {
      setLoadingNearby(false);
    }
  };

  const handleSelectMandi = async (mandiItem) => {
    const nextLoc = {
      selectionMode: activeLocation?.selectionMode || 'manual',
      isGpsVerified:
        Boolean(activeLocation?.isGpsVerified) && activeLocation?.selectionMode === 'gps',
      state: mandiItem.state || activeLocation?.state || '',
      district: mandiItem.district || activeLocation?.district || '',
      taluk: activeLocation?.taluk || '',
      village: activeLocation?.village || '',
      marketName: mandiItem.market_name,
      displayAddress: [
        mandiItem.market_name,
        activeLocation?.village,
        activeLocation?.taluk,
        mandiItem.district || activeLocation?.district,
        mandiItem.state || activeLocation?.state
      ]
        .filter(Boolean)
        .join(', '),
      coordinates: activeLocation?.coordinates || null
    };

    if (mandiItem.coordinates_available && mandiItem.distance_km != null && mandiItem.distance_km > 0) {
      setRecDistance(String(mandiItem.distance_km));
    }

    await handleApplyLocation(nextLoc, { updateProfile: false });
  };

  const handleCsvUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);
    try {
      const res = await api.post('/market-prices/import-csv', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setCsvUploadSuccess(`Successfully imported ${res.data.records_imported} market records from CSV!`);
      fetchMarketData();
    } catch (err) {
      console.error('CSV import failed', err);
    }
  };

  // Build distance lookup from nearbyMandisResult (only real calculated distances)
  const distanceByMarket = useMemo(() => {
    const map = {};
    for (const m of nearbyMandisResult?.mandis || []) {
      if (m.coordinates_available && m.distance_km != null) {
        map[m.market_name.toLowerCase()] = m.distance_km;
      }
    }
    return map;
  }, [nearbyMandisResult]);

  // Chart data: show selected location records (or district comparison if single market selected with siblings)
  const chartSourceRecords = useMemo(() => {
    if (prices.length > 0) return prices;
    if (locationIntel?.district_records?.length > 0) return locationIntel.district_records;
    return [];
  }, [prices, locationIntel]);

  const chartData = chartSourceRecords.slice(0, 8).map((p) => ({
    market: p.market_name.replace('APMC', '').replace('Mandi', '').trim(),
    modal: p.modal_price,
    min: p.min_price,
    max: p.max_price
  }));

  const combinedCropOptions = useMemo(() => {
    const set = new Set(DEFAULT_QUICK_CROPS);
    for (const c of catalogCrops) set.add(c);
    return Array.from(set).sort();
  }, [catalogCrops]);

  const primaryRecord = prices[0] || null;
  const activeDistance =
    activeLocation?.marketName && distanceByMarket[activeLocation.marketName.toLowerCase()];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-gradient-to-r from-forest to-forest-light text-white p-6 sm:p-8 rounded-2xl shadow-lg relative overflow-hidden">
        <div className="max-w-3xl relative z-10">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-forest-900 text-harvest text-xs font-bold mb-3">
            <Database className="w-3.5 h-3.5" />
            Official Agmarknet & data.gov.in Intelligence
          </div>
          <h1 className="text-2xl sm:text-3xl font-black tracking-tight">
            {t('market.title')}
          </h1>
          <p className="text-xs sm:text-sm text-gray-200 mt-1 leading-relaxed">
            {t('market.subtitle')}. Access verified daily price benchmarks, find nearby mandis, and calculate your true net return after transportation.
          </p>
        </div>
      </div>

      {/* NEW: Two-Method Farmer Location Selector (Option A: GPS + Option B: Manual + Farmer Profile) */}
      <MarketLocationSelector
        user={user}
        selectedCrop={selectedCrop}
        activeLocation={activeLocation}
        onApplyLocation={handleApplyLocation}
        onFindNearbyMandis={handleFindNearbyMandis}
        nearbyMandisResult={nearbyMandisResult}
        loadingNearby={loadingNearby}
        onSelectNearbyMandi={handleSelectMandi}
      />

      {/* Filter and Crop Picker Bar */}
      <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm flex flex-col lg:flex-row lg:items-center justify-between gap-3 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-bold text-gray-600 flex-shrink-0">Crop:</span>
          {DEFAULT_QUICK_CROPS.map((c) => (
            <button
              key={c}
              type="button"
              onClick={() => setSelectedCrop(c)}
              className={`px-3 py-1.5 rounded-xl font-semibold transition-all whitespace-nowrap ${
                selectedCrop === c
                  ? 'bg-forest text-white font-bold shadow-sm'
                  : 'bg-earth-subtle text-gray-700 hover:bg-gray-200'
              }`}
            >
              {c}
            </button>
          ))}

          {combinedCropOptions.length > 5 && (
            <div className="w-48 sm:w-56">
              <SearchableDropdown
                id="mi-all-crops-select"
                value={selectedCrop}
                onChange={(val) => {
                  if (val) setSelectedCrop(val);
                }}
                options={combinedCropOptions}
                placeholder="Search all crops..."
                searchPlaceholder="Type crop name..."
                clearable={false}
              />
            </div>
          )}
        </div>

        {/* CSV Import Fallback Button */}
        <div className="flex items-center gap-2 self-end lg:self-auto">
          <label className="cursor-pointer px-3 py-1.5 rounded-xl border border-dashed border-forest text-forest hover:bg-forest-50 font-bold flex items-center gap-1.5 text-xs transition-colors">
            <Upload className="w-3.5 h-3.5" />
            Import CSV Fallback
            <input type="file" accept=".csv" onChange={handleCsvUpload} className="hidden" />
          </label>
        </div>
      </div>

      {csvUploadSuccess && (
        <div className="p-3 bg-green-50 text-green-800 rounded-xl border border-green-200 text-xs font-bold flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-green-600" />
          <span>{csvUploadSuccess}</span>
        </div>
      )}

      {/* Location-Scoped Selected Market Summary OR Honest Unavailable + Alternative Markets */}
      {activeLocation?.state && locationIntel && !loading && (
        <div className="space-y-4">
          {locationIntel.status === 'OK' && primaryRecord ? (
            <div className="bg-white p-5 rounded-2xl border border-earth-border shadow-sm space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-sm sm:text-base font-black text-gray-900 flex items-center gap-1.5">
                      <Store className="w-4 h-4 text-forest" />
                      {activeLocation.marketName
                        ? `${primaryRecord.market_name} — ${selectedCrop}`
                        : `${activeLocation.district || activeLocation.state} Markets — ${selectedCrop}`}
                    </h3>
                    {activeDistance != null && (
                      <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold">
                        {activeDistance} km away
                      </span>
                    )}
                    {primaryRecord.is_stale && (
                      <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 text-[10px] font-bold">
                        Historical ({primaryRecord.reporting_date})
                      </span>
                    )}
                  </div>
                  <p className="text-[11px] text-gray-500 mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-1">
                    <span>
                      <MapPin className="w-3 h-3 inline mr-0.5 text-forest" />
                      {primaryRecord.district}, {primaryRecord.state}
                    </span>
                    <span>
                      <Calendar className="w-3 h-3 inline mr-0.5 text-forest" />
                      Reporting Date: <strong>{locationIntel.summary?.latest_reporting_date || primaryRecord.reporting_date}</strong>
                    </span>
                    <span>Source: <strong>{primaryRecord.source}</strong></span>
                  </p>
                </div>
                <span
                  className={`text-[10px] px-2.5 py-1 rounded-full font-bold self-start sm:self-auto ${
                    activeLocation.selectionMode === 'gps' && activeLocation.isGpsVerified
                      ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                      : 'bg-blue-50 text-blue-800 border border-blue-200'
                  }`}
                >
                  {activeLocation.selectionMode === 'gps' && activeLocation.isGpsVerified
                    ? 'GPS-Verified Location'
                    : 'Manual Location Selection'}
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                <div className="p-3.5 rounded-xl bg-blue-50/70 border border-blue-100">
                  <span className="text-[10px] font-bold uppercase text-blue-800">Minimum Price</span>
                  <p className="text-xl font-black text-gray-900 mt-1">
                    {locationIntel.summary?.min_price != null
                      ? `₹${locationIntel.summary.min_price.toLocaleString()}`
                      : 'Not reported'}
                    <span className="text-[11px] font-normal text-gray-500 ml-1">
                      /{locationIntel.summary?.unit || 'Quintal'}
                    </span>
                  </p>
                </div>
                <div className="p-3.5 rounded-xl bg-forest-50 border border-forest-200">
                  <span className="text-[10px] font-bold uppercase text-forest">Modal Price</span>
                  <p className="text-xl font-black text-forest mt-1">
                    {locationIntel.summary?.modal_price_avg != null
                      ? `₹${locationIntel.summary.modal_price_avg.toLocaleString()}`
                      : 'Not reported'}
                    <span className="text-[11px] font-normal text-gray-500 ml-1">
                      /{locationIntel.summary?.unit || 'Quintal'}
                    </span>
                  </p>
                </div>
                <div className="p-3.5 rounded-xl bg-amber-50/70 border border-amber-100">
                  <span className="text-[10px] font-bold uppercase text-amber-800">Maximum Price</span>
                  <p className="text-xl font-black text-gray-900 mt-1">
                    {locationIntel.summary?.max_price != null
                      ? `₹${locationIntel.summary.max_price.toLocaleString()}`
                      : 'Not reported'}
                    <span className="text-[11px] font-normal text-gray-500 ml-1">
                      /{locationIntel.summary?.unit || 'Quintal'}
                    </span>
                  </p>
                </div>
              </div>
            </div>
          ) : (
            <div className="p-5 rounded-2xl bg-amber-50/70 border border-amber-200 space-y-3 text-xs">
              <div className="flex items-start gap-2.5">
                <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
                <div>
                  <h3 className="text-sm font-bold text-amber-950">
                    {locationIntel.message ||
                      `No verified price data exists for ${selectedCrop} at the selected location.`}
                  </h3>
                  <p className="text-[11px] text-amber-800 mt-0.5">
                    AgriConnect never fabricates missing market or crop prices. Choose another available market below or switch your crop/location.
                  </p>
                </div>
              </div>

              {locationIntel.alternative_markets_with_prices?.length > 0 && (
                <div className="pt-2 border-t border-amber-200/80 space-y-2">
                  <p className="font-bold text-amber-950 text-[11px]">
                    Select Another Available Market with Verified {selectedCrop} Prices:
                  </p>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
                    {locationIntel.alternative_markets_with_prices.slice(0, 6).map((alt) => (
                      <button
                        key={`${alt.state}-${alt.district}-${alt.market_name}`}
                        type="button"
                        onClick={() => handleSelectMandi(alt)}
                        className="p-2.5 rounded-xl bg-white border border-amber-200 hover:border-forest text-left transition-all flex items-center justify-between gap-2 group"
                      >
                        <div className="min-w-0">
                          <div className="font-bold text-gray-900 truncate">{alt.market_name}</div>
                          <div className="text-[10px] text-gray-500 truncate">
                            {alt.district}, {alt.state} • {alt.reporting_date}
                          </div>
                          <div className="text-[11px] font-bold text-forest mt-0.5">
                            Modal: ₹{alt.modal_price?.toLocaleString()}/{alt.unit || 'Quintal'}
                          </div>
                        </div>
                        <ArrowRight className="w-4 h-4 text-gray-400 group-hover:text-forest flex-shrink-0" />
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Available Mandis in Selected District Strip */}
          {locationIntel.available_district_mandis?.length > 0 && (
            <div className="bg-white p-4 rounded-2xl border border-earth-border shadow-sm space-y-2.5 text-xs">
              <div className="flex items-center justify-between">
                <h4 className="font-bold text-gray-900 flex items-center gap-1.5">
                  <MapPin className="w-4 h-4 text-forest" />
                  Available Mandis in {activeLocation.district || activeLocation.state} (
                  {locationIntel.available_district_mandis.length})
                </h4>
                <span className="text-[10px] text-gray-500">Click any mandi to inspect its prices</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {locationIntel.available_district_mandis.map((m) => {
                  const isCurrent =
                    activeLocation.marketName &&
                    activeLocation.marketName.toLowerCase() === m.market_name.toLowerCase();
                  const dist = distanceByMarket[m.market_name.toLowerCase()];
                  return (
                    <button
                      key={`${m.district}-${m.market_name}`}
                      type="button"
                      onClick={() => handleSelectMandi(m)}
                      className={`px-3 py-1.5 rounded-xl border text-[11px] font-semibold transition-all flex items-center gap-1.5 ${
                        isCurrent
                          ? 'bg-forest text-white border-forest shadow-sm'
                          : m.has_crop_price
                          ? 'bg-emerald-50 text-emerald-900 border-emerald-200 hover:border-forest'
                          : 'bg-gray-50 text-gray-600 border-gray-200 hover:border-gray-400'
                      }`}
                    >
                      <span>{m.market_name}</span>
                      {dist != null && <span className="text-[10px] opacity-80">({dist} km)</span>}
                      {m.has_crop_price && m.modal_price != null && (
                        <span
                          className={`text-[10px] font-bold ${
                            isCurrent ? 'text-harvest' : 'text-forest'
                          }`}
                        >
                          ₹{m.modal_price.toLocaleString()}
                        </span>
                      )}
                      {!m.has_crop_price && (
                        <span className="text-[9px] px-1 rounded bg-gray-200 text-gray-600">
                          No {selectedCrop}
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Recharts Price Comparison Chart */}
      <div className="bg-white p-5 rounded-2xl border border-earth-border shadow-sm space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-gray-900 flex items-center gap-1.5">
              <TrendingUp className="w-4 h-4 text-forest" />
              Regional Market Price Benchmarks for {selectedCrop} (₹/Quintal)
            </h3>
            <p className="text-[11px] text-gray-500">Comparing Modal, Minimum and Maximum Mandi Spot Rates</p>
          </div>
          <span className="text-[10px] px-2 py-0.5 rounded bg-gray-100 text-gray-600 font-medium">
            Source: Agmarknet & Verified Records
          </span>
        </div>

        <div className="h-72 w-full pt-4">
          {chartData.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f0f0f0" />
                <XAxis dataKey="market" tick={{ fontSize: 11 }} angle={-15} textAnchor="end" />
                <YAxis tick={{ fontSize: 11 }} domain={['dataMin - 200', 'dataMax + 200']} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#ffffff',
                    borderRadius: '12px',
                    border: '1px solid #e5e7eb',
                    fontSize: '11px'
                  }}
                  formatter={(val) => [`₹${Number(val).toLocaleString()}`, 'Price']}
                />
                <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
                <Bar dataKey="min" fill="#93c5fd" name="Min Price" radius={[4, 4, 0, 0]} />
                <Bar dataKey="modal" fill="#1b4332" name="Modal Price" radius={[4, 4, 0, 0]} />
                <Bar dataKey="max" fill="#e9c46a" name="Max Price" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-full flex items-center justify-center text-xs text-gray-400 border border-dashed border-gray-200 rounded-xl">
              {loading
                ? 'Loading market price records...'
                : `No verified ${selectedCrop} market benchmarks available for this selection.`}
            </div>
          )}
        </div>
      </div>

      {/* AI Market Recommendation Panel & True Net Revenue Calculator */}
      <div className="bg-white rounded-2xl border-2 border-forest shadow-sm overflow-hidden">
        <div className="bg-forest p-4 text-white flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-harvest text-forest flex items-center justify-center font-bold">
              <Calculator className="w-5 h-5 stroke-[2.5]" />
            </div>
            <div>
              <h3 className="text-sm font-bold leading-tight">{t('market.recommendation_title')}</h3>
              <p className="text-[11px] text-leaf-light leading-none">
                Formula: {t('market.calc_formula')}
              </p>
            </div>
          </div>
          <span className="text-[10px] px-2 py-0.5 rounded bg-forest-900 text-harvest font-bold">
            Interactive Calculator
          </span>
        </div>

        <div className="p-6 grid grid-cols-1 lg:grid-cols-12 gap-6 text-xs">
          {/* Inputs (5 cols) */}
          <form onSubmit={handleComputeRecommendation} className="lg:col-span-5 space-y-3.5">
            <h4 className="font-bold text-gray-900 mb-1">Your Crop & Logistics Parameters</h4>

            <div>
              <label className="block text-gray-700 font-semibold mb-1">Harvest Lot Quantity (Quintals)</label>
              <input
                type="number"
                step="1"
                value={recQuantity}
                onChange={(e) => setRecQuantity(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest font-bold"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="block text-gray-700 font-semibold">Estimated Mandi Transit Distance (km)</label>
                {activeDistance != null && (
                  <span className="text-[10px] text-emerald-700 font-bold">
                    GPS Measured: {activeDistance} km
                  </span>
                )}
              </div>
              <input
                type="number"
                step="1"
                value={recDistance}
                onChange={(e) => setRecDistance(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-gray-700 font-semibold mb-1">Transport Rate (₹/km/quintal)</label>
                <input
                  type="number"
                  step="0.5"
                  value={recTransportRate}
                  onChange={(e) => setRecTransportRate(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
                />
              </div>

              <div>
                <label className="block text-gray-700 font-semibold mb-1">Handling / Loading Costs (₹)</label>
                <input
                  type="number"
                  step="50"
                  value={recOtherCosts}
                  onChange={(e) => setRecOtherCosts(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={computingRec}
              className="w-full py-2.5 rounded-xl bg-forest text-white font-bold hover:bg-forest-light shadow transition-all disabled:opacity-50"
            >
              {computingRec ? 'Computing...' : t('market.calculate')}
            </button>
          </form>

          {/* Results Display (7 cols) */}
          <div className="lg:col-span-7 bg-earth-subtle/50 p-5 rounded-xl border border-earth-border flex flex-col justify-between space-y-4">
            {recommendation ? (
              <>
                <div>
                  <span className="text-[10px] text-gray-500 uppercase font-bold tracking-wider">
                    {t('market.recommended_mandi')}
                  </span>
                  <h3 className="text-base font-black text-forest mt-0.5">
                    {recommendation.recommended_market}
                  </h3>
                  <p className="text-gray-600 mt-1 leading-relaxed text-[11px]">
                    {recommendation.rationale}
                  </p>
                </div>

                {/* Calculation Waterfall */}
                <div className="space-y-2 p-3 bg-white rounded-xl border border-gray-200">
                  <div className="flex justify-between text-gray-600">
                    <span>
                      {t('market.gross_value')} ({recommendation.quantity} qtl @ ₹{recommendation.reported_modal_price}):
                    </span>
                    <span className="font-bold text-gray-900">
                      ₹{recommendation.gross_amount.toLocaleString()}
                    </span>
                  </div>
                  <div className="flex justify-between text-red-600">
                    <span>(−) {t('market.transport_deduction')}:</span>
                    <span>−₹{recommendation.estimated_transport_cost.toLocaleString()}</span>
                  </div>
                  <div className="flex justify-between text-red-600">
                    <span>(−) Handling & Mandi Weighing Costs:</span>
                    <span>−₹{recommendation.other_costs.toLocaleString()}</span>
                  </div>
                  <div className="flex justify-between text-forest font-black text-sm pt-2 border-t border-gray-200">
                    <span>{t('market.projected_net')}:</span>
                    <span className="text-base font-black text-forest">
                      ₹{recommendation.estimated_net_amount.toLocaleString()}
                    </span>
                  </div>
                </div>

                <div className="p-2.5 rounded-lg bg-amber-50/70 border border-amber-200 text-amber-900 text-[10px] leading-relaxed">
                  {recommendation.disclaimer}
                </div>
              </>
            ) : (
              <div className="flex flex-col items-center justify-center h-full text-center text-gray-500 space-y-2 py-4">
                <AlertCircle className="w-6 h-6 text-amber-600" />
                <p className="text-xs font-medium max-w-md">
                  {recUnavailableMsg || 'Click compute to calculate net revenue estimates from verified market records.'}
                </p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Market Prices Table */}
      <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
        <div className="p-4 border-b border-earth-border flex items-center justify-between">
          <h3 className="text-sm font-bold text-gray-900">
            Market-Wise Daily Reporting Table ({selectedCrop})
          </h3>
          <span className="text-xs text-gray-500 font-semibold">{prices.length} Markets Tracked</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-earth-subtle/60 text-gray-600 border-b border-earth-border">
              <tr>
                <th className="py-2.5 px-4 font-bold">Mandi / Market</th>
                <th className="py-2.5 px-4 font-bold">State & District</th>
                <th className="py-2.5 px-4 font-bold text-forest">Modal Price</th>
                <th className="py-2.5 px-4 font-bold">Min - Max Range</th>
                <th className="py-2.5 px-4 font-bold">Report Date</th>
                <th className="py-2.5 px-4 font-bold">Data Source</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {prices.length === 0 ? (
                <tr>
                  <td colSpan="6" className="py-8 text-center text-gray-500">
                    {loading
                      ? 'Loading verified market price records...'
                      : `No price records found for ${selectedCrop}${
                          activeLocation?.state
                            ? ` in ${
                                activeLocation.marketName ||
                                activeLocation.district ||
                                activeLocation.state
                              }`
                            : ''
                        }.`}
                  </td>
                </tr>
              ) : (
                prices.map((p) => {
                  const rowKey = p.record_hash || p.id || `${p.market_name}-${p.reporting_date}-${p.variety || ''}`;
                  const rowDist = distanceByMarket[p.market_name.toLowerCase()];
                  return (
                    <tr key={rowKey} className="hover:bg-earth-subtle/30 transition-colors">
                      <td className="py-3 px-4 font-bold text-gray-900">
                        <div className="flex items-center gap-1.5">
                          <span className="w-2 h-2 rounded-full bg-forest flex-shrink-0"></span>
                          <span>{p.market_name}</span>
                          {rowDist != null && (
                            <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-800 font-bold">
                              {rowDist} km
                            </span>
                          )}
                        </div>
                        {p.variety && (
                          <span className="text-[10px] text-gray-500 font-normal ml-3.5 block">
                            Variety: {p.variety}
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-gray-600">
                        {p.district}, {p.state}
                      </td>
                      <td className="py-3 px-4 font-black text-forest">
                        ₹{Number(p.modal_price).toLocaleString()}{' '}
                        <span className="text-[10px] font-normal text-gray-500">/{p.unit}</span>
                      </td>
                      <td className="py-3 px-4 text-gray-700">
                        {p.min_price != null && p.max_price != null
                          ? `₹${Number(p.min_price).toLocaleString()} − ₹${Number(p.max_price).toLocaleString()}`
                          : 'Not reported'}
                      </td>
                      <td className="py-3 px-4 text-gray-500 text-[11px]">
                        <div>{p.reporting_date}</div>
                        {p.is_stale && (
                          <span className="text-[9px] px-1 rounded bg-amber-100 text-amber-800 font-semibold">
                            Historical
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-gray-100 text-gray-700 border border-gray-200">
                          {p.source}
                        </span>
                        {p.is_demo_data && (
                          <span className="ml-1 text-[9px] px-1 rounded bg-amber-100 text-amber-800 font-bold">
                            DEMO SEED
                          </span>
                        )}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default MarketIntelligence;
