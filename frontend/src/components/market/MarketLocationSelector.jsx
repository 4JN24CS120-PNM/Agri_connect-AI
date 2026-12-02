import React, { useState, useEffect, useRef } from 'react';
import {
  MapPin,
  Navigation,
  Edit3,
  UserCheck,
  RefreshCw,
  Compass,
  CheckCircle2,
  AlertCircle,
  ShieldCheck,
  Lock,
  Search,
  Store,
  Loader2,
  X
} from 'lucide-react';
import SearchableDropdown from './SearchableDropdown';
import { marketService } from '../../services/marketService';
import { authService } from '../../services/authService';

const MarketLocationSelector = ({
  user,
  selectedCrop,
  activeLocation,
  onApplyLocation,
  onFindNearbyMandis,
  nearbyMandisResult,
  loadingNearby,
  onSelectNearbyMandi
}) => {
  const [selectorOpen, setSelectorOpen] = useState(true);
  const [activeOption, setActiveOption] = useState('manual'); // 'gps' | 'manual' | 'profile'

  // Catalog state
  const [statesList, setStatesList] = useState([]);
  const [districtsList, setDistrictsList] = useState([]);
  const [taluksList, setTaluksList] = useState([]);
  const [taluksSupported, setTaluksSupported] = useState(false);
  const [talukSource, setTalukSource] = useState('');
  const [mandisList, setMandisList] = useState([]);
  const [loadingCatalog, setLoadingCatalog] = useState(false);

  // Manual / editable form state
  const [draftState, setDraftState] = useState('');
  const [draftDistrict, setDraftDistrict] = useState('');
  const [draftTaluk, setDraftTaluk] = useState('');
  const [draftVillage, setDraftVillage] = useState('');
  const [draftMarket, setDraftMarket] = useState('');
  const [draftSourceOrigin, setDraftSourceOrigin] = useState('manual'); // 'manual' | 'profile' | 'gps_edited'
  const [draftPlaceCoords, setDraftPlaceCoords] = useState(null); // ephemeral coords if user picked a geocoded village suggestion

  // Village/City searchable suggestions
  const [placeSuggestions, setPlaceSuggestions] = useState([]);
  const [searchingPlaces, setSearchingPlaces] = useState(false);
  const [showPlaceDropdown, setShowPlaceDropdown] = useState(false);
  const placeBoxRef = useRef(null);

  // GPS detection state
  const [detectingGps, setDetectingGps] = useState(false);
  const [gpsError, setGpsError] = useState('');
  const [gpsDetectedPreview, setGpsDetectedPreview] = useState(null);
  const [ephemeralCoords, setEphemeralCoords] = useState(null);

  // Profile state
  const [profileData, setProfileData] = useState(null);
  const [profileSourceNotice, setProfileSourceNotice] = useState('');
  const [updateProfileToo, setUpdateProfileToo] = useState(false);

  // Validation & feedback
  const [validationError, setValidationError] = useState('');
  const [validating, setValidating] = useState(false);
  const [statusBanner, setStatusBanner] = useState('');

  // Load initial states catalog on mount
  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const cat = await marketService.getLocationCatalog();
        if (mounted && Array.isArray(cat.states)) {
          setStatesList(cat.states);
        }
      } catch (err) {
        console.error('Failed loading location catalog:', err);
      }
    })();
    return () => {
      mounted = false;
    };
  }, []);

  // Load user's saved profile address (read-only) when authenticated
  useEffect(() => {
    let mounted = true;
    if (!user) {
      setProfileData(null);
      return;
    }
    (async () => {
      try {
        const prof = await authService.getProfile();
        if (mounted) setProfileData(prof);
      } catch {
        // Ignore if unauthenticated or expired
      }
    })();
    return () => {
      mounted = false;
    };
  }, [user?.user_id, user?.id]);

  // Fetch districts/mandis whenever draftState changes
  useEffect(() => {
    if (!draftState) {
      setDistrictsList([]);
      setTaluksList([]);
      setTaluksSupported(false);
      setMandisList([]);
      return;
    }
    let mounted = true;
    setLoadingCatalog(true);
    (async () => {
      try {
        const cat = await marketService.getLocationCatalog({
          state: draftState,
          district: draftDistrict || undefined
        });
        if (!mounted) return;
        setDistrictsList(cat.districts || []);
        setTaluksList(cat.taluks || []);
        setTaluksSupported(Boolean(cat.taluks_supported));
        setTalukSource(cat.taluk_source || '');
        setMandisList(cat.mandis || []);
      } catch (err) {
        console.error('Failed loading district/mandi catalog:', err);
      } finally {
        if (mounted) setLoadingCatalog(false);
      }
    })();
    return () => {
      mounted = false;
    };
  }, [draftState, draftDistrict]);

  // Close village suggestions dropdown on outside click
  useEffect(() => {
    const handleOutside = (e) => {
      if (placeBoxRef.current && !placeBoxRef.current.contains(e.target)) {
        setShowPlaceDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, []);

  // Debounced Village / City genuine place search
  useEffect(() => {
    const q = draftVillage.trim();
    if (!showPlaceDropdown || q.length < 2) {
      setPlaceSuggestions([]);
      return;
    }
    const timer = setTimeout(async () => {
      setSearchingPlaces(true);
      try {
        const res = await marketService.searchPlaces({
          q,
          state: draftState || undefined,
          district: draftDistrict || undefined,
          taluk: draftTaluk || undefined,
          limit: 8
        });
        setPlaceSuggestions(res.places || []);
      } catch {
        setPlaceSuggestions([]);
      } finally {
        setSearchingPlaces(false);
      }
    }, 350);
    return () => clearTimeout(timer);
  }, [draftVillage, draftState, draftDistrict, draftTaluk, showPlaceDropdown]);

  // Check if farmer/user has a saved address in profile
  const savedFarmerProfile = profileData?.farmer_profile || null;
  const effectiveLocationFallback = profileData?.location || user?.location || '';
  const hasSavedProfileAddress = Boolean(
    savedFarmerProfile?.village ||
      savedFarmerProfile?.taluk ||
      savedFarmerProfile?.district ||
      savedFarmerProfile?.state ||
      (effectiveLocationFallback.trim() && effectiveLocationFallback.trim().toLowerCase() !== 'india')
  );

  const savedProfileSummary = (() => {
    const fp = profileData?.farmer_profile;
    const parts = [fp?.village, fp?.taluk, fp?.district, fp?.state].filter(Boolean);
    if (parts.length > 0) return parts.join(', ');
    return effectiveLocationFallback;
  })();

  // Option A: Detect My Location (ONLY after explicit user click; never auto-called or continuous)
  const handleDetectMyLocation = () => {
    setActiveOption('gps');
    setSelectorOpen(true);
    setGpsError('');
    setValidationError('');
    setStatusBanner('');
    setProfileSourceNotice('');

    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      setGpsError(
        'Browser Geolocation API is unavailable in this browser. Please enter your location manually below.'
      );
      return;
    }

    setDetectingGps(true);
    navigator.geolocation.getCurrentPosition(
      async (position) => {
        const lat = position.coords.latitude;
        const lon = position.coords.longitude;
        // Keep precise coordinates strictly in ephemeral component state (never persisted to profile or URL)
        setEphemeralCoords({ latitude: lat, longitude: lon });

        try {
          const geo = await marketService.reverseGeocode(lat, lon);
          if (geo.status !== 'OK') {
            setGpsError(
              geo.message ||
                'Could not resolve address details from GPS coordinates. Please enter your location manually.'
            );
            setGpsDetectedPreview(null);
            setDetectingGps(false);
            return;
          }

          const resolvedState = geo.matched_state || geo.state || '';
          const resolvedDistrict = geo.matched_district || geo.district || '';
          const resolvedTaluk = geo.taluk || '';
          const resolvedVillage = geo.village_or_city || '';

          const detectedPayload = {
            selectionMode: 'gps',
            isGpsVerified: true,
            state: resolvedState,
            district: resolvedDistrict,
            taluk: resolvedTaluk,
            village: resolvedVillage,
            marketName: '',
            displayAddress:
              geo.display_address ||
              [resolvedVillage, resolvedTaluk, resolvedDistrict, resolvedState].filter(Boolean).join(', '),
            coordinates: { latitude: lat, longitude: lon }
          };

          setGpsDetectedPreview(detectedPayload);
          setDraftState(resolvedState);
          setDraftDistrict(resolvedDistrict);
          setDraftTaluk(resolvedTaluk);
          setDraftVillage(resolvedVillage);
          setDraftMarket('');
          setDraftSourceOrigin('gps_edited');
          setStatusBanner('GPS location detected via browser permission. Finding nearby agricultural markets...');

          // Apply GPS-detected location & trigger nearby mandi search with genuine coordinates
          await onApplyLocation(detectedPayload, { updateProfile: false });
          await onFindNearbyMandis({
            state: resolvedState,
            district: resolvedDistrict,
            cropName: selectedCrop,
            latitude: lat,
            longitude: lon
          });
          setSelectorOpen(false);
        } catch (err) {
          console.error('Reverse geocoding failed:', err);
          setGpsError(
            'Reverse geocoding service failed to convert your coordinates. Please use Enter Location Manually as a fallback.'
          );
        } finally {
          setDetectingGps(false);
        }
      },
      (geoErr) => {
        setDetectingGps(false);
        if (geoErr.code === 1) {
          setGpsError(
            'GPS location permission was denied. You can continue anytime by selecting your State, District, and Mandi manually.'
          );
        } else if (geoErr.code === 2) {
          setGpsError(
            'GPS location is currently unavailable on your device. Please enter your location manually.'
          );
        } else if (geoErr.code === 3) {
          setGpsError(
            'GPS location request timed out. Please try again or enter your location manually.'
          );
        } else {
          setGpsError(
            'Unable to detect GPS location. Please enter your location manually.'
          );
        }
      },
      {
        enableHighAccuracy: true,
        timeout: 12000,
        maximumAge: 60000
      }
    );
  };

  // Switch to Option B: Manual entry (also used when editing GPS-detected location or editing profile location)
  const handleOpenManualForm = (prefillMode = 'manual') => {
    setActiveOption('manual');
    setSelectorOpen(true);
    setGpsError('');
    setValidationError('');
    setStatusBanner('');

    if (prefillMode === 'edit_gps' && activeLocation) {
      setDraftState(activeLocation.state || '');
      setDraftDistrict(activeLocation.district || '');
      setDraftTaluk(activeLocation.taluk || '');
      setDraftVillage(activeLocation.village || '');
      setDraftMarket(activeLocation.marketName || '');
      setDraftSourceOrigin('gps_edited');
      setProfileSourceNotice(
        'Editing GPS-detected location. Saving manual changes updates this selection to Manual Location (not GPS-verified).'
      );
    } else if (prefillMode === 'manual') {
      setProfileSourceNotice('');
      setDraftSourceOrigin('manual');
      // Keep any existing manual draft or prefill from activeLocation if manual
      if (activeLocation && activeLocation.selectionMode !== 'gps') {
        setDraftState((prev) => prev || activeLocation.state || '');
        setDraftDistrict((prev) => prev || activeLocation.district || '');
        setDraftTaluk((prev) => prev || activeLocation.taluk || '');
        setDraftVillage((prev) => prev || activeLocation.village || '');
        setDraftMarket((prev) => prev || activeLocation.marketName || '');
      }
    }
  };

  // Use My Profile Location (loads into editable form first; never auto-overwrites profile)
  const handleUseMyProfileLocation = async () => {
    setActiveOption('manual');
    setSelectorOpen(true);
    setGpsError('');
    setValidationError('');
    setStatusBanner('');
    setUpdateProfileToo(false);

    let prof = profileData;
    if (!prof && user) {
      try {
        prof = await authService.getProfile();
        setProfileData(prof);
      } catch {
        prof = null;
      }
    }

    const fp = prof?.farmer_profile || {};
    let nextState = fp.state || '';
    let nextDistrict = fp.district || '';
    let nextTaluk = fp.taluk || '';
    let nextVillage = fp.village || '';

    // Normalize state casing against catalog states
    if (nextState && statesList.length > 0) {
      const matchedSt = statesList.find((s) => s.toLowerCase() === nextState.trim().toLowerCase());
      if (matchedSt) nextState = matchedSt;
    }

    // Fallback parsing from general user.location if structured fields are absent
    if (!nextState && !nextDistrict && prof?.location) {
      const tokens = prof.location
        .split(',')
        .map((x) => x.trim())
        .filter(Boolean);
      if (tokens.length >= 2) {
        const lastTok = tokens[tokens.length - 1];
        const stHit = statesList.find((s) => s.toLowerCase() === lastTok.toLowerCase());
        if (stHit) {
          nextState = stHit;
          nextDistrict = tokens[tokens.length - 2] || '';
          if (tokens.length >= 3) nextVillage = tokens[0];
        } else {
          nextVillage = tokens[0];
          nextDistrict = tokens[1];
        }
      } else if (tokens.length === 1) {
        nextVillage = tokens[0];
      }
    }

    setDraftState(nextState);
    setDraftDistrict(nextDistrict);
    setDraftTaluk(nextTaluk);
    setDraftVillage(nextVillage);
    setDraftMarket('');
    setDraftPlaceCoords(null);
    setDraftSourceOrigin('profile');
    setProfileSourceNotice(
      'Loaded your saved Farmer Profile address for review. You can edit any field before applying — your saved profile address will NOT be overwritten automatically.'
    );
  };

  const handleStateChange = (newState) => {
    setDraftState(newState);
    setDraftDistrict('');
    setDraftTaluk('');
    setDraftMarket('');
    setDraftPlaceCoords(null);
    setValidationError('');
    if (draftSourceOrigin === 'gps_edited') setDraftSourceOrigin('manual');
  };

  const handleDistrictChange = (newDistrict) => {
    setDraftDistrict(newDistrict);
    setDraftTaluk('');
    setDraftMarket('');
    setDraftPlaceCoords(null);
    setValidationError('');
    if (draftSourceOrigin === 'gps_edited') setDraftSourceOrigin('manual');
  };

  const handleApplyManualSubmit = async (e) => {
    e.preventDefault();
    setValidationError('');
    setStatusBanner('');

    if (!draftState) {
      setValidationError('Please select a State first.');
      return;
    }

    setValidating(true);
    try {
      const validation = await marketService.validateLocation({
        state: draftState,
        district: draftDistrict || undefined,
        taluk: draftTaluk || undefined,
        village: draftVillage || undefined,
        market_name: draftMarket || undefined
      });

      if (!validation.valid) {
        setValidationError((validation.errors || []).join(' ') || 'Invalid State, District, or Market combination.');
        setValidating(false);
        return;
      }

      const mode = draftSourceOrigin === 'profile' ? 'profile' : 'manual';
      const normState = validation.normalized_state || draftState;
      const normDistrict = validation.normalized_district || draftDistrict;
      const normMarket = validation.normalized_market || draftMarket;

      const labelParts = [normMarket, draftVillage.trim(), draftTaluk, normDistrict, normState].filter(Boolean);
      const locationPayload = {
        selectionMode: mode,
        // Manual & profile selections MUST NEVER be represented as GPS-verified
        isGpsVerified: false,
        state: normState,
        district: normDistrict,
        taluk: draftTaluk || '',
        village: draftVillage.trim(),
        marketName: normMarket || '',
        displayAddress: labelParts.join(', '),
        coordinates: draftPlaceCoords || null
      };

      await onApplyLocation(locationPayload, { updateProfile: updateProfileToo });
      if (updateProfileToo) {
        try {
          const refreshed = await authService.getProfile();
          setProfileData(refreshed);
        } catch {
          // ignore
        }
        setUpdateProfileToo(false);
      }
      setSelectorOpen(false);
      setStatusBanner(
        mode === 'profile'
          ? 'Applied profile-derived location for Market Intelligence (saved separately from profile).'
          : 'Manual location applied for Market Intelligence.'
      );
    } catch (err) {
      setValidationError(err.response?.data?.detail || 'Failed to validate selected location.');
    } finally {
      setValidating(false);
    }
  };

  const handleTriggerFindNearby = () => {
    const coords = activeLocation?.coordinates || ephemeralCoords || draftPlaceCoords || null;
    const st = activeLocation?.state || draftState || '';
    const dist = activeLocation?.district || draftDistrict || '';
    onFindNearbyMandis({
      state: st,
      district: dist,
      cropName: selectedCrop,
      latitude: coords?.latitude ?? null,
      longitude: coords?.longitude ?? null
    });
  };

  const mandiDropdownOptions = mandisList.map((m) => ({
    value: m.market_name,
    label: m.market_name,
    sublabel: `${m.district}, ${m.state}${m.latest_reporting_date ? ` • Latest: ${m.latest_reporting_date}` : ''}`,
    badge: `${m.crops_count} crops`
  }));

  const isCurrentlyGpsVerified =
    activeLocation?.selectionMode === 'gps' && activeLocation?.isGpsVerified === true;

  return (
    <div className="bg-white rounded-2xl border border-earth-border shadow-sm overflow-hidden">
      {/* Top Location Header & Primary Controls */}
      <div className="p-4 sm:p-5 bg-gradient-to-r from-forest-50 via-white to-earth-subtle/40 border-b border-earth-border flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-sm sm:text-base font-black text-gray-900 flex items-center gap-2">
              <MapPin className="w-4 h-4 text-forest" />
              Farmer Location & Nearby Mandi Selector
            </h2>
            {activeLocation ? (
              isCurrentlyGpsVerified ? (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
                  <ShieldCheck className="w-3 h-3" /> GPS-Verified Location
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-blue-100 text-blue-800 border border-blue-200">
                  <Edit3 className="w-3 h-3" />{' '}
                  {activeLocation.selectionMode === 'profile' ? 'Profile Location (Manual)' : 'Manual Location'}
                </span>
              )
            ) : (
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-gray-100 text-gray-600">
                No location selected yet
              </span>
            )}
          </div>

          {activeLocation ? (
            <div className="text-xs text-gray-700 flex flex-wrap items-center gap-x-2 gap-y-1">
              <span className="font-bold text-forest">
                {activeLocation.displayAddress ||
                  [
                    activeLocation.marketName,
                    activeLocation.village,
                    activeLocation.taluk,
                    activeLocation.district,
                    activeLocation.state
                  ]
                    .filter(Boolean)
                    .join(', ')}
              </span>
              {activeLocation.marketName && (
                <span className="px-2 py-0.5 rounded bg-forest text-white text-[10px] font-bold">
                  Mandi: {activeLocation.marketName}
                </span>
              )}
              {isCurrentlyGpsVerified && (
                <span className="inline-flex items-center gap-1 text-[10px] text-gray-500">
                  <Lock className="w-3 h-3 text-emerald-700" /> Precise coordinates kept private
                </span>
              )}
            </div>
          ) : (
            <p className="text-xs text-gray-500">
              Choose Option A (GPS auto-detection) or Option B (manual State, District, Taluk, Village & Mandi selection).
            </p>
          )}
        </div>

        {/* All Required Action Controls */}
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <button
            type="button"
            onClick={handleDetectMyLocation}
            disabled={detectingGps}
            className="px-3.5 py-2 rounded-xl bg-forest text-white font-bold hover:bg-forest-light shadow-sm transition-all flex items-center gap-1.5 disabled:opacity-60"
          >
            {detectingGps ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Navigation className="w-3.5 h-3.5 text-harvest" />
            )}
            <span>Detect My Location</span>
          </button>

          <button
            type="button"
            onClick={() => handleOpenManualForm('manual')}
            className={`px-3.5 py-2 rounded-xl font-bold border transition-all flex items-center gap-1.5 ${
              selectorOpen && activeOption === 'manual'
                ? 'bg-forest-50 border-forest text-forest'
                : 'bg-white border-gray-300 text-gray-800 hover:border-forest'
            }`}
          >
            <Edit3 className="w-3.5 h-3.5 text-forest" />
            <span>Enter Location Manually</span>
          </button>

          {user && hasSavedProfileAddress && (
            <button
              type="button"
              onClick={handleUseMyProfileLocation}
              title={savedProfileSummary ? `Saved profile: ${savedProfileSummary}` : 'Load saved profile address'}
              className="px-3.5 py-2 rounded-xl bg-amber-50 border border-amber-300 text-amber-900 font-bold hover:bg-amber-100 transition-all flex items-center gap-1.5"
            >
              <UserCheck className="w-3.5 h-3.5 text-amber-700" />
              <span>Use My Profile Location</span>
            </button>
          )}

          {activeLocation && (
            <button
              type="button"
              onClick={() => setSelectorOpen((prev) => !prev)}
              className="px-3.5 py-2 rounded-xl bg-gray-100 hover:bg-gray-200 text-gray-800 font-bold transition-all flex items-center gap-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Change Location</span>
            </button>
          )}
          {!activeLocation && (
            <button
              type="button"
              onClick={() => setSelectorOpen(true)}
              className="px-3.5 py-2 rounded-xl bg-gray-100 hover:bg-gray-200 text-gray-800 font-bold transition-all flex items-center gap-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Change Location</span>
            </button>
          )}

          <button
            type="button"
            onClick={handleTriggerFindNearby}
            disabled={loadingNearby || (!activeLocation?.state && !draftState && !ephemeralCoords)}
            className="px-3.5 py-2 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-bold shadow-sm transition-all flex items-center gap-1.5 disabled:opacity-50"
          >
            {loadingNearby ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Compass className="w-3.5 h-3.5" />
            )}
            <span>Find Nearby Mandis</span>
          </button>
        </div>
      </div>

      {/* Status & Error Notifications */}
      {(gpsError || validationError || statusBanner) && (
        <div className="px-4 sm:px-5 pt-3 space-y-2 text-xs">
          {gpsError && (
            <div
              role="alert"
              className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-800 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
            >
              <div className="flex items-start gap-2">
                <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0 mt-0.5" />
                <span>{gpsError}</span>
              </div>
              <button
                type="button"
                onClick={() => handleOpenManualForm('manual')}
                className="px-3 py-1 rounded-lg bg-white border border-red-300 text-red-800 font-bold hover:bg-red-100 self-start sm:self-auto whitespace-nowrap"
              >
                Use Manual Entry
              </button>
            </div>
          )}

          {validationError && (
            <div role="alert" className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-800 flex items-start gap-2">
              <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0 mt-0.5" />
              <span>{validationError}</span>
            </div>
          )}

          {statusBanner && !gpsError && !validationError && (
            <div className="p-2.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 flex items-center justify-between gap-2 font-medium">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0" />
                <span>{statusBanner}</span>
              </div>
              <button type="button" onClick={() => setStatusBanner('')} className="text-emerald-700 hover:text-emerald-900">
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          )}
        </div>
      )}

      {/* Active GPS Location Quick-Edit Bar when selector is collapsed */}
      {!selectorOpen && isCurrentlyGpsVerified && activeLocation && (
        <div className="px-4 sm:px-5 py-2.5 bg-emerald-50/40 border-b border-earth-border flex flex-wrap items-center justify-between gap-2 text-[11px]">
          <div className="flex flex-wrap items-center gap-3 text-gray-700">
            {activeLocation.village && (
              <span>
                <strong className="text-gray-900">Village/Locality:</strong> {activeLocation.village}
              </span>
            )}
            {activeLocation.taluk && (
              <span>
                <strong className="text-gray-900">Taluk:</strong> {activeLocation.taluk}
              </span>
            )}
            {activeLocation.district && (
              <span>
                <strong className="text-gray-900">District:</strong> {activeLocation.district}
              </span>
            )}
            {activeLocation.state && (
              <span>
                <strong className="text-gray-900">State:</strong> {activeLocation.state}
              </span>
            )}
          </div>
          <button
            type="button"
            onClick={() => handleOpenManualForm('edit_gps')}
            className="text-forest font-bold hover:underline flex items-center gap-1"
          >
            <Edit3 className="w-3 h-3" /> Edit Detected Location
          </button>
        </div>
      )}

      {/* Expandable Two-Option Location Panel */}
      {selectorOpen && (
        <div className="p-4 sm:p-5 space-y-4">
          {/* Option Cards Toggle (Option A vs Option B) */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
            <div
              className={`p-3.5 rounded-xl border transition-all ${
                activeOption === 'gps'
                  ? 'border-forest bg-forest-50/50 ring-1 ring-forest/20'
                  : 'border-earth-border bg-earth-subtle/30'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-forest">Option A</span>
                  <h3 className="font-bold text-gray-900 text-xs sm:text-sm">Detect My Location (Automatic GPS)</h3>
                  <p className="text-[11px] text-gray-600 mt-0.5">
                    Requests browser GPS permission once, resolves village, taluk, district & state, and finds nearby mandis.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={handleDetectMyLocation}
                  disabled={detectingGps}
                  className="px-3 py-1.5 rounded-lg bg-forest text-white font-bold hover:bg-forest-light flex items-center gap-1.5 flex-shrink-0 disabled:opacity-60"
                >
                  <Navigation className="w-3.5 h-3.5 text-harvest" />
                  {detectingGps ? 'Detecting...' : 'Detect GPS'}
                </button>
              </div>
              <p className="text-[10px] text-gray-500 mt-2 flex items-center gap-1">
                <Lock className="w-3 h-3 text-emerald-700" />
                One-time lookup only. Coordinates stay private and are never tracked continuously.
              </p>
            </div>

            <div
              className={`p-3.5 rounded-xl border transition-all ${
                activeOption === 'manual'
                  ? 'border-forest bg-forest-50/50 ring-1 ring-forest/20'
                  : 'border-earth-border bg-earth-subtle/30'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-forest">Option B</span>
                  <h3 className="font-bold text-gray-900 text-xs sm:text-sm">Enter Location Manually</h3>
                  <p className="text-[11px] text-gray-600 mt-0.5">
                    Select State, District, Taluk, Village/City and actual Mandi records directly without GPS.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => handleOpenManualForm('manual')}
                  className="px-3 py-1.5 rounded-lg bg-white border border-forest text-forest font-bold hover:bg-forest-50 flex items-center gap-1.5 flex-shrink-0"
                >
                  <Edit3 className="w-3.5 h-3.5" />
                  Manual Form
                </button>
              </div>
              {user && hasSavedProfileAddress && (
                <div className="mt-2 flex items-center justify-between gap-2 text-[10px] text-amber-900 bg-amber-50 px-2.5 py-1 rounded-lg border border-amber-200">
                  <span className="truncate">Saved profile: {savedProfileSummary}</span>
                  <button
                    type="button"
                    onClick={handleUseMyProfileLocation}
                    className="font-bold text-amber-800 hover:underline flex-shrink-0"
                  >
                    Load Profile
                  </button>
                </div>
              )}
            </div>
          </div>

          {/* GPS Detected Preview Box */}
          {activeOption === 'gps' && gpsDetectedPreview && (
            <div className="p-4 rounded-xl bg-emerald-50/60 border border-emerald-200 space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-bold text-emerald-900 flex items-center gap-1.5">
                  <ShieldCheck className="w-4 h-4 text-emerald-700" />
                  GPS-Detected Address Details
                </span>
                <button
                  type="button"
                  onClick={() => handleOpenManualForm('edit_gps')}
                  className="px-2.5 py-1 rounded-lg bg-white border border-emerald-300 text-emerald-800 font-bold hover:bg-emerald-100 flex items-center gap-1"
                >
                  <Edit3 className="w-3 h-3" /> Edit Detected Location
                </button>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
                <div className="p-2 bg-white rounded-lg border border-emerald-100">
                  <span className="text-gray-500 block">Village / Locality</span>
                  <strong className="text-gray-900">{gpsDetectedPreview.village || 'Not reported'}</strong>
                </div>
                <div className="p-2 bg-white rounded-lg border border-emerald-100">
                  <span className="text-gray-500 block">Taluk</span>
                  <strong className="text-gray-900">{gpsDetectedPreview.taluk || 'Not reported'}</strong>
                </div>
                <div className="p-2 bg-white rounded-lg border border-emerald-100">
                  <span className="text-gray-500 block">District</span>
                  <strong className="text-gray-900">{gpsDetectedPreview.district || 'Not reported'}</strong>
                </div>
                <div className="p-2 bg-white rounded-lg border border-emerald-100">
                  <span className="text-gray-500 block">State</span>
                  <strong className="text-gray-900">{gpsDetectedPreview.state || 'Not reported'}</strong>
                </div>
              </div>
            </div>
          )}

          {/* Option B: Manual Location Form */}
          {activeOption === 'manual' && (
            <form onSubmit={handleApplyManualSubmit} className="space-y-4 pt-1">
              {profileSourceNotice && (
                <div className="p-2.5 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-[11px] flex items-center gap-2">
                  <UserCheck className="w-4 h-4 text-amber-700 flex-shrink-0" />
                  <span>{profileSourceNotice}</span>
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
                {/* 1. State – searchable dropdown */}
                <SearchableDropdown
                  id="mi-state-select"
                  label="1. State *"
                  value={draftState}
                  onChange={handleStateChange}
                  options={statesList}
                  placeholder="Select State..."
                  searchPlaceholder="Search state..."
                  emptyMessage="No matching state found"
                />

                {/* 2. District – dropdown filtered by selected state */}
                <SearchableDropdown
                  id="mi-district-select"
                  label="2. District"
                  value={draftDistrict}
                  onChange={handleDistrictChange}
                  options={districtsList}
                  placeholder={draftState ? 'Select District...' : 'Select State first'}
                  searchPlaceholder="Search district..."
                  emptyMessage={draftState ? 'No districts found' : 'Select a state first'}
                  disabled={!draftState}
                />

                {/* 3. Taluk – dropdown filtered by selected district, where supported */}
                <SearchableDropdown
                  id="mi-taluk-select"
                  label="3. Taluk"
                  value={draftTaluk}
                  onChange={(val) => {
                    setDraftTaluk(val);
                    if (draftSourceOrigin === 'gps_edited') setDraftSourceOrigin('manual');
                  }}
                  options={taluksList}
                  placeholder={
                    !draftDistrict
                      ? 'Select District first'
                      : loadingCatalog
                      ? 'Loading taluks...'
                      : taluksSupported
                      ? 'Select Taluk (optional)...'
                      : 'Not supported for district'
                  }
                  searchPlaceholder="Search taluk..."
                  emptyMessage={
                    taluksSupported
                      ? 'No matching taluk'
                      : 'Taluk list unavailable for this district'
                  }
                  disabled={!draftDistrict || !taluksSupported}
                  helperText={
                    draftDistrict && !loadingCatalog && !taluksSupported
                      ? 'Taluk dropdown not available for this district (optional)'
                      : talukSource && taluksSupported
                      ? `Source: ${talukSource}`
                      : ''
                  }
                />

                {/* 4. Village / City – searchable input */}
                <div ref={placeBoxRef} className="relative text-xs">
                  <label htmlFor="mi-village-input" className="block text-gray-700 font-semibold mb-1">
                    4. Village / City
                  </label>
                  <div className="relative">
                    <Search className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-2.5" />
                    <input
                      id="mi-village-input"
                      type="text"
                      value={draftVillage}
                      onFocus={() => setShowPlaceDropdown(true)}
                      onChange={(e) => {
                        setDraftVillage(e.target.value);
                        setDraftPlaceCoords(null);
                        setShowPlaceDropdown(true);
                        if (draftSourceOrigin === 'gps_edited') setDraftSourceOrigin('manual');
                      }}
                      placeholder="Search or enter village/city..."
                      className="w-full pl-8 pr-7 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest bg-white"
                    />
                    {searchingPlaces && (
                      <Loader2 className="w-3.5 h-3.5 text-forest animate-spin absolute right-2.5 top-2.5" />
                    )}
                  </div>

                  {showPlaceDropdown && draftVillage.trim().length >= 2 && (
                    <div className="absolute z-30 mt-1.5 w-full bg-white rounded-xl border border-gray-200 shadow-xl overflow-hidden max-h-52 overflow-y-auto">
                      {searchingPlaces ? (
                        <div className="px-3 py-2.5 text-[11px] text-gray-500">Searching genuine places...</div>
                      ) : placeSuggestions.length === 0 ? (
                        <div className="px-3 py-2.5 text-[11px] text-gray-500">
                          No directory match found — you may keep &ldquo;{draftVillage.trim()}&rdquo;.
                        </div>
                      ) : (
                        <ul className="divide-y divide-gray-50">
                          {placeSuggestions.map((pl, idx) => (
                            <li
                              key={`${pl.name}-${pl.postcode || idx}`}
                              onClick={() => {
                                setDraftVillage(pl.name);
                                if (!draftState && pl.state) setDraftState(pl.state);
                                if (!draftDistrict && pl.district) setDraftDistrict(pl.district);
                                if (!draftTaluk && pl.taluk) setDraftTaluk(pl.taluk);
                                if (pl.latitude != null && pl.longitude != null) {
                                  setDraftPlaceCoords({ latitude: pl.latitude, longitude: pl.longitude });
                                }
                                setShowPlaceDropdown(false);
                              }}
                              className="px-3 py-2 hover:bg-forest-50 cursor-pointer"
                            >
                              <div className="font-semibold text-gray-900">{pl.name}</div>
                              <div className="text-[10px] text-gray-500">
                                {[pl.taluk, pl.district, pl.state, pl.postcode].filter(Boolean).join(', ')} • {pl.source}
                              </div>
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                  )}
                </div>

                {/* 5. Agricultural Market / Mandi – searchable dropdown */}
                <SearchableDropdown
                  id="mi-mandi-select"
                  label="5. Agricultural Market / Mandi"
                  value={draftMarket}
                  onChange={(val) => {
                    setDraftMarket(val);
                    setValidationError('');
                  }}
                  options={mandiDropdownOptions}
                  placeholder={
                    !draftState
                      ? 'Select State first'
                      : loadingCatalog
                      ? 'Loading mandis...'
                      : mandisList.length === 0
                      ? 'No mandi records available'
                      : 'All district mandis / choose...'
                  }
                  searchPlaceholder="Search available mandi..."
                  emptyMessage={
                    draftDistrict
                      ? `No available mandi records in ${draftDistrict}`
                      : 'No available mandi records'
                  }
                  disabled={!draftState || mandisList.length === 0}
                  helperText={
                    draftState && !loadingCatalog && mandisList.length === 0
                      ? `No available mandi records for ${draftDistrict ? `${draftDistrict}, ` : ''}${draftState}`
                      : mandisList.length > 0
                      ? `${mandisList.length} actual mandi(s) available`
                      : ''
                  }
                />
              </div>

              {/* Action Row & Opt-In Profile Update */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-2 border-t border-gray-100 text-xs">
                <div className="flex flex-wrap items-center gap-3">
                  {user && (
                    <label className="inline-flex items-center gap-2 text-[11px] text-gray-600 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={updateProfileToo}
                        onChange={(e) => setUpdateProfileToo(e.target.checked)}
                        className="rounded border-gray-300 text-forest focus:ring-forest"
                      />
                      <span>Also update my saved Farmer Profile address (opt-in only)</span>
                    </label>
                  )}
                  <span className="text-[10px] text-gray-500">
                    Market Intelligence selections are saved separately from your profile by default.
                  </span>
                </div>

                <div className="flex items-center gap-2 self-end sm:self-auto">
                  {activeLocation && (
                    <button
                      type="button"
                      onClick={() => setSelectorOpen(false)}
                      className="px-3.5 py-2 rounded-xl border border-gray-300 text-gray-700 font-semibold hover:bg-gray-50"
                    >
                      Cancel
                    </button>
                  )}
                  <button
                    type="submit"
                    disabled={validating || !draftState}
                    className="px-5 py-2 rounded-xl bg-forest text-white font-bold hover:bg-forest-light shadow-sm transition-all flex items-center gap-1.5 disabled:opacity-50"
                  >
                    {validating ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <CheckCircle2 className="w-3.5 h-3.5" />}
                    <span>Apply Location</span>
                  </button>
                </div>
              </div>
            </form>
          )}
        </div>
      )}

      {/* Nearby Mandis / Available District Mandis Results Drawer */}
      {nearbyMandisResult && (
        <div className="p-4 sm:p-5 bg-earth-subtle/40 border-t border-earth-border space-y-3 text-xs">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <h3 className="font-bold text-gray-900 flex items-center gap-1.5">
                <Store className="w-4 h-4 text-forest" />
                Nearby & Available Agricultural Mandis
                {selectedCrop ? ` (${selectedCrop})` : ''}
              </h3>
              <p className="text-[11px] text-gray-500">
                {nearbyMandisResult.coordinates_used
                  ? 'Distances computed from actual coordinates when mandi coordinates are available.'
                  : 'Showing actual available mandis in the selected area (distance calculated only when actual coordinates exist).'}
              </p>
            </div>
            <span className="text-[11px] font-semibold text-gray-600">
              {nearbyMandisResult.mandis?.length || 0} Mandi(s) Found
            </span>
          </div>

          {nearbyMandisResult.message && (
            <div className="p-2.5 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-[11px] flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-amber-600 flex-shrink-0" />
              <span>{nearbyMandisResult.message}</span>
            </div>
          )}

          {nearbyMandisResult.mandis?.length > 0 && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
              {nearbyMandisResult.mandis.map((m) => {
                const isSelectedMandi =
                  activeLocation?.marketName &&
                  activeLocation.marketName.toLowerCase() === m.market_name.toLowerCase();
                return (
                  <div
                    key={`${m.state}-${m.district}-${m.market_name}`}
                    className={`p-3 rounded-xl border bg-white flex flex-col justify-between gap-2 transition-all ${
                      isSelectedMandi ? 'border-forest ring-1 ring-forest/30 bg-forest-50/30' : 'border-earth-border'
                    }`}
                  >
                    <div className="space-y-1">
                      <div className="flex items-start justify-between gap-2">
                        <span className="font-bold text-gray-900 leading-snug">{m.market_name}</span>
                        {m.coordinates_available && m.distance_km != null ? (
                          <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold flex-shrink-0">
                            {m.distance_km} km
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 rounded-full bg-gray-100 text-gray-500 text-[10px] font-medium flex-shrink-0">
                            Dist. N/A
                          </span>
                        )}
                      </div>
                      <p className="text-[11px] text-gray-500">
                        {m.district}, {m.state}
                      </p>

                      {m.has_crop_price ? (
                        <div className="pt-1 text-[11px] text-forest font-bold">
                          Modal: ₹{m.modal_price?.toLocaleString()} /{m.unit || 'Quintal'}
                          {m.min_price != null && m.max_price != null && (
                            <span className="font-normal text-gray-600 block">
                              Range: ₹{m.min_price.toLocaleString()} − ₹{m.max_price.toLocaleString()} ({m.reporting_date})
                            </span>
                          )}
                        </div>
                      ) : (
                        <p className="pt-1 text-[10px] text-amber-700 font-medium">
                          No {selectedCrop || 'crop'} price reported today
                        </p>
                      )}
                    </div>

                    <button
                      type="button"
                      onClick={() => onSelectNearbyMandi(m)}
                      className={`w-full py-1.5 rounded-lg font-bold text-[11px] transition-colors ${
                        isSelectedMandi
                          ? 'bg-forest text-white'
                          : 'bg-forest-50 hover:bg-forest hover:text-white text-forest border border-forest/20'
                      }`}
                    >
                      {isSelectedMandi ? 'Selected Market' : 'Select Market'}
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default MarketLocationSelector;
