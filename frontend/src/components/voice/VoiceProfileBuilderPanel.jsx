import React, { useState, useRef, useEffect } from 'react';
import {
  Mic,
  MicOff,
  Send,
  Volume2,
  VolumeX,
  CheckCircle2,
  RotateCcw,
  Edit2,
  Check,
  Sparkles,
  AlertCircle,
  Loader2,
  ShieldAlert,
  ArrowLeft,
  SkipForward
} from 'lucide-react';
import api from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import { speechService, SPEECH_LANGUAGES } from '../../services/speechService';
import VoiceFieldButton from './VoiceFieldButton';

export const ROLE_FIELDS_MAP = {
  FARMER: [
    { key: 'name', label: 'Full Name', required: true },
    { key: 'village', label: 'Village / Town', required: true },
    { key: 'district', label: 'District', required: true },
    { key: 'state', label: 'State', required: false },
    { key: 'farm_name', label: 'Farm Name', required: true },
    { key: 'farm_size_acres', label: 'Land Area', type: 'number', unitKey: 'land_unit', required: true },
    { key: 'irrigation_type', label: 'Irrigation Type', required: true },
    { key: 'farming_method', label: 'Farming Method', required: true },
    { key: 'primary_crops', label: 'Crops Grown', required: true },
    { key: 'crop_varieties', label: 'Crop Varieties', required: true },
    { key: 'soil_type', label: 'Soil Type', required: false },
    { key: 'farming_season', label: 'Farming Season', required: false },
    { key: 'farming_experience_years', label: 'Experience (Years)', type: 'number', required: true },
    { key: 'preferred_language', label: 'Preferred Language', required: true }
  ],
  BUYER: [
    { key: 'business_name', label: 'Business Name', required: true },
    { key: 'representative_name', label: 'Representative Name', required: true },
    { key: 'business_type', label: 'Business Type', required: true },
    { key: 'business_location', label: 'Business Location', required: true },
    { key: 'gst_number', label: 'GST Number', required: false },
    { key: 'preferred_crops', label: 'Preferred Crops', required: true },
    { key: 'required_quantities', label: 'Required Quantities', required: true },
    { key: 'purchasing_capacity', label: 'Purchasing Capacity', required: true },
    { key: 'buying_frequency', label: 'Buying Frequency', required: false },
    { key: 'transport_preferences', label: 'Transport Preference', required: false },
    { key: 'delivery_locations', label: 'Delivery Locations', required: true },
    { key: 'preferred_language', label: 'Preferred Language', required: true }
  ],
  TRANSPORT: [
    { key: 'company_name', label: 'Transport / Fleet Name', required: true },
    { key: 'contact_person', label: 'Operator / Contact Person', required: true },
    { key: 'vehicle_type', label: 'Vehicle Type', required: true },
    { key: 'vehicle_number', label: 'Vehicle Registration No.', required: true },
    { key: 'driving_license', label: 'Driving License / Permit', required: false },
    { key: 'max_capacity_tonnes', label: 'Max Capacity (Tonnes)', type: 'number', required: true },
    { key: 'operating_routes', label: 'Operating Routes', required: true },
    { key: 'service_areas', label: 'Service Areas / Districts', required: false },
    { key: 'crop_categories_handled', label: 'Crops Handled', required: true },
    { key: 'base_rate_per_km', label: 'Base Rate (₹/km)', type: 'number', required: true },
    { key: 'availability_schedule', label: 'Availability / Hours', required: true },
    { key: 'preferred_language', label: 'Preferred Language', required: true }
  ],
  STORAGE: [
    { key: 'company_name', label: 'Warehouse Organization', required: true },
    { key: 'facility_name', label: 'Storage Facility Name', required: true },
    { key: 'warehouse_type', label: 'Storage / Warehouse Type', required: true },
    { key: 'address', label: 'Facility Address', required: true },
    { key: 'district', label: 'District', required: false },
    { key: 'state', label: 'State', required: false },
    { key: 'total_capacity_tonnes', label: 'Total Capacity (Tonnes)', type: 'number', required: true },
    { key: 'available_capacity_tonnes', label: 'Available Capacity (Tonnes)', type: 'number', required: false },
    { key: 'crop_categories_supported', label: 'Supported Crop Categories', required: true },
    { key: 'temperature_management', label: 'Temperature / Conditions', required: true },
    { key: 'monthly_rate_per_quintal', label: 'Rate (₹/quintal/month)', type: 'number', required: true },
    { key: 'working_hours', label: 'Working Hours & Loading Access', required: true },
    { key: 'preferred_language', label: 'Preferred Language', required: true }
  ],
  EQUIPMENT_OWNER: [
    { key: 'name', label: 'Owner Name', required: true },
    { key: 'business_name', label: 'Hiring Center / Store Name', required: true },
    { key: 'owner_type', label: 'Owner Type', required: true },
    { key: 'address', label: 'Yard / Store Address', required: true },
    { key: 'service_areas', label: 'Service Areas', required: true },
    { key: 'working_hours', label: 'Working Hours', required: false },
    { key: 'preferred_language', label: 'Preferred Language', required: true }
  ],
  ADMIN: [
    { key: 'name', label: 'Administrator Name', required: true },
    { key: 'department', label: 'Department', required: true },
    { key: 'designation', label: 'Designation', required: true },
    { key: 'managed_region', label: 'Managed Region', required: true },
    { key: 'responsibilities', label: 'Responsibilities', required: true },
    { key: 'preferred_language', label: 'Preferred Language', required: true }
  ]
};

const VALID_ROLES = ['FARMER', 'BUYER', 'TRANSPORT', 'STORAGE', 'ADMIN'];
const GUEST_DRAFT_PREFIX = 'agriconnect_voice_profile_draft_';

export default function VoiceProfileBuilderPanel({
  initialRole = 'FARMER',
  initialProfile = {},
  isExistingProfile = false,
  initialMode = 'create',
  onComplete,
  onClose,
  compact = false
}) {
  const { user, isAuthenticated, updateUser } = useAuth();
  const { currentLang, changeLanguage } = useLanguage();

  const rawRole = (initialRole || user?.role || 'FARMER').toUpperCase();
  const effectiveRole = VALID_ROLES.includes(rawRole)
    ? rawRole === 'ADMIN' && !(isExistingProfile && user?.role === 'ADMIN')
      ? 'FARMER'
      : rawRole
    : 'FARMER';

  const [role, setRole] = useState(effectiveRole);
  const [baselineProfile] = useState(initialProfile || {});
  const [profile, setProfile] = useState(initialProfile || {});
  const [messages, setMessages] = useState([]);
  const [historyStack, setHistoryStack] = useState([]);

  const [inputText, setInputText] = useState('');
  const [liveInterim, setLiveInterim] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [audioEnabled, setAudioEnabled] = useState(true);
  const [playbackSpeed, setPlaybackSpeed] = useState(1.0);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [progress, setProgress] = useState(0);
  const [nextField, setNextField] = useState(null);
  const [lastVoicePrompt, setLastVoicePrompt] = useState('');
  const [isComplete, setIsComplete] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);
  const [savedBanner, setSavedBanner] = useState('');
  const [step, setStep] = useState('conversation'); // 'conversation' | 'review'
  const [editingFieldKey, setEditingFieldKey] = useState(null);
  const [editingFieldVal, setEditingFieldVal] = useState('');
  const [editingUnitVal, setEditingUnitVal] = useState('acres');
  const [savedDraftPrompt, setSavedDraftPrompt] = useState(null);
  const [draftId, setDraftId] = useState(null);

  const messagesEndRef = useRef(null);
  const recognizerRef = useRef(null);
  const recorderRef = useRef(null);
  const activeLang = currentLang || 'en';

  const fieldDefs = ROLE_FIELDS_MAP[role] || ROLE_FIELDS_MAP.FARMER;
  const selectableRoles = isExistingProfile && user?.role === 'ADMIN'
    ? ['ADMIN']
    : ['FARMER', 'BUYER', 'TRANSPORT', 'STORAGE'];

  const computeDiffs = () => {
    const diffs = [];
    for (const f of fieldDefs) {
      const oldVal = baselineProfile?.[f.key];
      const newVal = profile?.[f.key];
      const normalizedOld = oldVal === undefined || oldVal === null ? '' : String(oldVal);
      const normalizedNew = newVal === undefined || newVal === null ? '' : String(newVal);
      if (normalizedNew !== normalizedOld && normalizedNew !== '') {
        diffs.push({
          key: f.key,
          label: f.label,
          oldValue: normalizedOld || '(Empty)',
          newValue: normalizedNew,
          type: normalizedOld ? 'Updated' : 'Added'
        });
      }
    }
    return diffs;
  };

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, liveInterim, step]);

  useEffect(() => {
    const checkExistingDraftAndStart = async () => {
      try {
        let existingDraft = null;
        if (isAuthenticated) {
          const res = await api.get('/ai/profile-draft');
          if (res.data && res.data.role === effectiveRole && res.data.status === 'DRAFT') {
            existingDraft = res.data;
          }
        } else {
          const raw = localStorage.getItem(GUEST_DRAFT_PREFIX + effectiveRole);
          if (raw) {
            const parsed = JSON.parse(raw);
            if (parsed && Object.keys(parsed.draft_data || {}).length > 0) {
              existingDraft = parsed;
            }
          }
        }

        if (existingDraft) {
          setSavedDraftPrompt(existingDraft);
        } else {
          await startBuilderConversation(effectiveRole, initialProfile || {}, isExistingProfile, initialMode);
        }
      } catch {
        await startBuilderConversation(effectiveRole, initialProfile || {}, isExistingProfile, initialMode);
      }
    };

    checkExistingDraftAndStart();

    return () => {
      if (recognizerRef.current) {
        try { recognizerRef.current.abort(); } catch {}
      }
      if (recorderRef.current) {
        try { recorderRef.current.stop(); } catch {}
      }
      speechService.stopSpeaking();
    };
  }, [effectiveRole, isExistingProfile]);

  const persistDraft = async (updatedProfile, updatedMessages, targetRole) => {
    try {
      if (isAuthenticated) {
        await api.post('/ai/profile-draft', {
          role: targetRole,
          draft_data: updatedProfile,
          conversation: updatedMessages
        });
      } else {
        localStorage.setItem(
          GUEST_DRAFT_PREFIX + targetRole,
          JSON.stringify({ role: targetRole, draft_data: updatedProfile, conversation: updatedMessages })
        );
      }
    } catch {}
  };

  const clearDraft = async (targetRole) => {
    try {
      if (isAuthenticated) {
        await api.delete('/ai/profile-draft');
      }
      localStorage.removeItem(GUEST_DRAFT_PREFIX + targetRole);
    } catch {}
  };

  const speakIfEnabled = (text, langCode) => {
    if (!audioEnabled || !text) return;
    speechService.speakText(text, langCode || activeLang, {
      rate: playbackSpeed,
      onError: (warn) => setErrorMsg(warn)
    });
  };

  const startBuilderConversation = async (targetRole, seedProfile, existingFlag, modeVal) => {
    if (targetRole === 'ADMIN' && (!isAuthenticated || user?.role !== 'ADMIN')) {
      setErrorMsg('Administrator profiles cannot be publicly self-created. Only an authorized Super Admin can create Admins.');
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    setSavedBanner('');
    try {
      const res = await api.post('/profile-builder/start', {
        role: targetRole,
        current_profile: seedProfile || {},
        user_input: '',
        language: activeLang,
        is_existing_profile: existingFlag,
        mode: modeVal
      });
      const data = res.data;
      setDraftId(data.draft_id || null);
      setProfile(data.updated_profile || seedProfile || {});
      setProgress(data.progress_percentage || 0);
      setNextField(data.next_field);
      setIsComplete(data.is_complete);
      setLastVoicePrompt(data.voice_prompt || data.reply);
      setMessages([{ id: Date.now(), sender: 'assistant', text: data.reply }]);
      speakIfEnabled(data.voice_prompt || data.reply, data.detected_language || activeLang);
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Could not initialize AI Profile Builder.');
    } finally {
      setLoading(false);
    }
  };

  const handleResumeDraft = async () => {
    if (!savedDraftPrompt) return;
    const dData = savedDraftPrompt.draft_data || {};
    const dMsgs = savedDraftPrompt.conversation || [];
    setProfile(dData);
    setMessages(dMsgs.length ? dMsgs : [{ id: Date.now(), sender: 'assistant', text: 'Resumed your saved voice profile draft!' }]);
    setSavedDraftPrompt(null);
    if (savedDraftPrompt.id) setDraftId(savedDraftPrompt.id);
    await startBuilderConversation(role, dData, isExistingProfile, 'update');
  };

  const handleDiscardDraft = async () => {
    setSavedDraftPrompt(null);
    await clearDraft(role);
    await startBuilderConversation(role, initialProfile || {}, isExistingProfile, initialMode);
  };

  const handleRoleSwitch = async (newRole) => {
    if (newRole === role || newRole === 'ADMIN') return;
    speechService.stopSpeaking();
    setRole(newRole);
    setProfile({});
    setHistoryStack([]);
    setStep('conversation');
    await startBuilderConversation(newRole, {}, false, 'create');
  };

  const submitAnswer = async (textToSubmit, isRetry = false) => {
    const cleanText = (textToSubmit || '').trim();
    if (!cleanText || loading) return;

    setErrorMsg(null);
    speechService.stopSpeaking();

    const userMsg = { id: Date.now(), sender: 'user', text: cleanText };
    const nextMsgs = isRetry ? messages : [...messages, userMsg];
    if (!isRetry) {
      setHistoryStack((prev) => [...prev.slice(-10), { profile: { ...profile }, nextField, messages: [...messages] }]);
      setMessages(nextMsgs);
      setInputText('');
    }

    setLoading(true);
    try {
      const endpoint = draftId ? '/profile-builder/message' : '/ai/profile-builder';
      const res = await api.post(endpoint, {
        role,
        current_profile: profile,
        user_input: cleanText,
        language: activeLang,
        last_question_field: nextField,
        is_existing_profile: isExistingProfile,
        mode: isExistingProfile ? 'update' : 'create'
      });

      const data = res.data;
      const updatedProfile = data.updated_profile || {};
      setProfile(updatedProfile);
      setProgress(data.progress_percentage || 0);
      setNextField(data.next_field);
      setIsComplete(data.is_complete);
      setLastVoicePrompt(data.voice_prompt || data.reply);
      if (data.draft_id) setDraftId(data.draft_id);

      const aiMsg = {
        id: Date.now() + 1,
        sender: 'assistant',
        text: data.reply,
        warning: data.validation_warning
      };
      const finalMsgs = [...nextMsgs, aiMsg];
      setMessages(finalMsgs);

      if (data.detected_language && data.detected_language !== currentLang && ['en', 'kn', 'hi'].includes(data.detected_language)) {
        changeLanguage(data.detected_language);
      }

      if (data.is_complete && !data.command_handled) {
        setStep('review');
      }

      await persistDraft(updatedProfile, finalMsgs, role);
      speakIfEnabled(data.voice_prompt || data.reply, data.detected_language || activeLang);
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'AI extraction failed. Please try speaking or typing again.');
    } finally {
      setLoading(false);
    }
  };

  const handleToggleListening = async () => {
    setErrorMsg(null);
    if (isListening) {
      if (recognizerRef.current) {
        try { recognizerRef.current.stop(); } catch {}
        recognizerRef.current = null;
      }
      if (recorderRef.current) {
        try { recorderRef.current.stop(); } catch {}
        recorderRef.current = null;
      }
      setIsListening(false);
      setLiveInterim('');
      return;
    }

    speechService.stopSpeaking();

    if (speechService.isSupported()) {
      const recognizer = speechService.createRecognizer({
        lang: activeLang,
        onInterim: (interim) => setLiveInterim(interim),
        onFinal: (finalText) => {
          setLiveInterim('');
          submitAnswer(finalText);
        },
        onError: (msg) => {
          setErrorMsg(msg);
          setIsListening(false);
          setLiveInterim('');
        },
        onEnd: () => {
          setIsListening(false);
          setLiveInterim('');
        }
      });
      if (recognizer) {
        recognizerRef.current = recognizer;
        try {
          recognizer.start();
          setIsListening(true);
          return;
        } catch {
          setErrorMsg('Microphone failed to start.');
        }
      }
    }

    if (speechService.isAudioRecorderSupported()) {
      const rec = await speechService.createAudioRecorder({
        lang: activeLang,
        onStart: () => {
          setIsListening(true);
          setLiveInterim('Recording regional audio...');
        },
        onFinal: (finalText) => {
          setLiveInterim('');
          submitAnswer(finalText);
        },
        onError: (msg) => {
          setErrorMsg(msg);
          setLiveInterim('');
        },
        onEnd: () => {
          setIsListening(false);
          setLiveInterim('');
        }
      });
      if (rec) {
        recorderRef.current = rec;
        return;
      }
    }

    setErrorMsg('Voice input requires Web Speech or microphone recording permissions.');
  };

  const handleRetryPreviousTurn = () => {
    speechService.stopSpeaking();
    if (historyStack.length === 0) return;
    const prev = historyStack[historyStack.length - 1];
    setHistoryStack((s) => s.slice(0, -1));
    setProfile(prev.profile);
    setNextField(prev.nextField);
    setMessages(prev.messages);
    setStep('conversation');
  };

  const handleManualFieldEditStart = (field) => {
    setEditingFieldKey(field.key);
    setEditingFieldVal(profile[field.key] !== undefined && profile[field.key] !== null ? String(profile[field.key]) : '');
    if (field.unitKey) {
      setEditingUnitVal(profile[field.unitKey] || 'acres');
    }
  };

  const handleManualFieldEditSave = (field) => {
    const nextProf = { ...profile };
    if (field.type === 'number') {
      const num = parseFloat(editingFieldVal);
      if (isNaN(num) || num < 0) {
        setErrorMsg(`Please enter a valid number for ${field.label}.`);
        return;
      }
      nextProf[field.key] = field.key === 'farming_experience_years' ? Math.round(num) : num;
      if (field.unitKey) nextProf[field.unitKey] = editingUnitVal;
    } else {
      nextProf[field.key] = editingFieldVal.trim();
    }
    setProfile(nextProf);
    setEditingFieldKey(null);
    setErrorMsg(null);
    persistDraft(nextProf, messages, role);
  };

  const handleConfirmSave = async () => {
    if (saving) return;
    setSaving(true);
    setErrorMsg(null);
    speechService.stopSpeaking();

    try {
      if (isAuthenticated && !onComplete) {
        const res = await api.put('/auth/me', profile);
        updateUser(res.data);
        await clearDraft(role);
        setSavedBanner(`${role.charAt(0) + role.slice(1).toLowerCase()} profile confirmed and saved successfully!`);
      } else if (onComplete) {
        await clearDraft(role);
        onComplete(profile, role);
      }
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to save confirmed profile.');
    } finally {
      setSaving(false);
    }
  };

  const diffs = computeDiffs();
  const verificationNotice =
    role === 'BUYER' || role === 'TRANSPORT' || role === 'STORAGE'
      ? `${role.charAt(0) + role.slice(1).toLowerCase()} accounts remain PENDING verification until reviewed by a Platform Administrator.`
      : null;

  return (
    <div className="flex flex-col h-full bg-white rounded-2xl border border-earth-border overflow-hidden">
      {/* Header */}
      <div className="bg-gradient-to-r from-forest to-forest-light text-white p-3.5 sm:p-4 shrink-0">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="font-bold text-sm sm:text-base flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-harvest" />
              <span>AI Voice Profile Builder — {role}</span>
            </h3>
            <p className="text-[11px] text-white/85">
              Speak or type naturally; say &quot;read my profile&quot;, &quot;go back&quot;, &quot;repeat&quot;, or &quot;skip&quot; anytime
            </p>
          </div>

          <div className="flex items-center gap-1.5 flex-wrap">
            <select
              value={activeLang}
              onChange={(e) => changeLanguage(e.target.value)}
              className="bg-white/15 border border-white/25 rounded-lg px-2 py-1 text-xs text-white focus:outline-none"
              aria-label="Language"
            >
              {SPEECH_LANGUAGES.map((l) => (
                <option key={l.code} value={l.code} className="text-gray-900">
                  {l.native}
                </option>
              ))}
            </select>

            <select
              value={playbackSpeed}
              onChange={(e) => setPlaybackSpeed(parseFloat(e.target.value))}
              className="bg-white/15 border border-white/25 rounded-lg px-2 py-1 text-[11px] text-white focus:outline-none hidden sm:block"
              aria-label="Speech Speed"
            >
              <option value="0.85" className="text-gray-900">0.85x</option>
              <option value="1" className="text-gray-900">1.0x</option>
              <option value="1.25" className="text-gray-900">1.25x</option>
            </select>

            <button
              type="button"
              onClick={() => {
                if (audioEnabled) speechService.stopSpeaking();
                setAudioEnabled(!audioEnabled);
              }}
              className="p-1.5 rounded-lg bg-white/15 hover:bg-white/25 text-white transition-colors"
              title={audioEnabled ? 'Mute voice output' : 'Enable voice output'}
            >
              {audioEnabled ? <Volume2 className="w-4 h-4" /> : <VolumeX className="w-4 h-4 text-red-200" />}
            </button>

            {onClose && (
              <button
                type="button"
                onClick={onClose}
                className="px-2.5 py-1 rounded-lg bg-white/15 hover:bg-white/25 text-xs font-semibold"
              >
                Close
              </button>
            )}
          </div>
        </div>

        {/* Role Selector (4 public roles; ADMIN restricted to verified Admin profile updates) */}
        {selectableRoles.length > 1 && !isExistingProfile && (
          <div className="flex flex-wrap gap-1.5 mt-2.5">
            {selectableRoles.map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => handleRoleSwitch(r)}
                className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-colors ${
                  role === r ? 'bg-harvest text-forest' : 'bg-white/15 text-white hover:bg-white/25'
                }`}
              >
                {r}
              </button>
            ))}
          </div>
        )}

        {/* Progress Bar */}
        <div className="mt-2.5 flex items-center gap-2">
          <div className="flex-1 h-2 bg-white/20 rounded-full overflow-hidden">
            <div className="h-full bg-harvest transition-all duration-500" style={{ width: `${progress}%` }} />
          </div>
          <span className="text-[11px] font-bold text-harvest">{progress}%</span>
        </div>
      </div>

      {/* Notices & Draft Prompt */}
      {verificationNotice && (
        <div className="bg-amber-50 border-b border-amber-200 px-3 py-1.5 text-[11px] text-amber-800 flex items-center gap-1.5">
          <ShieldAlert className="w-3.5 h-3.5 shrink-0" />
          <span>{verificationNotice}</span>
        </div>
      )}

      {savedDraftPrompt && (
        <div className="bg-blue-50 border-b border-blue-200 px-3 py-2 text-xs flex flex-wrap items-center justify-between gap-2">
          <span className="font-semibold text-blue-900">
            Unfinished {role} voice draft found ({Object.keys(savedDraftPrompt.draft_data || {}).length} fields saved).
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={handleResumeDraft}
              className="px-2.5 py-1 rounded-lg bg-forest text-white font-bold text-[11px]"
            >
              Resume Draft
            </button>
            <button
              type="button"
              onClick={handleDiscardDraft}
              className="px-2.5 py-1 rounded-lg bg-white border border-gray-300 text-gray-700 text-[11px]"
            >
              Start Fresh
            </button>
          </div>
        </div>
      )}

      {savedBanner && (
        <div className="bg-green-50 border-b border-green-200 px-3 py-2 text-xs text-green-800 font-bold flex items-center justify-between">
          <span>✅ {savedBanner}</span>
          <button type="button" onClick={() => setSavedBanner('')} className="underline">Dismiss</button>
        </div>
      )}

      {errorMsg && (
        <div className="bg-red-50 border-b border-red-200 px-3 py-2 text-xs text-red-700 flex items-center gap-1.5">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span className="flex-1">{errorMsg}</span>
          <button type="button" onClick={() => setErrorMsg(null)} className="text-[11px] underline">Close</button>
        </div>
      )}

      {/* Main Split View: Chat + Live Structured Preview */}
      <div className={`flex-1 grid ${compact ? 'grid-cols-1' : 'grid-cols-1 lg:grid-cols-12'} overflow-hidden min-h-0`}>
        {/* Conversation Panel */}
        <div className={`${compact ? '' : 'lg:col-span-7'} flex flex-col border-r border-earth-border min-h-0 ${step === 'review' && compact ? 'hidden' : ''}`}>
          <div className="flex-1 overflow-y-auto p-3.5 space-y-3 bg-earth-subtle/20">
            {messages.map((m) => (
              <div key={m.id} className={`flex ${m.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div
                  className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed shadow-xs ${
                    m.sender === 'user'
                      ? 'bg-forest text-white rounded-br-sm'
                      : m.warning
                      ? 'bg-amber-50 border border-amber-300 text-amber-900 rounded-bl-sm'
                      : 'bg-white border border-earth-border text-gray-800 rounded-bl-sm'
                  }`}
                >
                  <p>{m.text}</p>
                  {m.sender === 'assistant' && (
                    <button
                      type="button"
                      onClick={() => speechService.speakText(m.text, activeLang, { rate: playbackSpeed })}
                      className="mt-1 inline-flex items-center gap-1 text-[10px] text-forest font-semibold hover:underline"
                    >
                      <Volume2 className="w-3 h-3" /> Read aloud
                    </button>
                  )}
                </div>
              </div>
            ))}

            {liveInterim && (
              <div className="flex justify-end">
                <div className="max-w-[80%] rounded-xl px-3 py-1.5 text-xs bg-forest/20 text-forest italic border border-forest/30">
                  🎤 {liveInterim}...
                </div>
              </div>
            )}

            {loading && (
              <div className="flex items-center gap-2 text-xs text-gray-500">
                <Loader2 className="w-4 h-4 animate-spin text-forest" />
                <span>Extracting verified profile fields...</span>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Voice Command Shortcuts */}
          <div className="px-3 py-1.5 bg-gray-50 border-t border-earth-border flex flex-wrap gap-1.5 items-center text-[11px]">
            <button
              type="button"
              onClick={() => submitAnswer('repeat')}
              className="px-2 py-1 rounded-md bg-white border border-gray-200 hover:bg-gray-100 inline-flex items-center gap-1"
            >
              <RotateCcw className="w-3 h-3" /> Repeat
            </button>
            <button
              type="button"
              onClick={() => submitAnswer('go back')}
              className="px-2 py-1 rounded-md bg-white border border-gray-200 hover:bg-gray-100 inline-flex items-center gap-1"
            >
              <ArrowLeft className="w-3 h-3" /> Go Back
            </button>
            <button
              type="button"
              onClick={() => submitAnswer('skip')}
              className="px-2 py-1 rounded-md bg-white border border-gray-200 hover:bg-gray-100 inline-flex items-center gap-1"
            >
              <SkipForward className="w-3 h-3" /> Skip
            </button>
            <button
              type="button"
              onClick={() => submitAnswer('read my profile')}
              className="px-2 py-1 rounded-md bg-white border border-gray-200 hover:bg-gray-100 inline-flex items-center gap-1 text-forest font-semibold"
            >
              <Volume2 className="w-3 h-3" /> Read Profile
            </button>
            {historyStack.length > 0 && (
              <button
                type="button"
                onClick={handleRetryPreviousTurn}
                className="px-2 py-1 rounded-md bg-amber-50 border border-amber-200 text-amber-800 ml-auto"
              >
                Undo Last Step
              </button>
            )}
          </div>

          {/* Input Bar */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              submitAnswer(inputText);
            }}
            className="p-2.5 bg-white border-t border-earth-border flex items-center gap-2"
          >
            <button
              type="button"
              onClick={handleToggleListening}
              className={`p-2.5 rounded-xl border transition-all shrink-0 ${
                isListening
                  ? 'bg-red-500 text-white border-red-600 animate-pulse'
                  : 'bg-forest-50 text-forest border-forest-200 hover:bg-forest-100'
              }`}
              title={isListening ? 'Stop voice capture' : 'Speak answer'}
            >
              {isListening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
            </button>

            <input
              type="text"
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder={lastVoicePrompt ? 'Type or tap mic to answer...' : 'Type your answer...'}
              className="flex-1 px-3 py-2 text-xs rounded-xl border border-gray-200 focus:border-forest focus:outline-none"
            />

            <button
              type="submit"
              disabled={loading || !inputText.trim()}
              className="px-3.5 py-2 rounded-xl bg-forest text-white text-xs font-bold hover:bg-forest-light disabled:opacity-50 inline-flex items-center gap-1"
            >
              <Send className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Send</span>
            </button>
          </form>
        </div>

        {/* Live Structured Preview & Review Panel */}
        <div className={`${compact ? '' : 'lg:col-span-5'} flex flex-col bg-white min-h-0`}>
          <div className="px-3.5 py-2.5 bg-earth-subtle/50 border-b border-earth-border flex items-center justify-between">
            <span className="text-xs font-bold text-gray-800">
              Live {role} Preview ({diffs.length} pending changes)
            </span>
            {compact && (
              <button
                type="button"
                onClick={() => setStep(step === 'review' ? 'conversation' : 'review')}
                className="text-[11px] font-bold text-forest underline"
              >
                {step === 'review' ? 'Back to Chat' : 'Review & Save'}
              </button>
            )}
          </div>

          <div className="flex-1 overflow-y-auto p-3 space-y-2">
            {fieldDefs.map((f) => {
              const val = profile[f.key];
              const isEditing = editingFieldKey === f.key;
              return (
                <div
                  key={f.key}
                  className={`p-2 rounded-xl border text-xs ${
                    val ? 'border-emerald-200 bg-emerald-50/40' : 'border-gray-100 bg-gray-50/60'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-gray-500">
                      {f.label} {f.required ? '*' : ''}
                    </span>
                    <div className="flex items-center gap-1">
                      <VoiceFieldButton
                        label={f.label}
                        language={activeLang}
                        size="sm"
                        onTranscript={(spoken) => {
                          setProfile((prev) => ({ ...prev, [f.key]: spoken }));
                        }}
                      />
                      <button
                        type="button"
                        onClick={() => handleManualFieldEditStart(f)}
                        className="p-1 text-gray-500 hover:text-forest"
                        title={`Edit ${f.label}`}
                      >
                        <Edit2 className="w-3 h-3" />
                      </button>
                    </div>
                  </div>

                  {isEditing ? (
                    <div className="mt-1.5 flex items-center gap-1.5">
                      <input
                        type={f.type === 'number' ? 'number' : 'text'}
                        value={editingFieldVal}
                        onChange={(e) => setEditingFieldVal(e.target.value)}
                        className="flex-1 px-2 py-1 text-xs border border-forest rounded-lg focus:outline-none"
                      />
                      {f.unitKey && (
                        <select
                          value={editingUnitVal}
                          onChange={(e) => setEditingUnitVal(e.target.value)}
                          className="px-1.5 py-1 text-[11px] border border-gray-300 rounded-lg"
                        >
                          <option value="acres">acres</option>
                          <option value="guntas">guntas</option>
                          <option value="hectares">hectares</option>
                          <option value="bighas">bighas</option>
                        </select>
                      )}
                      <button
                        type="button"
                        onClick={() => handleManualFieldEditSave(f)}
                        className="p-1.5 rounded-lg bg-forest text-white"
                      >
                        <Check className="w-3 h-3" />
                      </button>
                    </div>
                  ) : (
                    <div className="mt-0.5 font-semibold text-gray-900">
                      {val !== undefined && val !== null && val !== '' ? (
                        <span>
                          {String(val)}
                          {f.unitKey && profile[f.unitKey] ? ` ${profile[f.unitKey]}` : ''}
                        </span>
                      ) : (
                        <span className="text-gray-400 font-normal italic">Not yet captured</span>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* Explicit Confirm & Save Footer */}
          <div className="p-3 border-t border-earth-border bg-gray-50 space-y-2">
            {isComplete && (
              <div className="text-[11px] text-emerald-700 font-semibold flex items-center gap-1">
                <CheckCircle2 className="w-3.5 h-3.5" />
                Ready for confirmation! Nothing is persisted until you click Confirm.
              </div>
            )}
            <div className="flex gap-2">
              <button
                type="button"
                onClick={handleConfirmSave}
                disabled={saving || Object.keys(profile).length === 0}
                className="flex-1 py-2.5 px-4 rounded-xl bg-forest hover:bg-forest-light text-white text-xs font-bold shadow-sm disabled:opacity-50 flex items-center justify-center gap-1.5"
              >
                {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />}
                <span>{onComplete ? 'Confirm & Apply to Registration Form' : 'Confirm & Save Profile Changes'}</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
