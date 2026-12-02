import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useAssistant } from '../../context/AssistantContext';
import { useLanguage } from '../../i18n';
import api from '../../services/api';
import { authService } from '../../services/authService';
import VoiceFieldButton from '../../components/voice/VoiceFieldButton';
import {
  User,
  CheckCircle2,
  AlertCircle,
  Save,
  Languages,
  MapPin,
  Building,
  Tractor,
  Mic,
  Sparkles,
  ArrowRight,
  ShieldCheck,
  Clock,
  Check,
  RefreshCw
} from 'lucide-react';

const Profile = () => {
  const { user, updateUser, isFarmer, isBuyer, isEquipmentOwner } = useAuth();
  const isTransport = user?.role === 'TRANSPORT';
  const isStorage = user?.role === 'STORAGE';
  const isAdmin = user?.role === 'ADMIN';
  const { openVoiceProfileBuilder } = useAssistant();
  const { currentLang, changeLanguage, t, languages } = useLanguage();

  const [name, setName] = useState(user?.name || '');
  const [email, setEmail] = useState(user?.email || '');
  const [location, setLocation] = useState(user?.location || '');
  const [selectedLanguage, setSelectedLanguage] = useState(user?.preferred_language || currentLang || 'en');

  // Farmer specific fields
  const [farmSize, setFarmSize] = useState('');
  const [landUnit, setLandUnit] = useState('acres');
  const [primaryCrops, setPrimaryCrops] = useState('');
  const [cropVarieties, setCropVarieties] = useState('');
  const [farmName, setFarmName] = useState('');
  const [village, setVillage] = useState('');
  const [taluk, setTaluk] = useState('');
  const [district, setDistrict] = useState('');
  const [stateName, setStateName] = useState('');
  const [irrigationType, setIrrigationType] = useState('');
  const [farmingMethod, setFarmingMethod] = useState('');
  const [farmingExperience, setFarmingExperience] = useState('');
  const [upiId, setUpiId] = useState('');

  // Buyer specific fields
  const [businessName, setBusinessName] = useState('');
  const [representativeName, setRepresentativeName] = useState('');
  const [gstNumber, setGstNumber] = useState('');
  const [businessType, setBusinessType] = useState('');
  const [businessLocation, setBusinessLocation] = useState('');
  const [preferredCrops, setPreferredCrops] = useState('');
  const [requiredQuantities, setRequiredQuantities] = useState('');
  const [purchasingCapacity, setPurchasingCapacity] = useState('');
  const [deliveryLocations, setDeliveryLocations] = useState('');
  const [verificationStatus, setVerificationStatus] = useState('PENDING');

  // Transport, Storage, Admin fields
  const [companyName, setCompanyName] = useState('');
  const [contactPerson, setContactPerson] = useState('');
  const [vehicleType, setVehicleType] = useState('');
  const [vehicleNumber, setVehicleNumber] = useState('');
  const [maxCapacityTonnes, setMaxCapacityTonnes] = useState('');
  const [baseRatePerKm, setBaseRatePerKm] = useState('');
  const [operatingRoutes, setOperatingRoutes] = useState('');
  const [cropCategoriesHandled, setCropCategoriesHandled] = useState('');
  const [facilityName, setFacilityName] = useState('');
  const [warehouseType, setWarehouseType] = useState('');
  const [storageAddress, setStorageAddress] = useState('');
  const [totalCapacityTonnes, setTotalCapacityTonnes] = useState('');
  const [availableCapacityTonnes, setAvailableCapacityTonnes] = useState('');
  const [monthlyRatePerQuintal, setMonthlyRatePerQuintal] = useState('');
  const [temperatureManagement, setTemperatureManagement] = useState('');
  const [department, setDepartment] = useState('');
  const [designation, setDesignation] = useState('');
  const [managedRegion, setManagedRegion] = useState('');
  const [responsibilities, setResponsibilities] = useState('');
  // Equipment Owner fields
  const [ownerType, setOwnerType] = useState('Individual Owner');
  const [ownerServiceAreas, setOwnerServiceAreas] = useState('');
  const [ownerWorkingHours, setOwnerWorkingHours] = useState('');
  const [ownerAddress, setOwnerAddress] = useState('');
  const [ownerGstReg, setOwnerGstReg] = useState('');

  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    loadProfile();
  }, []);

  const loadProfile = async () => {
    try {
      const data = await authService.getProfile();
      setName(data.name || '');
      setEmail(data.email || '');
      setLocation(data.location || '');
      setSelectedLanguage(data.preferred_language || 'en');

      if (data.farmer_profile) {
        const fp = data.farmer_profile;
        setFarmSize(fp.farm_size_acres ? String(fp.farm_size_acres) : '');
        setLandUnit(fp.land_unit || 'acres');
        setPrimaryCrops(fp.primary_crops || '');
        setCropVarieties(fp.crop_varieties || '');
        setFarmName(fp.farm_name || '');
        setVillage(fp.village || '');
        setTaluk(fp.taluk || '');
        setDistrict(fp.district || '');
        setStateName(fp.state || '');
        setIrrigationType(fp.irrigation_type || '');
        setFarmingMethod(fp.farming_method || '');
        setFarmingExperience(fp.farming_experience_years ? String(fp.farming_experience_years) : '');
        setUpiId(fp.upi_id || '');
      }

      if (data.buyer_profile) {
        const bp = data.buyer_profile;
        setBusinessName(bp.business_name || '');
        setRepresentativeName(bp.representative_name || '');
        setGstNumber(bp.gst_number || '');
        setBusinessType(bp.business_type || '');
        setBusinessLocation(bp.business_location || '');
        setPreferredCrops(bp.preferred_crops || '');
        setRequiredQuantities(bp.required_quantities || '');
        setPurchasingCapacity(bp.purchasing_capacity || '');
        setDeliveryLocations(bp.delivery_locations || '');
        setVerificationStatus(bp.verification_status || 'PENDING');
      }

      if (data.transport_profile) {
        const tp = data.transport_profile;
        setCompanyName(tp.company_name || '');
        setContactPerson(tp.contact_person || '');
        setVehicleType(tp.vehicle_type || '');
        setVehicleNumber(tp.vehicle_number || '');
        setMaxCapacityTonnes(tp.max_capacity_tonnes ? String(tp.max_capacity_tonnes) : '');
        setBaseRatePerKm(tp.base_rate_per_km ? String(tp.base_rate_per_km) : '');
        setOperatingRoutes(tp.operating_routes || '');
        setCropCategoriesHandled(tp.crop_categories_handled || '');
        setVerificationStatus(tp.verification_status || 'PENDING');
      }

      if (data.storage_profile) {
        const sp = data.storage_profile;
        setCompanyName(sp.company_name || '');
        setContactPerson(sp.contact_person || '');
        setFacilityName(sp.facility_name || '');
        setWarehouseType(sp.warehouse_type || '');
        setStorageAddress(sp.address || '');
        setTotalCapacityTonnes(sp.total_capacity_tonnes ? String(sp.total_capacity_tonnes) : '');
        setAvailableCapacityTonnes(sp.available_capacity_tonnes ? String(sp.available_capacity_tonnes) : '');
        setMonthlyRatePerQuintal(sp.monthly_rate_per_quintal ? String(sp.monthly_rate_per_quintal) : '');
        setTemperatureManagement(sp.temperature_management || '');
        setVerificationStatus(sp.verification_status || 'PENDING');
      }

      if (data.admin_profile) {
        const ap = data.admin_profile;
        setDepartment(ap.department || '');
        setDesignation(ap.designation || '');
        setManagedRegion(ap.managed_region || '');
        setResponsibilities(ap.responsibilities || '');
      }

      if (data.equipment_owner_profile) {
        const eop = data.equipment_owner_profile;
        setBusinessName(eop.business_name || '');
        setOwnerType(eop.owner_type || 'Individual Owner');
        setOwnerServiceAreas(eop.service_areas || '');
        setOwnerWorkingHours(eop.working_hours || '');
        setOwnerAddress(eop.address || '');
        setOwnerGstReg(eop.gst_or_reg_number || '');
        setVerificationStatus(eop.verification_status || 'PENDING');
      }
    } catch (err) {
      console.error('Failed to load profile details', err);
    }
  };

  const currentProfileData = {
    name,
    location,
    preferred_language: selectedLanguage,
    ...(farmSize ? { farm_size_acres: parseFloat(farmSize) } : {}),
    land_unit: landUnit,
    ...(primaryCrops ? { primary_crops: primaryCrops } : {}),
    ...(cropVarieties ? { crop_varieties: cropVarieties } : {}),
    ...(farmName ? { farm_name: farmName } : {}),
    ...(village ? { village } : {}),
    ...(taluk ? { taluk } : {}),
    ...(district ? { district } : {}),
    ...(stateName ? { state: stateName } : {}),
    ...(irrigationType ? { irrigation_type: irrigationType } : {}),
    ...(farmingMethod ? { farming_method: farmingMethod } : {}),
    ...(farmingExperience ? { farming_experience_years: parseInt(farmingExperience, 10) } : {}),
    ...(upiId ? { upi_id: upiId } : {}),
    ...(businessName ? { business_name: businessName } : {}),
    ...(representativeName ? { representative_name: representativeName } : {}),
    ...(businessType ? { business_type: businessType } : {}),
    ...(businessLocation ? { business_location: businessLocation } : {}),
    ...(preferredCrops ? { preferred_crops: preferredCrops } : {}),
    ...(requiredQuantities ? { required_quantities: requiredQuantities } : {}),
    ...(purchasingCapacity ? { purchasing_capacity: purchasingCapacity } : {}),
    ...(deliveryLocations ? { delivery_locations: deliveryLocations } : {}),
    ...(companyName ? { company_name: companyName } : {}),
    ...(contactPerson ? { contact_person: contactPerson } : {}),
    ...(vehicleType ? { vehicle_type: vehicleType } : {}),
    ...(vehicleNumber ? { vehicle_number: vehicleNumber } : {}),
    ...(maxCapacityTonnes ? { max_capacity_tonnes: parseFloat(maxCapacityTonnes) } : {}),
    ...(baseRatePerKm ? { base_rate_per_km: parseFloat(baseRatePerKm) } : {}),
    ...(operatingRoutes ? { operating_routes: operatingRoutes } : {}),
    ...(cropCategoriesHandled ? { crop_categories_handled: cropCategoriesHandled } : {}),
    ...(facilityName ? { facility_name: facilityName } : {}),
    ...(warehouseType ? { warehouse_type: warehouseType } : {}),
    ...(storageAddress ? { address: storageAddress } : {}),
    ...(totalCapacityTonnes ? { total_capacity_tonnes: parseFloat(totalCapacityTonnes) } : {}),
    ...(availableCapacityTonnes ? { available_capacity_tonnes: parseFloat(availableCapacityTonnes) } : {}),
    ...(monthlyRatePerQuintal ? { monthly_rate_per_quintal: parseFloat(monthlyRatePerQuintal) } : {}),
    ...(temperatureManagement ? { temperature_management: temperatureManagement } : {}),
    ...(department ? { department } : {}),
    ...(designation ? { designation } : {}),
    ...(managedRegion ? { managed_region: managedRegion } : {}),
    ...(responsibilities ? { responsibilities } : {})
  };

  // Called AFTER user explicitly reviewed the diff & clicked Confirm inside Voice Profile Builder
  const handleVoiceProfileUpdate = async (v) => {
    if (!v) return;

    setLoading(true);
    setError('');
    setSuccess('');

    try {
      const payload = {
        name: v.name || name,
        email: email || undefined,
        location: v.location || location,
        preferred_language: v.preferred_language || selectedLanguage,

        farm_size_acres: isFarmer ? (v.farm_size_acres !== undefined ? v.farm_size_acres : (farmSize ? parseFloat(farmSize) : undefined)) : undefined,
        land_unit: isFarmer ? (v.land_unit || landUnit) : undefined,
        primary_crops: isFarmer ? (v.primary_crops !== undefined ? v.primary_crops : primaryCrops) : undefined,
        crop_varieties: isFarmer ? (v.crop_varieties !== undefined ? v.crop_varieties : cropVarieties) : undefined,
        farm_name: isFarmer ? (v.farm_name !== undefined ? v.farm_name : farmName) : undefined,
        village: isFarmer ? (v.village !== undefined ? v.village : village) : undefined,
        taluk: isFarmer ? (v.taluk !== undefined ? v.taluk : taluk) : undefined,
        district: isFarmer ? (v.district !== undefined ? v.district : district) : undefined,
        state: isFarmer ? (v.state !== undefined ? v.state : stateName) : undefined,
        irrigation_type: isFarmer ? (v.irrigation_type !== undefined ? v.irrigation_type : irrigationType) : undefined,
        farming_method: isFarmer ? (v.farming_method !== undefined ? v.farming_method : farmingMethod) : undefined,
        farming_experience_years: isFarmer ? (v.farming_experience_years !== undefined ? v.farming_experience_years : (farmingExperience ? parseInt(farmingExperience, 10) : undefined)) : undefined,
        upi_id: isFarmer ? (upiId || undefined) : undefined,

        business_name: isBuyer ? (v.business_name !== undefined ? v.business_name : businessName) : (isEquipmentOwner ? (v.business_name !== undefined ? v.business_name : businessName) : undefined),
        owner_name: isEquipmentOwner ? (v.owner_name !== undefined ? v.owner_name : (v.name || name)) : undefined,
        owner_type: isEquipmentOwner ? (v.owner_type !== undefined ? v.owner_type : ownerType) : undefined,
        service_areas: isEquipmentOwner ? (v.service_areas !== undefined ? v.service_areas : ownerServiceAreas) : undefined,
        working_hours: isEquipmentOwner ? (v.working_hours !== undefined ? v.working_hours : ownerWorkingHours) : undefined,
        representative_name: isBuyer ? (v.representative_name !== undefined ? v.representative_name : representativeName) : undefined,
        gst_number: isBuyer ? (gstNumber || undefined) : undefined,
        business_type: isBuyer ? (v.business_type !== undefined ? v.business_type : businessType) : undefined,
        business_location: isBuyer ? (v.business_location !== undefined ? v.business_location : businessLocation) : undefined,
        preferred_crops: isBuyer ? (v.preferred_crops !== undefined ? v.preferred_crops : preferredCrops) : undefined,
        required_quantities: isBuyer ? (v.required_quantities !== undefined ? v.required_quantities : requiredQuantities) : undefined,
        purchasing_capacity: isBuyer ? (v.purchasing_capacity !== undefined ? v.purchasing_capacity : purchasingCapacity) : undefined,
        delivery_locations: isBuyer ? (v.delivery_locations !== undefined ? v.delivery_locations : deliveryLocations) : undefined,

        company_name: (isTransport || isStorage) ? (v.company_name !== undefined ? v.company_name : companyName) : undefined,
        contact_person: (isTransport || isStorage) ? (v.contact_person !== undefined ? v.contact_person : contactPerson) : undefined,
        vehicle_type: isTransport ? (v.vehicle_type !== undefined ? v.vehicle_type : vehicleType) : undefined,
        vehicle_number: isTransport ? (v.vehicle_number !== undefined ? v.vehicle_number : vehicleNumber) : undefined,
        max_capacity_tonnes: isTransport && (v.max_capacity_tonnes ?? maxCapacityTonnes) ? parseFloat(v.max_capacity_tonnes ?? maxCapacityTonnes) : undefined,
        base_rate_per_km: isTransport && (v.base_rate_per_km ?? baseRatePerKm) ? parseFloat(v.base_rate_per_km ?? baseRatePerKm) : undefined,
        operating_routes: isTransport ? (v.operating_routes !== undefined ? v.operating_routes : operatingRoutes) : undefined,
        crop_categories_handled: isTransport ? (v.crop_categories_handled !== undefined ? v.crop_categories_handled : cropCategoriesHandled) : undefined,

        facility_name: isStorage ? (v.facility_name !== undefined ? v.facility_name : facilityName) : undefined,
        warehouse_type: isStorage ? (v.warehouse_type !== undefined ? v.warehouse_type : warehouseType) : undefined,
        address: isStorage ? (v.address !== undefined ? v.address : storageAddress) : undefined,
        total_capacity_tonnes: isStorage && (v.total_capacity_tonnes ?? totalCapacityTonnes) ? parseFloat(v.total_capacity_tonnes ?? totalCapacityTonnes) : undefined,
        available_capacity_tonnes: isStorage && (v.available_capacity_tonnes ?? availableCapacityTonnes) ? parseFloat(v.available_capacity_tonnes ?? availableCapacityTonnes) : undefined,
        monthly_rate_per_quintal: isStorage && (v.monthly_rate_per_quintal ?? monthlyRatePerQuintal) ? parseFloat(v.monthly_rate_per_quintal ?? monthlyRatePerQuintal) : undefined,
        temperature_management: isStorage ? (v.temperature_management !== undefined ? v.temperature_management : temperatureManagement) : undefined,

        department: isAdmin ? (v.department !== undefined ? v.department : department) : undefined,
        designation: isAdmin ? (v.designation !== undefined ? v.designation : designation) : undefined,
        managed_region: isAdmin ? (v.managed_region !== undefined ? v.managed_region : managedRegion) : undefined,
        responsibilities: isAdmin ? (v.responsibilities !== undefined ? v.responsibilities : responsibilities) : undefined
      };

      const res = await authService.updateProfile(payload);
      updateUser(res);
      if (payload.preferred_language) {
        changeLanguage(payload.preferred_language);
      }
      await loadProfile();
      setSuccess('Confirmed! Your profile updates have been saved using the Voice Assistant.');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to update profile');
    } finally {
      setLoading(false);
    }
  };

  const launchVoiceProfileUpdate = () => {
    openVoiceProfileBuilder({
      role: user?.role || 'FARMER',
      initialProfile: currentProfileData,
      isExistingProfile: true,
      mode: 'ask_intent',
      onComplete: handleVoiceProfileUpdate
    });
  };

  const handleManualSave = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setSuccess('');

    try {
      const payload = {
        name,
        email: email || undefined,
        location,
        preferred_language: selectedLanguage,

        // Farmer specifics
        farm_size_acres: isFarmer && farmSize ? parseFloat(farmSize) : undefined,
        land_unit: isFarmer ? (landUnit || undefined) : undefined,
        primary_crops: isFarmer ? (primaryCrops || undefined) : undefined,
        crop_varieties: isFarmer ? (cropVarieties || undefined) : undefined,
        farm_name: isFarmer ? (farmName || undefined) : undefined,
        village: isFarmer ? (village || undefined) : undefined,
        taluk: isFarmer ? (taluk || undefined) : undefined,
        district: isFarmer ? (district || undefined) : undefined,
        state: isFarmer ? (stateName || undefined) : undefined,
        irrigation_type: isFarmer ? (irrigationType || undefined) : undefined,
        farming_method: isFarmer ? (farmingMethod || undefined) : undefined,
        farming_experience_years: isFarmer && farmingExperience ? parseInt(farmingExperience, 10) : undefined,
        upi_id: isFarmer ? (upiId || undefined) : undefined,

        // Buyer & Equipment Owner business fields
        business_name: (isBuyer || isEquipmentOwner) ? (businessName || undefined) : undefined,
        owner_name: isEquipmentOwner ? (name || undefined) : undefined,
        owner_type: isEquipmentOwner ? (ownerType || undefined) : undefined,
        gst_or_reg_number: isEquipmentOwner ? (ownerGstReg || undefined) : undefined,
        service_areas: isEquipmentOwner ? (ownerServiceAreas || undefined) : undefined,
        working_hours: isEquipmentOwner ? (ownerWorkingHours || undefined) : undefined,
        address: isStorage ? (storageAddress || undefined) : (isEquipmentOwner ? (ownerAddress || location || undefined) : undefined),
        representative_name: isBuyer ? (representativeName || undefined) : undefined,
        gst_number: isBuyer ? (gstNumber || undefined) : undefined,
        business_type: isBuyer ? (businessType || undefined) : undefined,
        business_location: isBuyer ? (businessLocation || undefined) : undefined,
        preferred_crops: isBuyer ? (preferredCrops || undefined) : undefined,
        required_quantities: isBuyer ? (requiredQuantities || undefined) : undefined,
        purchasing_capacity: isBuyer ? (purchasingCapacity || undefined) : undefined,
        delivery_locations: isBuyer ? (deliveryLocations || undefined) : undefined,

        company_name: (isTransport || isStorage) ? (companyName || undefined) : undefined,
        contact_person: (isTransport || isStorage) ? (contactPerson || undefined) : undefined,
        vehicle_type: isTransport ? (vehicleType || undefined) : undefined,
        vehicle_number: isTransport ? (vehicleNumber || undefined) : undefined,
        max_capacity_tonnes: isTransport && maxCapacityTonnes ? parseFloat(maxCapacityTonnes) : undefined,
        base_rate_per_km: isTransport && baseRatePerKm ? parseFloat(baseRatePerKm) : undefined,
        operating_routes: isTransport ? (operatingRoutes || undefined) : undefined,
        crop_categories_handled: isTransport ? (cropCategoriesHandled || undefined) : undefined,

        facility_name: isStorage ? (facilityName || undefined) : undefined,
        warehouse_type: isStorage ? (warehouseType || undefined) : undefined,
        total_capacity_tonnes: isStorage && totalCapacityTonnes ? parseFloat(totalCapacityTonnes) : undefined,
        available_capacity_tonnes: isStorage && availableCapacityTonnes ? parseFloat(availableCapacityTonnes) : undefined,
        monthly_rate_per_quintal: isStorage && monthlyRatePerQuintal ? parseFloat(monthlyRatePerQuintal) : undefined,
        temperature_management: isStorage ? (temperatureManagement || undefined) : undefined,

        department: isAdmin ? (department || undefined) : undefined,
        designation: isAdmin ? (designation || undefined) : undefined,
        managed_region: isAdmin ? (managedRegion || undefined) : undefined,
        responsibilities: isAdmin ? (responsibilities || undefined) : undefined
      };

      const res = await authService.updateProfile(payload);
      updateUser(res);
      changeLanguage(selectedLanguage);
      await loadProfile();
      setSuccess('Profile details saved successfully!');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to update profile');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-black text-gray-900 flex items-center gap-2">
            <User className="w-6 h-6 text-forest" />
            User Profile & Operational Details
          </h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Manage your credentials, land/firm records, and preferred language with voice or manual controls
          </p>
        </div>

        {/* VOICE UPDATE BUTTON */}
        <button
          type="button"
          onClick={launchVoiceProfileUpdate}
          className="px-4 py-2.5 bg-forest hover:bg-forest-light text-white font-bold rounded-xl shadow-md flex items-center gap-2 text-xs transition-all transform hover:scale-[1.02]"
        >
          <Mic className="w-4 h-4 text-harvest animate-pulse" />
          <span>Update Profile Using Voice</span>
        </button>
      </div>

      {success && (
        <div className="p-3.5 rounded-xl bg-green-50 border border-green-200 text-green-800 text-xs flex items-center gap-2 font-bold animate-fadeIn">
          <CheckCircle2 className="w-4 h-4 text-green-600 flex-shrink-0" />
          <span>{success}</span>
        </div>
      )}

      {error && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* MAIN FORM */}
      <form onSubmit={handleManualSave} className="bg-white p-6 rounded-2xl border border-earth-border shadow-sm space-y-4 text-xs">
        {/* Account Header Badge */}
        <div className="flex items-center justify-between p-3.5 bg-earth-subtle/50 rounded-xl border border-earth-border">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-forest text-white font-black text-base flex items-center justify-center shadow-inner">
              {user?.name?.charAt(0)}
            </div>
            <div>
              <h3 className="text-sm font-bold text-gray-900">{user?.name}</h3>
              <div className="flex items-center gap-2 mt-0.5">
                <span className="text-[10px] font-bold text-forest uppercase px-2 py-0.5 bg-forest-100 rounded">
                  {user?.role} Account
                </span>
                <span className="text-gray-500 text-[11px] font-mono">Mobile: {user?.mobile}</span>
              </div>
            </div>
          </div>

          {isBuyer && (
            <div className="text-right">
              <span className={`text-[10px] font-bold uppercase px-2.5 py-1 rounded-full border ${
                verificationStatus === 'VERIFIED'
                  ? 'bg-green-50 border-green-300 text-green-700'
                  : 'bg-amber-50 border-amber-300 text-amber-700'
              }`}>
                {verificationStatus === 'VERIFIED' ? '✓ Verified Buyer' : 'Verification: Pending'}
              </span>
            </div>
          )}
        </div>

        {/* Basic Fields */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="font-bold text-gray-700">Full Name</label>
              <VoiceFieldButton
                value={name}
                onTranscriptChange={(val) => setName(val)}
                language={selectedLanguage}
                label="Full Name"
              />
            </div>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
            />
          </div>

          <div>
            <label className="block font-bold text-gray-700 mb-1">Email Address</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="font-bold text-gray-700">Location / Mandi Hub</label>
              <VoiceFieldButton
                value={location}
                onTranscriptChange={(val) => setLocation(val)}
                language={selectedLanguage}
                label="Location"
              />
            </div>
            <input
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
            />
          </div>

          <div>
            <label className="block font-bold text-gray-700 mb-1">Preferred Language</label>
            <select
              value={selectedLanguage}
              onChange={(e) => setSelectedLanguage(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white focus:outline-none focus:ring-1 focus:ring-forest"
            >
              {languages.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.name} ({l.native}) {l.supported ? '✓ Supported' : ''}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* FARMER PROFILE EXPANDED FIELDS */}
        {isFarmer && (
          <div className="p-4 bg-forest-50/60 rounded-2xl border border-forest-100 space-y-3.5">
            <h4 className="font-bold text-forest text-xs flex items-center gap-1.5 border-b border-forest-100 pb-2">
              <Tractor className="w-4 h-4 text-forest" />
              Agricultural Land & Farm Profile
            </h4>

            {/* Village, Taluk, District, State */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">Village</label>
                  <VoiceFieldButton
                    value={village}
                    onTranscriptChange={(val) => setVillage(val)}
                    language={selectedLanguage}
                    label="Village"
                  />
                </div>
                <input
                  type="text"
                  value={village}
                  onChange={(e) => setVillage(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. Hunsur"
                />
              </div>
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">Taluk</label>
                </div>
                <input
                  type="text"
                  value={taluk}
                  onChange={(e) => setTaluk(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. Hunsur"
                />
              </div>
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">District</label>
                  <VoiceFieldButton
                    value={district}
                    onTranscriptChange={(val) => setDistrict(val)}
                    language={selectedLanguage}
                    label="District"
                  />
                </div>
                <input
                  type="text"
                  value={district}
                  onChange={(e) => setDistrict(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. Mysuru"
                />
              </div>
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">State</label>
                  <VoiceFieldButton
                    value={stateName}
                    onTranscriptChange={(val) => setStateName(val)}
                    language={selectedLanguage}
                    label="State"
                  />
                </div>
                <input
                  type="text"
                  value={stateName}
                  onChange={(e) => setStateName(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. Karnataka"
                />
              </div>
            </div>

            {/* Farm Name, Size, Unit */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">Farm Name</label>
                  <VoiceFieldButton
                    value={farmName}
                    onTranscriptChange={(val) => setFarmName(val)}
                    language={selectedLanguage}
                    label="Farm Name"
                  />
                </div>
                <input
                  type="text"
                  value={farmName}
                  onChange={(e) => setFarmName(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. Sri Lakshmi Ag Farm"
                />
              </div>
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">Land Area</label>
                  <VoiceFieldButton
                    value={farmSize}
                    onTranscriptChange={(val) => setFarmSize(val.replace(/[^\d.]/g, ''))}
                    language={selectedLanguage}
                    label="Land Area"
                  />
                </div>
                <input
                  type="number"
                  step="0.5"
                  value={farmSize}
                  onChange={(e) => setFarmSize(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. 5.0"
                />
              </div>
              <div>
                <label className="block font-medium text-gray-700 mb-1">Area Unit</label>
                <select
                  value={landUnit}
                  onChange={(e) => setLandUnit(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                >
                  <option value="acres">Acres</option>
                  <option value="guntas">Guntas</option>
                  <option value="hectares">Hectares</option>
                  <option value="bighas">Bighas</option>
                </select>
              </div>
            </div>

            {/* Irrigation & Farming Method */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block font-medium text-gray-700 mb-1">Irrigation Source</label>
                <select
                  value={irrigationType}
                  onChange={(e) => setIrrigationType(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                >
                  <option value="">Select Irrigation...</option>
                  <option value="Drip">Drip Irrigation</option>
                  <option value="Borewell">Borewell / Tube Well</option>
                  <option value="Canal">Canal Irrigation</option>
                  <option value="Rainfed">Rainfed / Dryland</option>
                  <option value="Sprinkler">Sprinkler System</option>
                </select>
              </div>
              <div>
                <label className="block font-medium text-gray-700 mb-1">Farming Method</label>
                <select
                  value={farmingMethod}
                  onChange={(e) => setFarmingMethod(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                >
                  <option value="">Select Farming Method...</option>
                  <option value="Natural / Organic">Natural / Organic (Prakritik)</option>
                  <option value="Conventional">Conventional / Chemical</option>
                  <option value="Zero Budget">Zero Budget Natural Farming (ZBNF)</option>
                  <option value="Hydroponic">Hydroponic / Precision</option>
                </select>
              </div>
            </div>

            {/* Crops, Varieties, Experience */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">Primary Crops</label>
                  <VoiceFieldButton
                    value={primaryCrops}
                    onTranscriptChange={(val) => setPrimaryCrops(val)}
                    language={selectedLanguage}
                    label="Primary Crops"
                  />
                </div>
                <input
                  type="text"
                  value={primaryCrops}
                  onChange={(e) => setPrimaryCrops(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. Tomato, Ragi, Onion"
                />
              </div>
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">Crop Varieties</label>
                  <VoiceFieldButton
                    value={cropVarieties}
                    onTranscriptChange={(val) => setCropVarieties(val)}
                    language={selectedLanguage}
                    label="Crop Varieties"
                  />
                </div>
                <input
                  type="text"
                  value={cropVarieties}
                  onChange={(e) => setCropVarieties(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. Sona Masoori, Sharbati"
                />
              </div>
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">Experience (Years)</label>
                  <VoiceFieldButton
                    value={farmingExperience}
                    onTranscriptChange={(val) => setFarmingExperience(val.replace(/\D/g, ''))}
                    language={selectedLanguage}
                    label="Experience"
                  />
                </div>
                <input
                  type="number"
                  value={farmingExperience}
                  onChange={(e) => setFarmingExperience(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. 10"
                />
              </div>
            </div>

            <div>
              <label className="block font-medium text-gray-700 mb-1">UPI ID for Direct Payouts</label>
              <input
                type="text"
                value={upiId}
                onChange={(e) => setUpiId(e.target.value)}
                className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                placeholder="e.g. mobile@upi"
              />
            </div>
          </div>
        )}

        {/* BUYER PROFILE EXPANDED FIELDS */}
        {isBuyer && (
          <div className="p-4 bg-forest-50/60 rounded-2xl border border-forest-100 space-y-3.5">
            <h4 className="font-bold text-forest text-xs flex items-center gap-1.5 border-b border-forest-100 pb-2">
              <Building className="w-4 h-4 text-forest" />
              Commercial Buyer & Procurement Specifications
            </h4>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">Firm / Business Name</label>
                  <VoiceFieldButton
                    value={businessName}
                    onTranscriptChange={(val) => setBusinessName(val)}
                    language={selectedLanguage}
                    label="Firm Name"
                  />
                </div>
                <input
                  type="text"
                  value={businessName}
                  onChange={(e) => setBusinessName(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. Apex Agri Mandi Corp"
                />
              </div>
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">Representative Name</label>
                  <VoiceFieldButton
                    value={representativeName}
                    onTranscriptChange={(val) => setRepresentativeName(val)}
                    language={selectedLanguage}
                    label="Representative"
                  />
                </div>
                <input
                  type="text"
                  value={representativeName}
                  onChange={(e) => setRepresentativeName(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. Anil Kumar"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="block font-medium text-gray-700 mb-1">Business Type</label>
                <select
                  value={businessType}
                  onChange={(e) => setBusinessType(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                >
                  <option value="">Select Business Type...</option>
                  <option value="Wholesaler">Wholesaler / Mandi Trader</option>
                  <option value="Retailer">Retail Chain / Supermarket</option>
                  <option value="Food Processor">Food Processing Unit</option>
                  <option value="Exporter">Exporter</option>
                </select>
              </div>
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">Business Location</label>
                  <VoiceFieldButton
                    value={businessLocation}
                    onTranscriptChange={(val) => setBusinessLocation(val)}
                    language={selectedLanguage}
                    label="Business Location"
                  />
                </div>
                <input
                  type="text"
                  value={businessLocation}
                  onChange={(e) => setBusinessLocation(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. APMC Yard, Yeshwanthpur"
                />
              </div>
              <div>
                <label className="block font-medium text-gray-700 mb-1">GSTIN Number</label>
                <input
                  type="text"
                  value={gstNumber}
                  onChange={(e) => setGstNumber(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. 29AABCU9603R1ZM"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">Preferred Crops</label>
                  <VoiceFieldButton
                    value={preferredCrops}
                    onTranscriptChange={(val) => setPreferredCrops(val)}
                    language={selectedLanguage}
                    label="Preferred Crops"
                  />
                </div>
                <input
                  type="text"
                  value={preferredCrops}
                  onChange={(e) => setPreferredCrops(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. Basmati Rice, Onion"
                />
              </div>
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">Required Quantities</label>
                  <VoiceFieldButton
                    value={requiredQuantities}
                    onTranscriptChange={(val) => setRequiredQuantities(val)}
                    language={selectedLanguage}
                    label="Required Quantities"
                  />
                </div>
                <input
                  type="text"
                  value={requiredQuantities}
                  onChange={(e) => setRequiredQuantities(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. 100 Quintals weekly"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">Purchasing Capacity</label>
                  <VoiceFieldButton
                    value={purchasingCapacity}
                    onTranscriptChange={(val) => setPurchasingCapacity(val)}
                    language={selectedLanguage}
                    label="Capacity"
                  />
                </div>
                <input
                  type="text"
                  value={purchasingCapacity}
                  onChange={(e) => setPurchasingCapacity(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. ₹15 Lakhs monthly"
                />
              </div>
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="font-medium text-gray-700">Delivery Locations</label>
                  <VoiceFieldButton
                    value={deliveryLocations}
                    onTranscriptChange={(val) => setDeliveryLocations(val)}
                    language={selectedLanguage}
                    label="Delivery Locations"
                  />
                </div>
                <input
                  type="text"
                  value={deliveryLocations}
                  onChange={(e) => setDeliveryLocations(e.target.value)}
                  className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  placeholder="e.g. Bengaluru, Hubballi"
                />
              </div>
            </div>
          </div>
        )}

        {/* Transport Provider Section */}
        {isTransport && (
          <div className="p-4 rounded-xl border border-earth-border bg-earth-subtle/30 space-y-3">
            <div className="flex justify-between items-center">
              <h3 className="font-bold text-gray-900">Transport & Logistics Profile</h3>
              <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${verificationStatus === 'VERIFIED' ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'}`}>
                {verificationStatus}
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="font-medium text-gray-700 block mb-1">Transport Company</label>
                <input type="text" value={companyName} onChange={(e) => setCompanyName(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
              <div>
                <label className="font-medium text-gray-700 block mb-1">Vehicle Type</label>
                <input type="text" value={vehicleType} onChange={(e) => setVehicleType(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
              <div>
                <label className="font-medium text-gray-700 block mb-1">Vehicle Number</label>
                <input type="text" value={vehicleNumber} onChange={(e) => setVehicleNumber(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
              <div>
                <label className="font-medium text-gray-700 block mb-1">Max Capacity (Tonnes)</label>
                <input type="number" step="0.5" value={maxCapacityTonnes} onChange={(e) => setMaxCapacityTonnes(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
              <div>
                <label className="font-medium text-gray-700 block mb-1">Operating Routes</label>
                <input type="text" value={operatingRoutes} onChange={(e) => setOperatingRoutes(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
              <div>
                <label className="font-medium text-gray-700 block mb-1">Base Rate (₹/km)</label>
                <input type="number" step="1" value={baseRatePerKm} onChange={(e) => setBaseRatePerKm(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
            </div>
          </div>
        )}

        {/* Storage Provider Section */}
        {isStorage && (
          <div className="p-4 rounded-xl border border-earth-border bg-earth-subtle/30 space-y-3">
            <div className="flex justify-between items-center">
              <h3 className="font-bold text-gray-900">Warehouse & Cold Storage Profile</h3>
              <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${verificationStatus === 'VERIFIED' ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'}`}>
                {verificationStatus}
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="font-medium text-gray-700 block mb-1">Facility Name</label>
                <input type="text" value={facilityName} onChange={(e) => setFacilityName(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
              <div>
                <label className="font-medium text-gray-700 block mb-1">Warehouse Type</label>
                <input type="text" value={warehouseType} onChange={(e) => setWarehouseType(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
              <div>
                <label className="font-medium text-gray-700 block mb-1">Total Capacity (Tonnes)</label>
                <input type="number" step="1" value={totalCapacityTonnes} onChange={(e) => setTotalCapacityTonnes(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
              <div>
                <label className="font-medium text-gray-700 block mb-1">Temperature Management</label>
                <input type="text" value={temperatureManagement} onChange={(e) => setTemperatureManagement(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
            </div>
          </div>
        )}

        {/* Equipment Owner Section */}
        {isEquipmentOwner && (
          <div className="p-4 rounded-xl border border-earth-border bg-earth-subtle/30 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-gray-900">Equipment Owner & Hiring Center Profile</h3>
              <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${verificationStatus === 'VERIFIED' ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-800'}`}>
                {verificationStatus}
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="font-medium text-gray-700 block mb-1">Store / Hiring Center Name</label>
                <input type="text" value={businessName} onChange={(e) => setBusinessName(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
              <div>
                <label className="font-medium text-gray-700 block mb-1">Owner Type</label>
                <select value={ownerType} onChange={(e) => setOwnerType(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white">
                  <option value="Individual Owner">Individual Owner</option>
                  <option value="Custom Hiring Center">Custom Hiring Center</option>
                  <option value="Cooperative Society">Cooperative Society</option>
                  <option value="Equipment Dealer">Authorized Equipment Dealer</option>
                </select>
              </div>
              <div>
                <label className="font-medium text-gray-700 block mb-1">Yard / Store Address</label>
                <input type="text" value={ownerAddress} onChange={(e) => setOwnerAddress(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
              <div>
                <label className="font-medium text-gray-700 block mb-1">Service Areas / Villages</label>
                <input type="text" value={ownerServiceAreas} onChange={(e) => setOwnerServiceAreas(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
              <div>
                <label className="font-medium text-gray-700 block mb-1">Working Hours</label>
                <input type="text" value={ownerWorkingHours} onChange={(e) => setOwnerWorkingHours(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
              <div>
                <label className="font-medium text-gray-700 block mb-1">GST / Registration Number</label>
                <input type="text" value={ownerGstReg} onChange={(e) => setOwnerGstReg(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
            </div>
          </div>
        )}

        {/* Admin Section */}
        {isAdmin && (
          <div className="p-4 rounded-xl border border-earth-border bg-earth-subtle/30 space-y-3">
            <h3 className="font-bold text-gray-900">Administrator Role Profile</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="font-medium text-gray-700 block mb-1">Department</label>
                <input type="text" value={department} onChange={(e) => setDepartment(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
              <div>
                <label className="font-medium text-gray-700 block mb-1">Designation</label>
                <input type="text" value={designation} onChange={(e) => setDesignation(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
              <div className="sm:col-span-2">
                <label className="font-medium text-gray-700 block mb-1">Managed Region & Responsibilities</label>
                <input type="text" value={responsibilities} onChange={(e) => setResponsibilities(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white" />
              </div>
            </div>
          </div>
        )}

        <div className="pt-2 flex justify-end">
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-2.5 rounded-xl bg-forest text-white font-bold text-xs hover:bg-forest-light transition-all flex items-center gap-1.5 shadow-sm disabled:opacity-50"
          >
            <Save className="w-4 h-4" />
            {loading ? 'Saving...' : t('common.save')}
          </button>
        </div>
      </form>

      {/* Module 37: Data Portability & Privacy Controls */}
      {isFarmer && (
        <div className="bg-white rounded-2xl border border-earth-border p-6 shadow-sm space-y-4">
          <div>
            <span className="text-[10px] font-bold text-forest uppercase tracking-wider">
              Module 37: Data Privacy & Portability
            </span>
            <h3 className="text-base font-bold text-gray-900 mt-0.5">Export Your Agricultural Records</h3>
            <p className="text-xs text-gray-500 mt-1">
              You own 100% of your farm and transactional data. Download signed records anytime for bank credit, crop insurance, or tax filings.
            </p>
          </div>

          <div className="flex flex-wrap gap-3 pt-2">
            <button
              type="button"
              onClick={async () => {
                try {
                  const res = await api.get('/export/farmer/json');
                  const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: 'application/json' });
                  const url = URL.createObjectURL(blob);
                  const a = document.createElement('a');
                  a.href = url;
                  a.download = `agriconnect_farmer_data_${user?.id || 'export'}.json`;
                  a.click();
                } catch (err) {
                  alert('Export failed: ' + (err.response?.data?.detail || err.message));
                }
              }}
              className="px-4 py-2 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border border-emerald-200 rounded-xl text-xs font-bold flex items-center gap-2"
            >
              📥 Download Complete Data (JSON)
            </button>

            <button
              type="button"
              onClick={async () => {
                try {
                  const res = await api.get('/export/farmer/csv', { responseType: 'blob' });
                  const blob = new Blob([res.data], { type: 'text/csv' });
                  const url = URL.createObjectURL(blob);
                  const a = document.createElement('a');
                  a.href = url;
                  a.download = `agriconnect_sales_ledger_${user?.id || 'export'}.csv`;
                  a.click();
                } catch (err) {
                  alert('Export failed: ' + (err.response?.data?.detail || err.message));
                }
              }}
              className="px-4 py-2 bg-forest-50 hover:bg-forest-100 text-forest border border-forest-200 rounded-xl text-xs font-bold flex items-center gap-2"
            >
              📊 Download Sales Statement (CSV)
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default Profile;
