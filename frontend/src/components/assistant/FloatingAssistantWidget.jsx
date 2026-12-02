import React, { useState, useRef, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useAssistant } from '../../context/AssistantContext';
import { useLanguage } from '../../i18n';
import api from '../../services/api';
import { authService } from '../../services/authService';
import { speechService } from '../../services/speechService';
import VoiceProfileBuilderPanel from '../voice/VoiceProfileBuilderPanel';
import {
  Bot,
  X,
  Send,
  Mic,
  MicOff,
  Volume2,
  Square,
  Copy,
  Check,
  UserCheck,
  MessageSquare,
  AlertCircle,
  Eraser
} from 'lucide-react';

const UNAVAILABLE_TEXT =
  'Local AI service is unavailable. Please start Ollama and ensure the selected model is installed.';

export default function FloatingAssistantWidget() {
  const { user, isAuthenticated } = useAuth();
  const { currentLang } = useLanguage();
  const {
    isWidgetOpen,
    widgetMode,
    setWidgetMode,
    profileConfig,
    closeAssistant,
    openVoiceProfileBuilder
  } = useAssistant();

  const [healthStatus, setHealthStatus] = useState('checking');
  const [messages, setMessages] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [input, setInput] = useState('');
  const [liveInterim, setLiveInterim] = useState('');
  const [speechError, setSpeechError] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [copiedId, setCopiedId] = useState(null);
  const [loadedProfile, setLoadedProfile] = useState(null);

  const messagesEndRef = useRef(null);
  const recognizerRef = useRef(null);
  const abortControllerRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, liveInterim, isWidgetOpen]);

  useEffect(() => {
    if (!isWidgetOpen) return;
    api.get('/ai/health')
      .then((res) => setHealthStatus(res.data?.status || 'ollama_offline'))
      .catch(() => setHealthStatus('ollama_offline'));

    if (isAuthenticated && widgetMode === 'profile_builder') {
      authService.getMe().then((me) => {
        const flat = { name: me.name, location: me.location, preferred_language: me.preferred_language };
        if (me.role === 'FARMER' && me.farmer_profile) Object.assign(flat, me.farmer_profile);
        else if (me.role === 'BUYER' && me.buyer_profile) Object.assign(flat, me.buyer_profile);
        else if (me.role === 'TRANSPORT' && me.transport_profile) Object.assign(flat, me.transport_profile);
        else if (me.role === 'STORAGE' && me.storage_profile) Object.assign(flat, me.storage_profile);
        else if (me.role === 'ADMIN' && me.admin_profile) Object.assign(flat, me.admin_profile);
        setLoadedProfile(flat);
      }).catch(() => {});
    }
  }, [isWidgetOpen, isAuthenticated, widgetMode]);

  useEffect(() => {
    return () => {
      abortControllerRef.current?.abort();
      recognizerRef.current?.abort();
      speechService.stopSpeaking();
    };
  }, []);

  if (!isWidgetOpen) return null;

  const activeRole = profileConfig?.role || user?.role || 'FARMER';
  const activeProfileData =
    profileConfig?.initialProfile && Object.keys(profileConfig.initialProfile).length > 0
      ? profileConfig.initialProfile
      : loadedProfile || {};

  const handleOpenVoiceTab = async () => {
    if (isAuthenticated) {
      try {
        const me = await authService.getMe();
        const flat = { name: me.name, location: me.location, preferred_language: me.preferred_language };
        if (me.role === 'FARMER' && me.farmer_profile) Object.assign(flat, me.farmer_profile);
        else if (me.role === 'BUYER' && me.buyer_profile) Object.assign(flat, me.buyer_profile);
        else if (me.role === 'TRANSPORT' && me.transport_profile) Object.assign(flat, me.transport_profile);
        else if (me.role === 'STORAGE' && me.storage_profile) Object.assign(flat, me.storage_profile);
        else if (me.role === 'ADMIN' && me.admin_profile) Object.assign(flat, me.admin_profile);
        openVoiceProfileBuilder({
          role: me.role,
          initialProfile: flat,
          isExistingProfile: true,
          mode: 'ask_intent'
        });
        return;
      } catch {}
    }
    openVoiceProfileBuilder({ role: 'FARMER', isExistingProfile: false, mode: 'create' });
  };

  const handleSend = async (e, overrideText = null) => {
    e?.preventDefault();
    const q = (overrideText ?? input).trim();
    if (!q || streaming) return;

    const uId = 'wu_' + Date.now();
    const aId = 'wa_' + (Date.now() + 1);
    setMessages((prev) => [...prev, { id: uId, sender: 'user', text: q }, { id: aId, sender: 'assistant', text: '', streaming: true }]);
    if (overrideText === null) setInput('');
    setStreaming(true);

    const controller = new AbortController();
    abortControllerRef.current = controller;

    try {
      const token = localStorage.getItem('agriconnect_token');
      const headers = { 'Content-Type': 'application/json' };
      if (token) headers.Authorization = `Bearer ${token}`;

      const res = await fetch(`${api.defaults.baseURL}/ai/chat/stream`, {
        method: 'POST',
        headers,
        body: JSON.stringify({ message: q, session_id: sessionId, language: currentLang || 'en' }),
        signal: controller.signal
      });
      if (!res.ok || !res.body) throw new Error(`HTTP ${res.status}`);

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const parts = buf.split('\n\n');
        buf = parts.pop() || '';
        for (const p of parts) {
          const line = p.trim();
          if (!line.startsWith('data:')) continue;
          try {
            const evt = JSON.parse(line.slice(5).trim());
            if (evt.type === 'session' && evt.session_id) setSessionId(evt.session_id);
            else if (evt.type === 'delta') {
              setMessages((prev) => prev.map((m) => (m.id === aId ? { ...m, text: (m.text || '') + evt.text } : m)));
            } else if (evt.type === 'done') {
              setHealthStatus('connected');
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === aId
                    ? { ...m, streaming: false, modelName: evt.model_name, sources: evt.sources || [] }
                    : m
                )
              );
            } else if (evt.type === 'error') {
              setHealthStatus(evt.error_type === 'model_unavailable' ? 'model_unavailable' : 'ollama_offline');
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === aId ? { ...m, streaming: false, status: 'ERROR', retryQuery: q, text: evt.message || UNAVAILABLE_TEXT } : m
                )
              );
            }
          } catch {}
        }
      }
    } catch (err) {
      if (err.name === 'AbortError') {
        setMessages((prev) => prev.map((m) => (m.id === aId ? { ...m, streaming: false, text: (m.text || '') + '\n[Stopped]' } : m)));
      } else {
        setHealthStatus('ollama_offline');
        setMessages((prev) =>
          prev.map((m) => (m.id === aId ? { ...m, streaming: false, status: 'ERROR', retryQuery: q, text: UNAVAILABLE_TEXT } : m))
        );
      }
    } finally {
      abortControllerRef.current = null;
      setStreaming(false);
    }
  };

  const toggleVoice = () => {
    setSpeechError('');
    if (isListening) {
      recognizerRef.current?.stop();
      setIsListening(false);
      setLiveInterim('');
      return;
    }

    if (!speechService.isSupported()) {
      setSpeechError('Voice recognition unavailable. Type manually.');
      return;
    }

    const rec = speechService.createRecognizer({
      lang: currentLang || 'en',
      onInterim: (i) => setLiveInterim(i),
      onFinal: (f) => {
        setLiveInterim('');
        handleSend(null, f);
      },
      onError: (msg) => {
        setSpeechError(msg);
        setIsListening(false);
      },
      onEnd: () => {
        setIsListening(false);
        setLiveInterim('');
      }
    });
    if (rec) {
      recognizerRef.current = rec;
      rec.start();
      setIsListening(true);
    }
  };

  const widgetStatusLabel = streaming
    ? 'Model loading'
    : healthStatus === 'connected'
    ? 'Connected'
    : healthStatus === 'model_unavailable'
    ? 'Model unavailable'
    : 'Ollama offline';

  return (
    <div className="fixed bottom-4 right-4 z-50 w-[94vw] max-w-[500px] h-[82vh] max-h-[680px] bg-white rounded-2xl shadow-2xl border border-earth-border flex flex-col overflow-hidden">
      <div className="bg-forest text-white px-4 py-2.5 flex items-center justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <Bot className="w-4 h-4 text-harvest shrink-0" />
            <span className="font-bold text-xs sm:text-sm truncate">AgriConnect Local AI</span>
          </div>
          <div className="text-[10px] text-white/80 flex items-center gap-1.5">
            <span>Powered by Ollama – Local AI</span>
            <span>·</span>
            <span className="font-bold text-harvest">{widgetStatusLabel}</span>
          </div>
        </div>
        <div className="flex items-center gap-1 shrink-0">
          <button
            type="button"
            onClick={() => setWidgetMode('chat')}
            className={`px-2 py-1 rounded text-[11px] font-bold flex items-center gap-1 ${
              widgetMode === 'chat' ? 'bg-harvest text-forest' : 'bg-white/15 text-white'
            }`}
          >
            <MessageSquare className="w-3 h-3" /> Chat
          </button>
          <button
            type="button"
            onClick={handleOpenVoiceTab}
            className={`px-2 py-1 rounded text-[11px] font-bold flex items-center gap-1 ${
              widgetMode === 'profile_builder' ? 'bg-harvest text-forest' : 'bg-white/15 text-white'
            }`}
          >
            <UserCheck className="w-3 h-3" /> Voice
          </button>
          <button
            type="button"
            onClick={() => {
              abortControllerRef.current?.abort();
              speechService.stopSpeaking();
              closeAssistant();
            }}
            className="p-1 hover:bg-white/20 rounded-lg ml-0.5"
            title="Close Assistant"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      {widgetMode === 'profile_builder' ? (
        <div className="flex-1 min-h-0">
          <VoiceProfileBuilderPanel
            compact
            initialRole={activeRole}
            initialProfile={activeProfileData}
            isExistingProfile={Boolean(profileConfig?.isExistingProfile)}
            initialMode={profileConfig?.mode || 'create'}
            onComplete={(prof, r) => {
              profileConfig?.onComplete?.(prof, r);
              closeAssistant();
            }}
            onClose={closeAssistant}
          />
        </div>
      ) : (
        <>
          {speechError && (
            <div className="bg-amber-50 px-3 py-1.5 text-[11px] text-amber-800 border-b border-amber-200 flex items-center gap-1.5">
              <AlertCircle className="w-3.5 h-3.5 shrink-0" />
              <span>{speechError}</span>
            </div>
          )}
          <div className="flex-1 overflow-y-auto p-3.5 space-y-3 bg-earth-subtle/20">
            {messages.length === 0 ? (
              <div className="text-center py-8 text-xs text-gray-500">
                Ask Ollama Local AI about your listings, bids, orders, or crop guidance.
              </div>
            ) : (
              messages.map((m) => (
                <div key={m.id} className={`flex ${m.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div
                    className={`max-w-[85%] rounded-2xl px-3.5 py-2 text-xs shadow-xs ${
                      m.sender === 'user'
                        ? 'bg-forest text-white rounded-br-sm'
                        : m.status === 'ERROR'
                        ? 'bg-red-50 border border-red-200 text-red-900 rounded-bl-sm'
                        : 'bg-white border border-earth-border text-gray-800 rounded-bl-sm'
                    }`}
                  >
                    <div className="whitespace-pre-wrap">{m.text || (m.streaming ? 'Loading...' : '')}</div>
                    {m.sender === 'assistant' && !m.streaming && (
                      <div className="mt-1.5 pt-1 border-t border-gray-100 flex items-center justify-between gap-2 text-[10px] text-gray-500">
                        <span>{m.modelName || 'Ollama Local'}</span>
                        <div className="flex gap-1.5">
                          <button
                            type="button"
                            onClick={() => speechService.speakText(m.text, currentLang || 'en')}
                            className="text-forest hover:underline flex items-center gap-0.5"
                          >
                            <Volume2 className="w-3 h-3" /> Play
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              navigator.clipboard?.writeText(m.text || '');
                              setCopiedId(m.id);
                              setTimeout(() => setCopiedId(null), 1200);
                            }}
                          >
                            {copiedId === m.id ? <Check className="w-3 h-3 text-green-600" /> : <Copy className="w-3 h-3" />}
                          </button>
                          {m.retryQuery && (
                            <button
                              type="button"
                              onClick={() => handleSend(null, m.retryQuery)}
                              className="px-1.5 py-0.5 rounded bg-red-100 text-red-800 font-bold"
                            >
                              Retry
                            </button>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
            {liveInterim && <div className="text-[11px] italic text-forest">🎤 {liveInterim}...</div>}
            <div ref={messagesEndRef} />
          </div>

          <form onSubmit={(e) => handleSend(e)} className="p-2.5 border-t border-earth-border bg-white flex items-center gap-1.5">
            <button
              type="button"
              onClick={toggleVoice}
              className={`p-2 rounded-xl border ${
                isListening ? 'bg-red-500 text-white border-red-600' : 'bg-forest-50 text-forest border-forest-200'
              }`}
              title="Voice input"
            >
              {isListening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
            </button>
            <button
              type="button"
              onClick={() => setMessages([])}
              className="p-2 rounded-xl border border-gray-200 text-gray-500 hover:bg-gray-50"
              title="Clear conversation"
            >
              <Eraser className="w-4 h-4" />
            </button>
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask local Ollama AI..."
              className="flex-1 px-3 py-2 text-xs border border-gray-200 rounded-xl focus:border-forest focus:outline-none"
            />
            {streaming ? (
              <button
                type="button"
                onClick={() => abortControllerRef.current?.abort()}
                className="p-2 rounded-xl bg-red-600 text-white"
              >
                <Square className="w-4 h-4 fill-current" />
              </button>
            ) : (
              <button
                type="submit"
                disabled={!input.trim()}
                className="p-2 rounded-xl bg-forest text-white disabled:opacity-50"
              >
                <Send className="w-4 h-4" />
              </button>
            )}
          </form>
        </>
      )}
    </div>
  );
}
