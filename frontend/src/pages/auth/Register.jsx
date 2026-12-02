import React, { useState, useEffect } from 'react';
import { useNavigate, Link, useSearchParams } from 'react-router-dom';
import api from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { useAssistant } from '../../context/AssistantContext';
import { useLanguage } from '../../i18n';
import VoiceFieldButton from '../../components/voice/VoiceFieldButton';
import { authService } from '../../services/authService';
import verificationService from '../../services/verificationService';
import {
  Sprout,
  CheckCircle2,
  AlertCircle,
  ShieldCheck,
  Building,
  Tractor,
  Truck,
  Warehouse,
  Wrench,
  Shield,
  ArrowRight,
  Mic,
  Sparkles,
  MapPin,
  Upload,
  FileText,
  Building2,
  Lock
} from 'lucide-react';

const ROLE_UPLOAD_DOCS = {
  FARMER: [
    { type: 'FARMER_GOV_ID', label: 'Government Farmer ID / Kisan Card / ID Proof', hint: 'Optional during signup' },
    { type: 'LAND_RECORD', label: 'Land Ownership Record or Lease / Tenancy Agreement', hint: 'Tenant farmers welcome' },
    { type: 'FPO_MEMBERSHIP', label: 'FPO Membership / Cultivation Evidence', hint: 'Optional' },
  ],
  BUYER: [
    { type: 'BUSINESS_REG', label: 'Business / Trade Registration', hint: 'MSME / Shop Act / Mandi Licence' },
    { type: 'GST_CERTIFICATE', label: 'GST Certificate (Where Applicable — Not Compulsory)', hint: 'Optional' },
    { type: 'IDENTITY_PROOF', label: 'Trade Licence / Institutional ID / Individual ID Proof', hint: 'Optional' },
  ],
  TRANSPORT: [
    { type: 'VEHICLE_RC', label: 'Vehicle Registration Certificate (RC)', hint: 'PDF/JPG/PNG max 10MB' },
    { type: 'DRIVING_LICENSE', label: 'Commercial Driving Licence', hint: 'PDF/JPG/PNG max 10MB' },
    { type: 'PERMIT_OR_FITNESS', label: 'Permit, Fitness Certificate & Vehicle Insurance', hint: 'PDF/JPG/PNG max 10MB' },
  ],
  STORAGE: [
    { type: 'WAREHOUSE_LICENSE', label: 'Warehouse Licence / WDRA / APMC Permit', hint: 'PDF/JPG/PNG max 10MB' },
    { type: 'OWNERSHIP_OR_LEASE', label: 'Warehouse Ownership Deed or Lease Agreement', hint: 'PDF/JPG/PNG max 10MB' },
    { type: 'SAFETY_COMPLIANCE', label: 'Safety, Fire & Structural Compliance Certificate', hint: 'Optional' },
  ],
  EQUIPMENT_OWNER: [
    { type: 'OWNER_ID', label: 'Owner Identification / CHC Registration', hint: 'Optional' },
    { type: 'EQUIPMENT_INVOICE_RC', label: 'Machinery Purchase Invoice or RC', hint: 'Optional' },
  ],
};

const Register = () => {
  const { register } = useAuth();
  const { openVoiceProfileBuilder } = useAssistant();
  const { currentLang, changeLanguage, t, languages } = useLanguage();
  const navigate = useNavigate();

  const [role, setRole] = useState('FARMER');
  const [name, setName] = useState('');
  const [mobile, setMobile] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [location, setLocation] = useState('');
  const [language, setLanguage] = useState(currentLang || 'en');

  // Farmer specifics
  const [farmSize, setFarmSize] = useState('');
  const [landUnit, setLandUnit] = useState('acres');
  const [farmName, setFarmName] = useState('');
  const [village, setVillage] = useState('');
  const [district, setDistrict] = useState('');
  const [stateName, setStateName] = useState('');
  const [irrigationType, setIrrigationType] = useState('');
  const [farmingMethod, setFarmingMethod] = useState('');
  const [primaryCrops, setPrimaryCrops] = useState('');
  const [cropVarieties, setCropVarieties] = useState('');
  const [farmingExperience, setFarmingExperience] = useState('');
  const [upiId, setUpiId] = useState('');

  // Buyer specifics
  const [businessName, setBusinessName] = useState('');
  const [representativeName, setRepresentativeName] = useState('');
  const [gstNumber, setGstNumber] = useState('');
  const [businessType, setBusinessType] = useState('');
  const [businessLocation, setBusinessLocation] = useState('');
  const [preferredCrops, setPreferredCrops] = useState('');
  const [requiredQuantities, setRequiredQuantities] = useState('');
  const [purchasingCapacity, setPurchasingCapacity] = useState('');
  const [deliveryLocations, setDeliveryLocations] = useState('');

  // Transport specifics
  const [companyName, setCompanyName] = useState('');
  const [vehicleType, setVehicleType] = useState('Commercial 10-Ton Truck');
  const [vehicleNumber, setVehicleNumber] = useState('');

  // Storage specifics
  const [facilityName, setFacilityName] = useState('');
  const [warehouseType, setWarehouseType] = useState('Temperature-Controlled Cold Storage');
  const [totalCapacity, setTotalCapacity] = useState('');

  // Equipment Owner specifics
  const [ownerBusinessName, setOwnerBusinessName] = useState('');
  const [ownerType, setOwnerType] = useState('Individual Owner');
  const [ownerServiceAreas, setOwnerServiceAreas] = useState('');
  const [ownerWorkingHours, setOwnerWorkingHours] = useState('');
  const [ownerGstReg, setOwnerGstReg] = useState('');

  // Voice & Invite onboarding state
  const [searchParams] = useSearchParams();
  const inviteToken = searchParams.get('invite') || '';
  const initialRoleParam = searchParams.get('role') || '';
  const [inviteDetails, setInviteDetails] = useState(null);
  const [voicePopulated, setVoicePopulated] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Role verification documents selected during registration
  const [roleDocs, setRoleDocs] = useState({});

  // Separate Administrator Setup Portal state
  const [showAdminPortal, setShowAdminPortal] = useState(Boolean(inviteToken));
  const [adminMode, setAdminMode] = useState(inviteToken ? 'provision' : 'request');
  const [adminOrg, setAdminOrg] = useState('');
  const [adminDesignation, setAdminDesignation] = useState('');
  const [adminDepartment, setAdminDepartment] = useState('');
  const [adminContactInfo, setAdminContactInfo] = useState('');
  const [adminProvCode, setAdminProvCode] = useState(inviteToken || '');
  const [adminAuthFile, setAdminAuthFile] = useState(null);
  const [adminReqSubmitted, setAdminReqSubmitted] = useState(null);
  const [adminLoading, setAdminLoading] = useState(false);
  const [adminError, setAdminError] = useState('');

  const handleRoleDocChange = (docType, file) => {
    if (!file) {
      setRoleDocs((prev) => {
        const next = { ...prev };
        delete next[docType];
        return next;
      });
      return;
    }
    const lower = file.name.toLowerCase();
    const validExt = ['.pdf', '.jpg', '.jpeg', '.png', '.webp'].some((ext) => lower.endsWith(ext));
    if (!validExt) {
      setError('Only PDF, JPG, JPEG, PNG, and WEBP documents are accepted. Executable files are rejected.');
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setError('Uploaded verification document cannot exceed 10 MB.');
      return;
    }
    setError('');
    setRoleDocs((prev) => ({ ...prev, [docType]: file }));
  };

  useEffect(() => {
    if (!inviteToken && initialRoleParam) {
      const normalized = initialRoleParam.toUpperCase();
      if (['FARMER', 'BUYER', 'TRANSPORT', 'STORAGE', 'EQUIPMENT_OWNER'].includes(normalized)) {
        setRole(normalized);
      }
    }
  }, [initialRoleParam, inviteToken]);

  useEffect(() => {
    if (inviteToken) {
      setShowAdminPortal(true);
      setAdminMode('provision');
      setAdminProvCode(inviteToken);
      api.get(`/admin/invites/validate/${encodeURIComponent(inviteToken)}`)
        .then((res) => {
          setInviteDetails(res.data);
          setRole('ADMIN');
          if (res.data.email) setEmail(res.data.email);
          if (res.data.name) setName(res.data.name);
          if (res.data.department) setAdminDepartment(res.data.department);
          if (res.data.designation) setAdminDesignation(res.data.designation);
        })
        .catch(() => {
          setAdminError('Administrator invitation link is invalid or expired.');
        });
    }
  }, [inviteToken]);

  const handleVoiceComplete = (voiceData) => {
    if (!voiceData) return;

    const targetRole = voiceData.role || role;
    setRole(targetRole);
    if (voiceData.name) setName(voiceData.name);
    if (voiceData.preferred_language) {
      setLanguage(voiceData.preferred_language);
      changeLanguage(voiceData.preferred_language);
    }

    if (targetRole === 'FARMER') {
      if (voiceData.village) setVillage(voiceData.village);
      if (voiceData.district) setDistrict(voiceData.district);
      if (voiceData.state) setStateName(voiceData.state);

      const locParts = [voiceData.village, voiceData.district, voiceData.state].filter(Boolean);
      if (locParts.length > 0) {
        setLocation(locParts.join(', '));
      } else if (voiceData.location) {
        setLocation(voiceData.location);
      }

      if (voiceData.farm_name) setFarmName(voiceData.farm_name);
      if (voiceData.farm_size_acres !== undefined && voiceData.farm_size_acres !== null) {
        setFarmSize(String(voiceData.farm_size_acres));
      }
      if (voiceData.land_unit) setLandUnit(voiceData.land_unit);
      if (voiceData.irrigation_type) setIrrigationType(voiceData.irrigation_type);
      if (voiceData.farming_method) setFarmingMethod(voiceData.farming_method);
      if (voiceData.primary_crops) setPrimaryCrops(voiceData.primary_crops);
      if (voiceData.crop_varieties) setCropVarieties(voiceData.crop_varieties);
      if (voiceData.farming_experience_years !== undefined && voiceData.farming_experience_years !== null) {
        setFarmingExperience(String(voiceData.farming_experience_years));
      }
    } else if (targetRole === 'BUYER') {
      if (voiceData.business_name) setBusinessName(voiceData.business_name);
      if (voiceData.representative_name) {
        setRepresentativeName(voiceData.representative_name);
        if (!voiceData.name) setName(voiceData.representative_name);
      }
      if (voiceData.business_type) setBusinessType(voiceData.business_type);
      if (voiceData.business_location) {
        setBusinessLocation(voiceData.business_location);
        setLocation(voiceData.business_location);
      }
      if (voiceData.preferred_crops) setPreferredCrops(voiceData.preferred_crops);
      if (voiceData.required_quantities) setRequiredQuantities(voiceData.required_quantities);
      if (voiceData.purchasing_capacity) setPurchasingCapacity(voiceData.purchasing_capacity);
      if (voiceData.delivery_locations) setDeliveryLocations(voiceData.delivery_locations);
    } else if (targetRole === 'TRANSPORT') {
      if (voiceData.company_name) setCompanyName(voiceData.company_name);
      if (voiceData.contact_person && !voiceData.name) setName(voiceData.contact_person);
      if (voiceData.vehicle_type) setVehicleType(voiceData.vehicle_type);
      if (voiceData.vehicle_number) setVehicleNumber(voiceData.vehicle_number);
      if (voiceData.district || voiceData.state) {
        const parts = [voiceData.district, voiceData.state].filter(Boolean);
        setLocation(parts.join(', '));
      }
    } else if (targetRole === 'STORAGE') {
      if (voiceData.company_name) setCompanyName(voiceData.company_name);
      if (voiceData.facility_name) setFacilityName(voiceData.facility_name);
      if (voiceData.warehouse_type) setWarehouseType(voiceData.warehouse_type);
      if (voiceData.total_capacity_tonnes) setTotalCapacity(String(voiceData.total_capacity_tonnes));
      if (voiceData.address) setLocation(voiceData.address);
    } else if (targetRole === 'EQUIPMENT_OWNER') {
      if (voiceData.business_name) setOwnerBusinessName(voiceData.business_name);
      if (voiceData.owner_type) setOwnerType(voiceData.owner_type);
      if (voiceData.service_areas) setOwnerServiceAreas(voiceData.service_areas);
      if (voiceData.working_hours) setOwnerWorkingHours(voiceData.working_hours);
      if (voiceData.address) setLocation(voiceData.address);
    }

    setVoicePopulated(true);
  };

  const launchVoiceOnboarding = () => {
    const safeRole = ['FARMER', 'BUYER', 'TRANSPORT', 'STORAGE', 'EQUIPMENT_OWNER'].includes(role) ? role : 'FARMER';
    openVoiceProfileBuilder({
      role: safeRole,
      isExistingProfile: false,
      mode: 'create',
      initialProfile: {
        ...(name ? { name } : {}),
        ...(village ? { village } : {}),
        ...(district ? { district } : {}),
        ...(stateName ? { state: stateName } : {}),
        ...(farmName ? { farm_name: farmName } : {}),
        ...(farmSize ? { farm_size_acres: parseFloat(farmSize), land_unit: landUnit } : {}),
        ...(irrigationType ? { irrigation_type: irrigationType } : {}),
        ...(farmingMethod ? { farming_method: farmingMethod } : {}),
        ...(primaryCrops ? { primary_crops: primaryCrops } : {}),
        ...(cropVarieties ? { crop_varieties: cropVarieties } : {}),
        ...(farmingExperience ? { farming_experience_years: parseInt(farmingExperience, 10) } : {}),
        ...(businessName ? { business_name: businessName } : {}),
        ...(representativeName ? { representative_name: representativeName } : {}),
        ...(businessType ? { business_type: businessType } : {}),
        ...(businessLocation ? { business_location: businessLocation } : {}),
        ...(preferredCrops ? { preferred_crops: preferredCrops } : {}),
        ...(requiredQuantities ? { required_quantities: requiredQuantities } : {}),
        ...(purchasingCapacity ? { purchasing_capacity: purchasingCapacity } : {}),
        ...(deliveryLocations ? { delivery_locations: deliveryLocations } : {})
      },
      onComplete: handleVoiceComplete
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!name.trim()) {
      setError('Please enter your full name');
      return;
    }
    if (!mobile.trim() || mobile.trim().length < 10) {
      setError('Please enter a valid 10-digit mobile number');
      return;
    }
    if (!password || password.length < 6) {
      setError('Password must be at least 6 characters');
      return;
    }

    setLoading(true);

    try {
      const payload = {
        name: name.trim(),
        mobile: mobile.trim(),
        email: email.trim() || undefined,
        password,
        role,
        admin_invite_token: role === 'ADMIN' ? inviteToken : undefined,
        preferred_language: language,
        location: location.trim() || (village ? `${village}, ${district || ''}`.trim() : undefined),

        // Farmer specifics
        farm_size_acres: role === 'FARMER' && farmSize ? parseFloat(farmSize) : undefined,
        land_unit: role === 'FARMER' ? landUnit || 'acres' : undefined,
        primary_crops: role === 'FARMER' ? primaryCrops.trim() || undefined : undefined,
        crop_varieties: role === 'FARMER' ? cropVarieties.trim() || undefined : undefined,
        farm_name: role === 'FARMER' ? farmName.trim() || undefined : undefined,
        village: role === 'FARMER' ? village.trim() || undefined : undefined,
        district: role === 'FARMER' ? district.trim() || undefined : undefined,
        state: role === 'FARMER' ? stateName.trim() || undefined : undefined,
        irrigation_type: role === 'FARMER' ? (irrigationType || undefined) : undefined,
        farming_method: role === 'FARMER' ? (farmingMethod || undefined) : undefined,
        farming_experience_years: role === 'FARMER' && farmingExperience ? parseInt(farmingExperience, 10) : undefined,
        upi_id: role === 'FARMER' ? upiId.trim() || undefined : undefined,

        // Buyer specifics
        business_name: role === 'BUYER' ? (businessName.trim() || undefined) : (role === 'EQUIPMENT_OWNER' ? (ownerBusinessName.trim() || undefined) : undefined),
        representative_name: role === 'BUYER' ? (representativeName.trim() || undefined) : undefined,
        gst_number: role === 'BUYER' ? (gstNumber.trim() || undefined) : undefined,
        business_type: role === 'BUYER' ? (businessType || 'Wholesaler') : undefined,
        business_location: role === 'BUYER' ? (businessLocation.trim() || location.trim() || undefined) : undefined,
        preferred_crops: role === 'BUYER' ? (preferredCrops.trim() || undefined) : undefined,
        required_quantities: role === 'BUYER' ? (requiredQuantities.trim() || undefined) : undefined,
        purchasing_capacity: role === 'BUYER' ? (purchasingCapacity.trim() || undefined) : undefined,
        delivery_locations: role === 'BUYER' ? (deliveryLocations.trim() || undefined) : undefined,

        // Transport specifics
        company_name: (role === 'TRANSPORT' || role === 'STORAGE') ? (companyName.trim() || undefined) : undefined,
        vehicle_type: role === 'TRANSPORT' ? vehicleType : undefined,
        vehicle_number: role === 'TRANSPORT' ? vehicleNumber.trim() || undefined : undefined,

        // Storage specifics
        facility_name: role === 'STORAGE' ? facilityName.trim() || undefined : undefined,
        warehouse_type: role === 'STORAGE' ? warehouseType : undefined,
        total_capacity_tonnes: role === 'STORAGE' && totalCapacity ? parseFloat(totalCapacity) : undefined,

        // Equipment Owner specifics
        owner_name: role === 'EQUIPMENT_OWNER' ? name.trim() || undefined : undefined,
        owner_type: role === 'EQUIPMENT_OWNER' ? ownerType : undefined,
        gst_or_reg_number: role === 'EQUIPMENT_OWNER' ? (ownerGstReg.trim() || undefined) : undefined,
        address: role === 'EQUIPMENT_OWNER' ? (location.trim() || undefined) : undefined,
        service_areas: role === 'EQUIPMENT_OWNER' ? (ownerServiceAreas.trim() || undefined) : undefined,
        working_hours: role === 'EQUIPMENT_OWNER' ? (ownerWorkingHours.trim() || undefined) : undefined
      };

      const res = await register(payload);

      // Upload any verification documents selected for this role during signup
      if (res.role !== 'ADMIN') {
        const specs = ROLE_UPLOAD_DOCS[res.role] || [];
        for (const spec of specs) {
          const f = roleDocs[spec.type];
          if (f) {
            try {
              await verificationService.uploadDocument(f, spec.type);
            } catch (uploadErr) {
              console.warn(`Optional signup document upload failed for ${spec.type}:`, uploadErr);
            }
          }
        }
      }

      // Navigate to corresponding role dashboard
      if (res.role === 'FARMER') {
        navigate('/farmer/dashboard');
      } else if (res.role === 'BUYER') {
        navigate('/buyer/dashboard');
      } else if (res.role === 'TRANSPORT') {
        navigate('/transport/dashboard');
      } else if (res.role === 'STORAGE') {
        navigate('/storage/dashboard');
      } else if (res.role === 'EQUIPMENT_OWNER') {
        navigate('/equipment/owner');
      } else if (res.role === 'ADMIN') {
        navigate('/admin/dashboard');
      } else {
        navigate('/');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed. Please check your details and try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleAdminPortalSubmit = async (e) => {
    e.preventDefault();
    setAdminError('');
    setAdminReqSubmitted(null);

    if (!name.trim() || !mobile.trim() || !email.trim() || !password || password.length < 6) {
      setAdminError('Full Name, Official Email, Mobile Number, and Password (min 6 chars) are required.');
      return;
    }

    setAdminLoading(true);
    try {
      if (adminMode === 'provision') {
        if (!adminProvCode.trim()) {
          setAdminError('Please enter your Super Admin Invite Token or Project Owner Provisioning Code.');
          setAdminLoading(false);
          return;
        }
        await register({
          name: name.trim(),
          email: email.trim(),
          mobile: mobile.trim(),
          password,
          role: 'ADMIN',
          admin_invite_token: adminProvCode.trim(),
          admin_provisioning_code: adminProvCode.trim(),
          organization: adminOrg.trim() || undefined,
          designation: adminDesignation.trim() || undefined,
          department: adminDepartment.trim() || undefined,
          contact_notes: adminContactInfo.trim() || undefined,
          location: location.trim() || 'India',
          preferred_language: language,
        });
        navigate('/admin/dashboard');
      } else {
        if (!adminOrg.trim() || !adminDesignation.trim() || !adminDepartment.trim()) {
          setAdminError('Organization, Designation, and Department are required for Administrator Account Requests.');
          setAdminLoading(false);
          return;
        }
        const formData = new FormData();
        formData.append('name', name.trim());
        formData.append('email', email.trim());
        formData.append('mobile', mobile.trim());
        formData.append('password', password);
        formData.append('organization', adminOrg.trim());
        formData.append('designation', adminDesignation.trim());
        formData.append('department', adminDepartment.trim());
        if (adminContactInfo.trim()) formData.append('contact_info', adminContactInfo.trim());
        formData.append('location', location.trim() || 'India');
        formData.append('preferred_language', language);
        formData.append('document_type', 'ADMIN_AUTHORIZATION_ID');
        if (adminAuthFile) {
          formData.append('file', adminAuthFile);
        }
        const reqRes = await authService.submitAdminRequest(formData);
        setAdminReqSubmitted(reqRes);
      }
    } catch (err) {
      setAdminError(err.response?.data?.detail || 'Administrator setup failed. Verify details and try again.');
    } finally {
      setAdminLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto my-8 bg-white rounded-2xl shadow-xl border border-earth-border overflow-hidden">
      {/* Header */}
      <div className="bg-forest p-6 text-white text-center">
        <div className="w-12 h-12 mx-auto rounded-xl bg-leaf flex items-center justify-center text-forest shadow-md mb-2">
          <Sprout className="w-7 h-7 stroke-[2.5]" />
        </div>
        <h2 className="text-xl font-bold">{t('nav.register')} on AgriConnect AI</h2>
        <p className="text-xs text-leaf-light mt-0.5">Empowering Farmers, Buyers & Supply Chain Partners</p>

        <div className="mt-3 inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-forest-900 border border-harvest/50 text-harvest text-[11px] font-bold">
          <ShieldCheck className="w-3.5 h-3.5 text-harvest" />
          100% Free Lifetime Registration for Farmers & Producers
        </div>
      </div>

      <div className="p-6 space-y-5 text-xs">
        {/* VOICE ONBOARDING CALLOUT BUTTON */}
        <div className="bg-gradient-to-r from-forest-50 via-leaf/20 to-harvest/20 p-4 rounded-2xl border-2 border-forest/30 flex flex-col sm:flex-row items-center justify-between gap-3 shadow-sm">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-2xl bg-forest text-white flex items-center justify-center shadow-md animate-pulse">
              <Mic className="w-6 h-6 text-harvest" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="font-bold text-gray-900 text-sm">Create My Profile Using Voice</h3>
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-forest text-white font-semibold">AI Assistant</span>
              </div>
              <p className="text-xs text-gray-600 mt-0.5">
                {currentLang === 'kn'
                  ? 'ಧ್ವನಿ ಮೂಲಕ ಮಾತನಾಡಿ ಪ್ರೊಫೈಲ್ ಸುಲಭವಾಗಿ ರಚಿಸಿ (ಕನ್ನಡ, हिन्दी, English)'
                  : 'Speak in your preferred language — AI builds your profile step by step.'}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={launchVoiceOnboarding}
            className="w-full sm:w-auto px-4 py-2.5 bg-forest hover:bg-forest-light text-white font-bold rounded-xl shadow-md flex items-center justify-center gap-2 text-xs transition-all transform hover:scale-[1.02]"
          >
            <Sparkles className="w-4 h-4 text-harvest" />
            <span>Start Voice Setup</span>
          </button>
        </div>

        {/* VOICE SUCCESS BANNER */}
        {voicePopulated && (
          <div className="p-3.5 rounded-xl bg-leaf/20 border border-forest/30 text-forest text-xs flex items-center gap-2.5 animate-fadeIn">
            <CheckCircle2 className="w-5 h-5 text-forest flex-shrink-0" />
            <div className="flex-1">
              <p className="font-bold">Profile information pre-filled from your voice conversation!</p>
              <p className="text-[11px] text-gray-700">Please provide your mobile number & password to finalize registration.</p>
            </div>
          </div>
        )}

        {error && (
          <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* 5-Role Selector */}
          <div>
            <label className="block font-bold text-gray-700 mb-2">Select Your Role</label>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              <button
                type="button"
                onClick={() => setRole('FARMER')}
                className={`p-2.5 rounded-xl border text-left flex items-start gap-2 transition-all ${
                  role === 'FARMER'
                    ? 'border-forest bg-forest-50 text-forest font-bold ring-2 ring-forest/20'
                    : 'border-gray-200 text-gray-700 hover:bg-gray-50'
                }`}
              >
                <Tractor className="w-4 h-4 text-forest flex-shrink-0 mt-0.5" />
                <div>
                  <p className="text-xs font-bold leading-tight">Farmer / Producer</p>
                  <p className="text-[10px] text-gray-500 font-normal">ರೈತ / किसान</p>
                </div>
              </button>

              <button
                type="button"
                onClick={() => setRole('BUYER')}
                className={`p-2.5 rounded-xl border text-left flex items-start gap-2 transition-all ${
                  role === 'BUYER'
                    ? 'border-forest bg-forest-50 text-forest font-bold ring-2 ring-forest/20'
                    : 'border-gray-200 text-gray-700 hover:bg-gray-50'
                }`}
              >
                <Building className="w-4 h-4 text-forest flex-shrink-0 mt-0.5" />
                <div>
                  <p className="text-xs font-bold leading-tight">Buyer / Wholesaler</p>
                  <p className="text-[10px] text-gray-500 font-normal">ವ್ಯಾಪಾರಿ / खरीदार</p>
                </div>
              </button>

              <button
                type="button"
                onClick={() => setRole('TRANSPORT')}
                className={`p-2.5 rounded-xl border text-left flex items-start gap-2 transition-all ${
                  role === 'TRANSPORT'
                    ? 'border-forest bg-forest-50 text-forest font-bold ring-2 ring-forest/20'
                    : 'border-gray-200 text-gray-700 hover:bg-gray-50'
                }`}
              >
                <Truck className="w-4 h-4 text-forest flex-shrink-0 mt-0.5" />
                <div>
                  <p className="text-xs font-bold leading-tight">Logistics Provider</p>
                  <p className="text-[10px] text-gray-500 font-normal">ಸಾರಿಗೆ / परिवहन</p>
                </div>
              </button>

              <button
                type="button"
                onClick={() => setRole('STORAGE')}
                className={`p-2.5 rounded-xl border text-left flex items-start gap-2 transition-all ${
                  role === 'STORAGE'
                    ? 'border-forest bg-forest-50 text-forest font-bold ring-2 ring-forest/20'
                    : 'border-gray-200 text-gray-700 hover:bg-gray-50'
                }`}
              >
                <Warehouse className="w-4 h-4 text-forest flex-shrink-0 mt-0.5" />
                <div>
                  <p className="text-xs font-bold leading-tight">Warehouse Operator</p>
                  <p className="text-[10px] text-gray-500 font-normal">ಶೇಖರಣೆ / गोदाम</p>
                </div>
              </button>

              <button
                type="button"
                onClick={() => setRole('EQUIPMENT_OWNER')}
                className={`p-2.5 rounded-xl border text-left flex items-start gap-2 transition-all ${
                  role === 'EQUIPMENT_OWNER'
                    ? 'border-forest bg-forest-50 text-forest font-bold ring-2 ring-forest/20'
                    : 'border-gray-200 text-gray-700 hover:bg-gray-50'
                }`}
              >
                <Wrench className="w-4 h-4 text-forest flex-shrink-0 mt-0.5" />
                <div>
                  <p className="text-xs font-bold leading-tight">Equipment Owner</p>
                  <p className="text-[10px] text-gray-500 font-normal">ಯಂತ್ರ ಮಾಲೀಕ / उपकरण</p>
                </div>
              </button>
            </div>
            {inviteDetails ? (
              <div className="mt-2 p-2.5 rounded-xl bg-purple-50 border border-purple-200 text-purple-900 text-[11px] font-semibold">
                Verified Administrator Invitation active ({inviteDetails.designation} · {inviteDetails.department}).
              </div>
            ) : (
              <p className="mt-1.5 text-[10px] text-gray-500">
                Buyers, Logistics Providers, and Warehouse Operators start with <strong>Pending Verification</strong> until reviewed by an Administrator. Admin accounts require a Super Admin invitation link.
              </p>
            )}
          </div>

          {/* Basic Information */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="font-bold text-gray-700">Full Name *</label>
                <VoiceFieldButton
                  value={name}
                  onTranscriptChange={(val) => setName(val)}
                  language={language}
                  label="Full Name"
                />
              </div>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
                placeholder="e.g. Ramesh Gowda"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="font-bold text-gray-700">Mobile Number *</label>
                <VoiceFieldButton
                  value={mobile}
                  onTranscriptChange={(val) => setMobile(val.replace(/\D/g, ''))}
                  language={language}
                  label="Mobile Number"
                />
              </div>
              <input
                type="tel"
                required
                value={mobile}
                onChange={(e) => setMobile(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
                placeholder="10-digit mobile number"
              />
            </div>
          </div>

          {/* Email & Password */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block font-bold text-gray-700 mb-1">Email Address</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
                placeholder="name@example.com"
              />
            </div>

            <div>
              <label className="block font-bold text-gray-700 mb-1">Create Password *</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
                placeholder="Minimum 6 characters"
              />
            </div>
          </div>

          {/* Location & Preferred Language */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="font-bold text-gray-700">General Location / District</label>
                <VoiceFieldButton
                  value={location}
                  onTranscriptChange={(val) => setLocation(val)}
                  language={language}
                  label="Location"
                />
              </div>
              <input
                type="text"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-gray-300 focus:outline-none focus:ring-1 focus:ring-forest"
                placeholder="e.g. Kolar, Mysuru, Mandya"
              />
            </div>

            <div>
              <label className="block font-bold text-gray-700 mb-1">Preferred Language</label>
              <select
                value={language}
                onChange={(e) => {
                  setLanguage(e.target.value);
                  changeLanguage(e.target.value);
                }}
                className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white focus:outline-none focus:ring-1 focus:ring-forest"
              >
                {languages.map((l) => (
                  <option key={l.code} value={l.code}>
                    {l.name} ({l.native}) {l.supported ? '✓ Ready' : ''}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* FARMER DETAILED PROFILE FIELDS */}
          {role === 'FARMER' && (
            <div className="p-4 bg-forest-50/70 rounded-2xl border border-forest-100 space-y-3.5">
              <div className="flex items-center justify-between border-b border-forest-100/70 pb-2">
                <h4 className="font-bold text-forest text-xs flex items-center gap-1.5">
                  <Tractor className="w-4 h-4 text-forest" />
                  Farmer Profile & Agricultural Land Details
                </h4>
                <span className="text-[10px] text-forest/70 font-medium">Voice auto-fill supported</span>
              </div>

              {/* Village, District, State */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="font-medium text-gray-700">Village</label>
                    <VoiceFieldButton
                      value={village}
                      onTranscriptChange={(val) => setVillage(val)}
                      language={language}
                      label="Village"
                    />
                  </div>
                  <input
                    type="text"
                    value={village}
                    onChange={(e) => setVillage(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. Hunsur, Mandya"
                  />
                </div>
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="font-medium text-gray-700">District</label>
                    <VoiceFieldButton
                      value={district}
                      onTranscriptChange={(val) => setDistrict(val)}
                      language={language}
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
                      language={language}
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
                    <label className="font-medium text-gray-700">Farm / Land Name</label>
                    <VoiceFieldButton
                      value={farmName}
                      onTranscriptChange={(val) => setFarmName(val)}
                      language={language}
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
                      language={language}
                      label="Land Area"
                    />
                  </div>
                  <input
                    type="number"
                    step="0.5"
                    value={farmSize}
                    onChange={(e) => setFarmSize(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. 5"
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
                      language={language}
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
                      language={language}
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
                      language={language}
                      label="Experience"
                    />
                  </div>
                  <input
                    type="number"
                    value={farmingExperience}
                    onChange={(e) => setFarmingExperience(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. 12"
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

          {/* BUYER DETAILED PROFILE FIELDS */}
          {role === 'BUYER' && (
            <div className="p-4 bg-forest-50/70 rounded-2xl border border-forest-100 space-y-3.5">
              <div className="flex items-center justify-between border-b border-forest-100/70 pb-2">
                <h4 className="font-bold text-forest text-xs flex items-center gap-1.5">
                  <Building className="w-4 h-4 text-forest" />
                  Commercial Buyer & Mandi Information
                </h4>
                <span className="text-[10px] text-forest/70 font-medium">Voice auto-fill supported</span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="font-medium text-gray-700">Firm / Business Name</label>
                    <VoiceFieldButton
                      value={businessName}
                      onTranscriptChange={(val) => setBusinessName(val)}
                      language={language}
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
                      language={language}
                      label="Representative"
                    />
                  </div>
                  <input
                    type="text"
                    value={representativeName}
                    onChange={(e) => setRepresentativeName(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. Anil Kumar (Procurement Head)"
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
                      language={language}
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
                      language={language}
                      label="Preferred Crops"
                    />
                  </div>
                  <input
                    type="text"
                    value={preferredCrops}
                    onChange={(e) => setPreferredCrops(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. Basmati Rice, Red Onion, Wheat"
                  />
                </div>
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="font-medium text-gray-700">Required Quantities</label>
                    <VoiceFieldButton
                      value={requiredQuantities}
                      onTranscriptChange={(val) => setRequiredQuantities(val)}
                      language={language}
                      label="Required Quantities"
                    />
                  </div>
                  <input
                    type="text"
                    value={requiredQuantities}
                    onChange={(e) => setRequiredQuantities(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. 50-100 Quintals weekly"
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
                      language={language}
                      label="Capacity"
                    />
                  </div>
                  <input
                    type="text"
                    value={purchasingCapacity}
                    onChange={(e) => setPurchasingCapacity(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. ₹10 Lakhs monthly"
                  />
                </div>
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="font-medium text-gray-700">Delivery Locations</label>
                    <VoiceFieldButton
                      value={deliveryLocations}
                      onTranscriptChange={(val) => setDeliveryLocations(val)}
                      language={language}
                      label="Delivery Locations"
                    />
                  </div>
                  <input
                    type="text"
                    value={deliveryLocations}
                    onChange={(e) => setDeliveryLocations(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. Bengaluru, Mysuru, Hubballi"
                  />
                </div>
              </div>
            </div>
          )}

          {role === 'TRANSPORT' && (
            <div className="p-3 bg-forest-50/60 rounded-xl border border-forest-100 space-y-3">
              <h4 className="font-bold text-forest text-xs flex items-center gap-1.5">
                <Truck className="w-3.5 h-3.5" />
                Logistics & Fleet Details
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block font-medium text-gray-700 mb-1">Transport Company / Fleet Name</label>
                  <input
                    type="text"
                    value={companyName}
                    onChange={(e) => setCompanyName(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. Kisan Express Logistics"
                  />
                </div>
                <div>
                  <label className="block font-medium text-gray-700 mb-1">Vehicle Type</label>
                  <select
                    value={vehicleType}
                    onChange={(e) => setVehicleType(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  >
                    <option value="Commercial 10-Ton Truck">Commercial 10-Ton Heavy Truck</option>
                    <option value="5-Ton Eicher Medium Truck">5-Ton Eicher Medium Truck</option>
                    <option value="Mini Pickup (Bolero / Tata Ace)">Mini Pickup (Bolero / Tata Ace)</option>
                    <option value="Refrigerated Reefer Cold Van">Refrigerated Reefer Cold Van</option>
                  </select>
                </div>
                <div>
                  <label className="block font-medium text-gray-700 mb-1">Vehicle Registration No.</label>
                  <input
                    type="text"
                    value={vehicleNumber}
                    onChange={(e) => setVehicleNumber(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. KA-04-AB-1234"
                  />
                </div>
              </div>
            </div>
          )}

          {role === 'STORAGE' && (
            <div className="p-3 bg-forest-50/60 rounded-xl border border-forest-100 space-y-3">
              <h4 className="font-bold text-forest text-xs flex items-center gap-1.5">
                <Warehouse className="w-3.5 h-3.5" />
                Warehouse & Storage Facility Details
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block font-medium text-gray-700 mb-1">Storage Facility Name</label>
                  <input
                    type="text"
                    value={facilityName}
                    onChange={(e) => setFacilityName(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. GreenVault Ag Cold Storage"
                  />
                </div>
                <div>
                  <label className="block font-medium text-gray-700 mb-1">Facility Type</label>
                  <select
                    value={warehouseType}
                    onChange={(e) => setWarehouseType(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  >
                    <option value="Temperature-Controlled Cold Storage">Temperature-Controlled Cold Storage</option>
                    <option value="Dry Grain Warehouse">Dry Grain Warehouse</option>
                    <option value="Controlled Atmosphere (CA) Store">Controlled Atmosphere (CA) Store</option>
                    <option value="Hermetic Grain Silo">Hermetic Grain Silo</option>
                  </select>
                </div>
                <div>
                  <label className="block font-medium text-gray-700 mb-1">Total Capacity (Tonnes)</label>
                  <input
                    type="number"
                    value={totalCapacity}
                    onChange={(e) => setTotalCapacity(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. 500"
                  />
                </div>
              </div>
            </div>
          )}

          {role === 'EQUIPMENT_OWNER' && (
            <div className="p-3 bg-forest-50/60 rounded-xl border border-forest-100 space-y-3">
              <h4 className="font-bold text-forest text-xs flex items-center gap-1.5">
                <Wrench className="w-3.5 h-3.5" />
                Equipment Owner & Hiring Center Profile
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="font-medium text-gray-700">Store / Hiring Center Name *</label>
                    <VoiceFieldButton value={ownerBusinessName} onTranscriptChange={setOwnerBusinessName} language={language} label="Store Name" />
                  </div>
                  <input
                    type="text"
                    required
                    value={ownerBusinessName}
                    onChange={(e) => setOwnerBusinessName(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. Cauvery Farm Machinery Hub"
                  />
                </div>
                <div>
                  <label className="block font-medium text-gray-700 mb-1">Owner Type</label>
                  <select
                    value={ownerType}
                    onChange={(e) => setOwnerType(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                  >
                    <option value="Individual Owner">Individual Owner</option>
                    <option value="Custom Hiring Center">Custom Hiring Center (CHC)</option>
                    <option value="Cooperative Society">Agricultural Cooperative</option>
                    <option value="Equipment Dealer">Authorized Equipment Dealer</option>
                  </select>
                </div>
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="font-medium text-gray-700">Service Areas / Villages</label>
                    <VoiceFieldButton value={ownerServiceAreas} onTranscriptChange={setOwnerServiceAreas} language={language} label="Service Areas" />
                  </div>
                  <input
                    type="text"
                    value={ownerServiceAreas}
                    onChange={(e) => setOwnerServiceAreas(e.target.value)}
                    className="w-full px-3 py-1.5 rounded-lg border border-gray-300 bg-white"
                    placeholder="e.g. Kolar, Chikkaballapur, Malur"
                  />
                </div>
                <div>
                  <label className="block font-medium text-gray-700 mb-1">Working Hours & GST/Reg No.</label>
                  <div className="grid grid-cols-2 gap-2">
                    <input
                      type="text"
                      value={ownerWorkingHours}
                      onChange={(e) => setOwnerWorkingHours(e.target.value)}
                      className="w-full px-2.5 py-1.5 rounded-lg border border-gray-300 bg-white"
                      placeholder="6 AM - 8 PM"
                    />
                    <input
                      type="text"
                      value={ownerGstReg}
                      onChange={(e) => setOwnerGstReg(e.target.value)}
                      className="w-full px-2.5 py-1.5 rounded-lg border border-gray-300 bg-white"
                      placeholder="GST/Reg (optional)"
                    />
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Dynamic Role Verification Document Uploads */}
          {role !== 'ADMIN' && ROLE_UPLOAD_DOCS[role] && (
            <div className="p-4 rounded-xl bg-emerald-50/60 border border-emerald-200 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h4 className="font-bold text-emerald-900 flex items-center gap-1.5">
                    <FileText className="w-4 h-4 text-emerald-700" />
                    Role Verification Documents ({role.replace(/_/g, ' ')})
                  </h4>
                  <p className="text-[11px] text-emerald-800 mt-0.5">
                    Upload supporting verification documents now or anytime later from your Dashboard. Accepted: PDF, JPG, JPEG, PNG, WEBP (Max 10 MB).
                  </p>
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                {ROLE_UPLOAD_DOCS[role].map((docSpec) => (
                  <div key={docSpec.type} className="p-2.5 rounded-lg bg-white border border-emerald-200/80 space-y-1">
                    <label className="block font-semibold text-gray-800 text-[11px]">
                      {docSpec.label}
                    </label>
                    <p className="text-[10px] text-gray-500">{docSpec.hint}</p>
                    <input
                      type="file"
                      accept=".pdf,.jpg,.jpeg,.png,.webp"
                      onChange={(e) => handleRoleDocChange(docSpec.type, e.target.files?.[0] || null)}
                      className="w-full text-[11px] text-gray-600 file:mr-2 file:py-1 file:px-2.5 file:rounded-md file:border-0 file:text-[10px] file:font-bold file:bg-forest/10 file:text-forest"
                    />
                    {roleDocs[docSpec.type] && (
                      <p className="text-[10px] text-emerald-700 font-semibold truncate">
                        Selected: {roleDocs[docSpec.type].name}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3.5 rounded-xl bg-forest text-white font-bold text-xs hover:bg-forest-light transition-colors shadow-md disabled:opacity-50 flex items-center justify-center gap-2"
          >
            {loading ? (
              'Creating Account & Setting Up Profile...'
            ) : (
              <>
                <span>Complete Registration as {role === 'FARMER' ? 'Farmer' : role === 'BUYER' ? 'Buyer' : role === 'TRANSPORT' ? 'Transporter' : role === 'STORAGE' ? 'Warehouse Operator' : 'Equipment Owner'}</span>
                <ArrowRight className="w-4 h-4" />
              </>
            )}
          </button>

          <div className="text-center pt-2 text-gray-600">
            Already have an account?{' '}
            <Link to="/login" className="text-forest font-bold hover:underline">
              {t('nav.login')}
            </Link>
          </div>
        </form>

        {/* SEPARATE ADMINISTRATOR REGISTRATION / ACCOUNT SETUP PORTAL */}
        <div className="pt-4 border-t-2 border-dashed border-gray-200 space-y-3">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3.5 rounded-xl bg-amber-50/70 border border-amber-200">
            <div className="flex items-start gap-2.5">
              <div className="p-2 rounded-lg bg-amber-900 text-amber-200 shrink-0">
                <Lock className="w-4 h-4" />
              </div>
              <div>
                <h3 className="font-bold text-amber-950 text-xs">Separate Administrator Registration & Account Setup</h3>
                <p className="text-[11px] text-amber-800">
                  Admin privileges are never self-assigned via public signup. Use a Super Admin invitation / provisioning code, or request Super Admin approval.
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setShowAdminPortal((prev) => !prev)}
              className="px-3.5 py-2 rounded-xl bg-amber-900 text-white font-bold text-[11px] hover:bg-amber-950 shrink-0"
            >
              {showAdminPortal ? 'Hide Admin Setup' : 'Open Admin Setup'}
            </button>
          </div>

          {showAdminPortal && (
            <form onSubmit={handleAdminPortalSubmit} className="p-4 rounded-2xl border-2 border-amber-300 bg-amber-50/30 space-y-4">
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => { setAdminMode('request'); setAdminError(''); }}
                  className={`flex-1 py-2 px-3 rounded-xl font-bold text-[11px] border ${
                    adminMode === 'request'
                      ? 'bg-amber-900 text-white border-amber-900'
                      : 'bg-white text-gray-700 border-gray-300'
                  }`}
                >
                  Request Administrator Approval (Pending Review)
                </button>
                <button
                  type="button"
                  onClick={() => { setAdminMode('provision'); setAdminError(''); }}
                  className={`flex-1 py-2 px-3 rounded-xl font-bold text-[11px] border ${
                    adminMode === 'provision'
                      ? 'bg-amber-900 text-white border-amber-900'
                      : 'bg-white text-gray-700 border-gray-300'
                  }`}
                >
                  Invite Token / Provisioning Code Setup
                </button>
              </div>

              {adminError && (
                <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs font-medium flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{adminError}</span>
                </div>
              )}

              {adminReqSubmitted ? (
                <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-300 text-emerald-950 space-y-2">
                  <div className="flex items-center gap-2 font-black text-sm">
                    <CheckCircle2 className="w-5 h-5 text-emerald-700" />
                    Administrator Account Request Submitted ({adminReqSubmitted.request_code})
                  </div>
                  <p className="text-xs">
                    Status: <strong className="px-2 py-0.5 rounded bg-amber-200 text-amber-950">{adminReqSubmitted.status}</strong>
                  </p>
                  <p className="text-[11px] text-emerald-900">
                    Your credentials are saved privately for Super Administrator verification. You will not be logged in and cannot access Administrator controls until a Super Administrator approves your request.
                  </p>
                </div>
              ) : (
                <>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block font-bold text-gray-700 mb-1">Full Name *</label>
                      <input type="text" required value={name} onChange={(e) => setName(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white" placeholder="Administrator Full Name" />
                    </div>
                    <div>
                      <label className="block font-bold text-gray-700 mb-1">Official Email *</label>
                      <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white" placeholder="admin@organization.org" />
                    </div>
                    <div>
                      <label className="block font-bold text-gray-700 mb-1">Mobile Number *</label>
                      <input type="tel" required value={mobile} onChange={(e) => setMobile(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white" placeholder="10-digit official mobile" />
                    </div>
                    <div>
                      <label className="block font-bold text-gray-700 mb-1">Password *</label>
                      <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white" placeholder="Minimum 6 characters" />
                    </div>
                    <div>
                      <label className="block font-bold text-gray-700 mb-1">Organization / Institution *</label>
                      <input type="text" required={adminMode === 'request'} value={adminOrg} onChange={(e) => setAdminOrg(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white" placeholder="e.g. AgriConnect Governance Board" />
                    </div>
                    <div>
                      <label className="block font-bold text-gray-700 mb-1">Designation *</label>
                      <input type="text" required={adminMode === 'request'} value={adminDesignation} onChange={(e) => setAdminDesignation(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white" placeholder="e.g. Regional Compliance Officer" />
                    </div>
                    <div>
                      <label className="block font-bold text-gray-700 mb-1">Department *</label>
                      <input type="text" required={adminMode === 'request'} value={adminDepartment} onChange={(e) => setAdminDepartment(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white" placeholder="e.g. Operations / Audit" />
                    </div>
                    <div>
                      <label className="block font-bold text-gray-700 mb-1">Location / Contact Info</label>
                      <input type="text" value={adminContactInfo} onChange={(e) => setAdminContactInfo(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white" placeholder="Office location / ext / notes" />
                    </div>
                  </div>

                  {adminMode === 'provision' ? (
                    <div>
                      <label className="block font-bold text-gray-700 mb-1">Super Admin Invite Token or Provisioning Code *</label>
                      <input
                        type="text"
                        required
                        value={adminProvCode}
                        onChange={(e) => setAdminProvCode(e.target.value)}
                        className="w-full px-3 py-2 rounded-xl border border-gray-300 bg-white font-mono"
                        placeholder="Paste single-use Invite Token or Project Owner Provisioning Code"
                      />
                    </div>
                  ) : (
                    <div className="p-3 rounded-xl bg-white border border-amber-200 space-y-1.5">
                      <label className="block font-bold text-gray-700">
                        ID / Authorization Letter Upload (Optional · PDF/JPG/PNG max 10MB)
                      </label>
                      <input
                        type="file"
                        accept=".pdf,.jpg,.jpeg,.png,.webp"
                        onChange={(e) => setAdminAuthFile(e.target.files?.[0] || null)}
                        className="w-full text-[11px] text-gray-600 file:mr-2 file:py-1 file:px-2.5 file:rounded-md file:border-0 file:text-[10px] file:font-bold file:bg-amber-100 file:text-amber-900"
                      />
                      {adminAuthFile && (
                        <p className="text-[10px] text-emerald-700 font-semibold">Attached: {adminAuthFile.name}</p>
                      )}
                    </div>
                  )}

                  <button
                    type="submit"
                    disabled={adminLoading}
                    className="w-full py-3 rounded-xl bg-amber-900 hover:bg-amber-950 text-white font-bold text-xs shadow-md disabled:opacity-50"
                  >
                    {adminLoading
                      ? 'Submitting Administrator Setup...'
                      : adminMode === 'provision'
                      ? 'Verify Code & Create Administrator Account'
                      : 'Submit Administrator Account Request for Super Admin Approval'}
                  </button>
                </>
              )}
            </form>
          )}
        </div>
      </div>
    </div>
  );
};

export default Register;
