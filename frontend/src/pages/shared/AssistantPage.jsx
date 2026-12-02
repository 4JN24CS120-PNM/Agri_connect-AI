import React, { useState, useRef, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../i18n';
import api from '../../services/api';
import { authService } from '../../services/authService';
import { speechService, SPEECH_LANGUAGES } from '../../services/speechService';
import VoiceProfileBuilderPanel from '../../components/voice/VoiceProfileBuilderPanel';
import {
  Bot,
  Send,
  Mic,
  MicOff,
  Volume2,
  Square,
  RotateCcw,
  Copy,
  Check,
  Plus,
  Trash2,
  Languages,
  MessageSquare,
  UserCheck,
  AlertCircle,
  CheckCircle2,
  RefreshCw,
  Eraser,
  Cpu
} from 'lucide-react';

const UNAVAILABLE_TEXT =
  'Local AI service is unavailable. Please start Ollama and ensure the selected model is installed.';

const AssistantPage = () => {
  const { user, isAuthenticated } = useAuth();
  const { currentLang, changeLanguage } = useLanguage();
  const [searchParams] = useSearchParams();

  const initialModeParam = searchParams.get('mode') === 'profile' ? 'profile' : 'chat';
  const [activeTab, setActiveTab] = useState(initialModeParam);
  const [existingProfileData, setExistingProfileData] = useState(null);

  const [healthState, setHealthState] = useState({
    status: 'checking', // 'connected' | 'model_loading' | 'model_unavailable' | 'ollama_offline'
    model: 'qwen2.5:3b',
    base_url: 'http://localhost:11434',
    installed_models: [],
    message: ''
  });

  const [conversations, setConversations] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);

  const [input, setInput] = useState('');
  const [liveInterim, setLiveInterim] = useState('');
  const [speechError, setSpeechError] = useState('');
  const [loading, setLoading] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [selectedLang, setSelectedLang] = useState(currentLang || 'en');
  const [playbackSpeed, setPlaybackSpeed] = useState(1.0);
  const [playingMessageId, setPlayingMessageId] = useState(null);
  const [copiedId, setCopiedId] = useState(null);

  const messagesEndRef = useRef(null);
  const recognizerRef = useRef(null);
  const abortControllerRef = useRef(null);

  const checkHealth = async () => {
    try {
      const res = await api.get('/ai/health');
      setHealthState(res.data);
    } catch {
      setHealthState({
        status: 'ollama_offline',
        model: 'qwen2.5:3b',
        base_url: 'http://localhost:11434',
        installed_models: [],
        message: UNAVAILABLE_TEXT
      });
    }
  };

  const loadConversations = async () => {
    if (!isAuthenticated) return;
    try {
      const res = await api.get('/ai/conversations');
      setConversations(res.data || []);
    } catch {}
  };

  const loadProfileForBuilder = async () => {
    if (!isAuthenticated) return;
    try {
      const me = await authService.getMe();
      const flat = { name: me.name, location: me.location, preferred_language: me.preferred_language };
      if (me.role === 'FARMER' && me.farmer_profile) Object.assign(flat, me.farmer_profile);
      else if (me.role === 'BUYER' && me.buyer_profile) Object.assign(flat, me.buyer_profile);
      else if (me.role === 'TRANSPORT' && me.transport_profile) Object.assign(flat, me.transport_profile);
      else if (me.role === 'STORAGE' && me.storage_profile) Object.assign(flat, me.storage_profile);
      else if (me.role === 'ADMIN' && me.admin_profile) Object.assign(flat, me.admin_profile);
      setExistingProfileData(flat);
    } catch {}
  };

  useEffect(() => {
    checkHealth();
    if (isAuthenticated) {
      loadConversations();
      loadProfileForBuilder();
    }
    return () => {
      abortControllerRef.current?.abort();
      recognizerRef.current?.abort();
      speechService.stopSpeaking();
    };
  }, [isAuthenticated]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, liveInterim]);

  const handleSelectConversation = async (convId) => {
    try {
      const res = await api.get(`/ai/conversations/${convId}`);
      setSessionId(convId);
      setMessages(
        (res.data.messages || []).map((m) => ({
          id: m.id,
          sender: m.sender,
          text: m.message,
          provider: m.provider,
          modelName: m.model_name,
          status: m.status,
          errorMessage: m.error_message,
          sources: m.sources || [],
          usage: m.total_tokens ? { total_tokens: m.total_tokens } : null
        }))
      );
      setActiveTab('chat');
    } catch {}
  };

  const handleNewConversation = () => {
    abortControllerRef.current?.abort();
    setSessionId(null);
    setMessages([]);
  };

  const handleClearConversation = async () => {
    abortControllerRef.current?.abort();
    if (sessionId && isAuthenticated) {
      try {
        await api.post(`/ai/conversations/${sessionId}/clear`);
      } catch {}
    }
    setMessages([]);
    loadConversations();
  };

  const handleDeleteConversation = async (e, convId) => {
    e.stopPropagation();
    try {
      await api.delete(`/ai/conversations/${convId}`);
      if (sessionId === convId) handleNewConversation();
      loadConversations();
    } catch {}
  };

  const handleStopGeneration = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
      setStreaming(false);
      setLoading(false);
    }
  };

  const handleSend = async (e, overrideText = null) => {
    if (e) e.preventDefault();
    const queryText = (overrideText ?? input).trim();
    if (!queryText || loading) return;

    const userMsg = { id: 'u_' + Date.now(), sender: 'user', text: queryText };
    const assistantMsgId = 'a_' + (Date.now() + 1);
    setMessages((prev) => [
      ...prev,
      userMsg,
      { id: assistantMsgId, sender: 'assistant', text: '', streaming: true, sources: [] }
    ]);
    if (overrideText === null) setInput('');

    setLoading(true);
    setStreaming(true);

    const controller = new AbortController();
    abortControllerRef.current = controller;

    try {
      const token = localStorage.getItem('agriconnect_token');
      const headers = { 'Content-Type': 'application/json' };
      if (token) headers.Authorization = `Bearer ${token}`;

      const response = await fetch(`${api.defaults.baseURL}/ai/chat/stream`, {
        method: 'POST',
        headers,
        body: JSON.stringify({
          message: queryText,
          session_id: sessionId,
          language: selectedLang
        }),
        signal: controller.signal
      });

      if (!response.ok || !response.body) {
        throw new Error(`HTTP ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        const lines = buffer.split('\n\n');
        buffer = lines.pop() || '';

        for (const chunkLine of lines) {
          const dataLine = chunkLine.trim();
          if (!dataLine.startsWith('data:')) continue;
          try {
            const evt = JSON.parse(dataLine.slice(5).trim());
            if (evt.type === 'session') {
              if (evt.session_id) setSessionId(evt.session_id);
            } else if (evt.type === 'tool_call') {
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantMsgId ? { ...m, toolStatus: `Fetching data via ${evt.tool_name}...` } : m
                )
              );
            } else if (evt.type === 'delta') {
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantMsgId ? { ...m, text: (m.text || '') + evt.text, toolStatus: null } : m
                )
              );
            } else if (evt.type === 'pending_confirmation') {
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantMsgId ? { ...m, pendingConfirmation: evt.action } : m
                )
              );
            } else if (evt.type === 'done') {
              setHealthState((prev) => ({ ...prev, status: 'connected', healthy: true }));
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantMsgId
                    ? {
                        ...m,
                        id: evt.message_id || assistantMsgId,
                        streaming: false,
                        toolStatus: null,
                        provider: evt.provider || 'ollama',
                        modelName: evt.model_name,
                        sources: evt.sources || [],
                        usage: evt.usage,
                        pendingConfirmation: evt.pending_confirmation || m.pendingConfirmation
                      }
                    : m
                )
              );
              loadConversations();
            } else if (evt.type === 'error') {
              setHealthState((prev) => ({
                ...prev,
                status: evt.error_type === 'model_unavailable' ? 'model_unavailable' : 'ollama_offline',
                healthy: false
              }));
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantMsgId
                    ? {
                        ...m,
                        streaming: false,
                        toolStatus: null,
                        text: evt.message || UNAVAILABLE_TEXT,
                        status: 'ERROR',
                        retryQuery: queryText
                      }
                    : m
                )
              );
            }
          } catch {}
        }
      }
    } catch (err) {
      if (err.name === 'AbortError') {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId
              ? { ...m, streaming: false, text: (m.text || '') + '\n[Generation stopped by user]', status: 'STOPPED' }
              : m
          )
        );
      } else {
        setHealthState((prev) => ({ ...prev, status: 'ollama_offline', healthy: false }));
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantMsgId
              ? {
                  ...m,
                  streaming: false,
                  text: UNAVAILABLE_TEXT,
                  status: 'ERROR',
                  retryQuery: queryText
                }
              : m
          )
        );
      }
    } finally {
      abortControllerRef.current = null;
      setStreaming(false);
      setLoading(false);
    }
  };

  const handleConfirmToolAction = async (msgId, action) => {
    try {
      const res = await api.post('/ai/chat', {
        message: 'Confirm action',
        session_id: sessionId,
        language: selectedLang,
        confirm_action: true,
        confirmed_tool_call: action
      });
      setMessages((prev) => [
        ...prev.map((m) => (m.id === msgId ? { ...m, pendingConfirmation: null } : m)),
        {
          id: 'conf_' + Date.now(),
          sender: 'assistant',
          text: res.data.reply,
          sources: res.data.sources || ['Verified Execution']
        }
      ]);
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to execute confirmed action');
    }
  };

  const handleRegenerate = async () => {
    if (!sessionId || loading) return;
    setLoading(true);
    try {
      const res = await api.post(`/ai/conversations/${sessionId}/regenerate?language=${selectedLang}`);
      setMessages((prev) => {
        const lastUserIdx = [...prev].reverse().findIndex((m) => m.sender === 'user');
        if (lastUserIdx === -1) return prev;
        const cutIdx = prev.length - 1 - lastUserIdx;
        return [
          ...prev.slice(0, cutIdx + 1),
          {
            id: res.data.message_id || 'regen_' + Date.now(),
            sender: 'assistant',
            text: res.data.reply,
            provider: res.data.provider,
            modelName: res.data.model_name,
            sources: res.data.sources || [],
            status: res.data.status,
            retryQuery: res.data.status === 'ERROR' ? prev[cutIdx]?.text : null,
            usage: res.data.usage
          }
        ];
      });
    } catch {
      alert(UNAVAILABLE_TEXT);
    } finally {
      setLoading(false);
    }
  };

  const handleCopyMessage = (msg) => {
    navigator.clipboard?.writeText(msg.text || '');
    setCopiedId(msg.id);
    setTimeout(() => setCopiedId(null), 1500);
  };

  const handleSpeakToggle = (msg) => {
    if (playingMessageId === msg.id) {
      speechService.stopSpeaking();
      setPlayingMessageId(null);
      return;
    }
    setSpeechError('');
    setPlayingMessageId(msg.id);
    speechService.speakText(msg.text, selectedLang, {
      rate: playbackSpeed,
      onEnd: () => setPlayingMessageId(null),
      onError: (warn) => {
        setSpeechError(warn);
        setPlayingMessageId(null);
      }
    });
  };

  const toggleVoiceListening = () => {
    setSpeechError('');
    if (isListening) {
      recognizerRef.current?.stop();
      setIsListening(false);
      setLiveInterim('');
      return;
    }

    if (!speechService.isSupported()) {
      setSpeechError('Voice dictation is unavailable in this browser. Please type manually.');
      return;
    }

    const rec = speechService.createRecognizer({
      lang: selectedLang,
      onInterim: (interim) => setLiveInterim(interim),
      onFinal: (finalText) => {
        setLiveInterim('');
        handleSend(null, finalText);
      },
      onError: (msg) => {
        setSpeechError(msg);
        setIsListening(false);
        setLiveInterim('');
      },
      onEnd: () => {
        setIsListening(false);
        setLiveInterim('');
      }
    });
    if (rec) {
      recognizerRef.current = rec;
      try {
        rec.start();
        setIsListening(true);
      } catch {
        setSpeechError('Failed to start microphone.');
      }
    }
  };

  // Determine exact connection status badge for display
  const displayedStatus = loading || streaming ? 'model_loading' : healthState.status;
  const statusBadgeMap = {
    connected: { label: 'Connected', cls: 'bg-emerald-100 text-emerald-800 border-emerald-200' },
    model_loading: { label: 'Model loading', cls: 'bg-blue-100 text-blue-800 border-blue-200 animate-pulse' },
    model_unavailable: { label: 'Model unavailable', cls: 'bg-amber-100 text-amber-800 border-amber-200' },
    ollama_offline: { label: 'Ollama offline', cls: 'bg-red-100 text-red-800 border-red-200' },
    checking: { label: 'Checking Ollama...', cls: 'bg-gray-100 text-gray-700 border-gray-200' }
  };
  const badge = statusBadgeMap[displayedStatus] || statusBadgeMap.ollama_offline;

  return (
    <div className="max-w-7xl mx-auto h-[calc(100vh-110px)] flex flex-col gap-3">
      {/* Header & Local AI Status */}
      <div className="bg-white rounded-2xl border border-earth-border p-3.5 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-forest text-white flex items-center justify-center shrink-0">
            <Bot className="w-5 h-5" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-base sm:text-lg font-black text-gray-900">AgriConnect Local AI</h1>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-gray-100 text-gray-700 border border-gray-200 flex items-center gap-1">
                <Cpu className="w-3 h-3" /> Powered by Ollama – Local AI
              </span>
              <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border flex items-center gap-1 ${badge.cls}`}>
                {badge.label} ({healthState.model || 'qwen2.5:3b'})
              </span>
              <button
                type="button"
                onClick={checkHealth}
                className="p-1 rounded-lg hover:bg-gray-100 text-gray-500"
                title="Refresh Ollama connection status"
              >
                <RefreshCw className="w-3.5 h-3.5" />
              </button>
            </div>
            <p className="text-[11px] text-gray-500">
              100% keyless local AI assistant connected securely to your AgriConnect listings, bids, orders & guidance
            </p>
          </div>
        </div>

        {/* Mode Switch & Voice Controls */}
        <div className="flex flex-wrap items-center gap-2">
          <div className="bg-earth-subtle/60 p-1 rounded-xl border border-earth-border flex gap-1">
            <button
              type="button"
              onClick={() => setActiveTab('chat')}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold flex items-center gap-1.5 ${
                activeTab === 'chat' ? 'bg-forest text-white shadow-xs' : 'text-gray-600'
              }`}
            >
              <MessageSquare className="w-3.5 h-3.5" /> AI Chat
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('profile')}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold flex items-center gap-1.5 ${
                activeTab === 'profile' ? 'bg-forest text-white shadow-xs' : 'text-gray-600'
              }`}
            >
              <UserCheck className="w-3.5 h-3.5" /> Voice Profile Builder
            </button>
          </div>

          {activeTab === 'chat' && (
            <div className="flex items-center gap-1.5 text-xs">
              <Languages className="w-4 h-4 text-forest" />
              <select
                value={selectedLang}
                onChange={(e) => {
                  setSelectedLang(e.target.value);
                  if (['en', 'kn', 'hi'].includes(e.target.value)) changeLanguage(e.target.value);
                }}
                className="px-2 py-1.5 rounded-lg border border-earth-border bg-white font-semibold"
              >
                {SPEECH_LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code}>{l.native}</option>
                ))}
              </select>
              <select
                value={playbackSpeed}
                onChange={(e) => setPlaybackSpeed(parseFloat(e.target.value))}
                className="px-2 py-1.5 rounded-lg border border-earth-border bg-white hidden md:block"
                title="Speech Speed"
              >
                <option value="0.85">0.85x</option>
                <option value="1">1.0x</option>
                <option value="1.25">1.25x</option>
              </select>
            </div>
          )}
        </div>
      </div>

      {/* Ollama Offline / Model Unavailable Alert */}
      {activeTab === 'chat' && (healthState.status === 'ollama_offline' || healthState.status === 'model_unavailable') && (
        <div className="bg-red-50 border border-red-200 text-red-900 px-4 py-2.5 rounded-xl flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex items-center gap-2 font-semibold">
            <AlertCircle className="w-4 h-4 text-red-600 shrink-0" />
            <span>{UNAVAILABLE_TEXT}</span>
          </div>
          <button
            type="button"
            onClick={checkHealth}
            className="px-3 py-1 rounded-lg bg-red-600 text-white font-bold text-[11px] hover:bg-red-700"
          >
            Retry Connection
          </button>
        </div>
      )}

      {/* Main Panel */}
      {activeTab === 'profile' ? (
        <div className="flex-1 min-h-0">
          <VoiceProfileBuilderPanel
            initialRole={user?.role || 'FARMER'}
            initialProfile={existingProfileData || {}}
            isExistingProfile={Boolean(isAuthenticated && existingProfileData)}
            initialMode={isAuthenticated ? 'ask_intent' : 'create'}
          />
        </div>
      ) : (
        <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 gap-3 min-h-0">
          {/* Conversation History Sidebar */}
          {isAuthenticated && (
            <aside className="lg:col-span-3 bg-white rounded-2xl border border-earth-border shadow-sm flex flex-col overflow-hidden">
              <div className="p-3 border-b border-earth-border flex items-center justify-between gap-1">
                <span className="text-xs font-bold text-gray-800">Conversations</span>
                <div className="flex gap-1">
                  <button
                    type="button"
                    onClick={handleClearConversation}
                    className="px-2 py-1 rounded-lg border border-gray-200 text-gray-600 text-[11px] hover:bg-gray-50 flex items-center gap-1"
                    title="Clear active chat messages"
                  >
                    <Eraser className="w-3 h-3" /> Clear
                  </button>
                  <button
                    type="button"
                    onClick={handleNewConversation}
                    className="px-2.5 py-1 rounded-lg bg-forest text-white text-[11px] font-bold flex items-center gap-1 hover:bg-forest-light"
                  >
                    <Plus className="w-3.5 h-3.5" /> New
                  </button>
                </div>
              </div>
              <div className="flex-1 overflow-y-auto p-2 space-y-1">
                {conversations.length === 0 ? (
                  <p className="text-[11px] text-gray-400 p-3 text-center">No saved chats yet.</p>
                ) : (
                  conversations.map((c) => (
                    <div
                      key={c.id}
                      onClick={() => handleSelectConversation(c.id)}
                      className={`p-2.5 rounded-xl cursor-pointer text-xs flex items-center justify-between gap-2 group border ${
                        sessionId === c.id
                          ? 'bg-forest-50 border-forest/30 font-semibold text-forest'
                          : 'border-transparent hover:bg-gray-50 text-gray-700'
                      }`}
                    >
                      <div className="truncate flex-1">
                        <div className="truncate">{c.title}</div>
                        <div className="text-[10px] text-gray-400">{c.message_count} msgs · {c.language}</div>
                      </div>
                      <button
                        type="button"
                        onClick={(e) => handleDeleteConversation(e, c.id)}
                        className="opacity-60 group-hover:opacity-100 text-red-500 p-1 hover:bg-red-50 rounded"
                        title="Delete conversation"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  ))
                )}
              </div>
            </aside>
          )}

          {/* Chat Thread */}
          <div className={`${isAuthenticated ? 'lg:col-span-9' : 'lg:col-span-12'} bg-white rounded-2xl border border-earth-border shadow-sm flex flex-col overflow-hidden min-h-0`}>
            {speechError && (
              <div className="bg-amber-50 border-b border-amber-200 px-3 py-1.5 text-xs text-amber-800 flex items-center justify-between">
                <span className="flex items-center gap-1.5">
                  <AlertCircle className="w-3.5 h-3.5" /> {speechError}
                </span>
                <button type="button" onClick={() => setSpeechError('')} className="underline text-[11px]">Dismiss</button>
              </div>
            )}

            <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-earth-subtle/20">
              {messages.length === 0 ? (
                <div className="h-full flex flex-col items-center justify-center text-center px-4 py-10 space-y-3 text-gray-500">
                  <Bot className="w-10 h-10 text-forest/60" />
                  <div className="text-sm font-bold text-gray-800">Start a conversation with AgriConnect Local AI</div>
                  <p className="text-xs max-w-md">
                    Ask in English, Kannada, or Hindi about your crop listings, highest buyer bids, order status, transport, or cultivation advice.
                  </p>
                  <div className="flex flex-wrap justify-center gap-2 pt-2 text-[11px]">
                    {[
                      'Show my crop listings.',
                      'Which buyer has placed the highest bid?',
                      'What is my current order status?',
                      'Show available tomato listings.'
                    ].map((prompt) => (
                      <button
                        key={prompt}
                        type="button"
                        onClick={() => handleSend(null, prompt)}
                        className="px-3 py-1.5 rounded-full bg-white border border-earth-border hover:border-forest hover:text-forest font-medium"
                      >
                        {prompt}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                messages.map((msg, idx) => (
                  <div key={msg.id} className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                    <div
                      className={`max-w-[85%] sm:max-w-[78%] rounded-2xl p-3.5 text-xs leading-relaxed shadow-xs ${
                        msg.sender === 'user'
                          ? 'bg-forest text-white rounded-br-sm'
                          : msg.status === 'ERROR'
                          ? 'bg-red-50 border border-red-200 text-red-900 rounded-bl-sm'
                          : 'bg-white border border-earth-border text-gray-800 rounded-bl-sm'
                      }`}
                    >
                      {msg.toolStatus && (
                        <div className="text-[11px] font-semibold text-forest mb-1 animate-pulse">
                          🔧 {msg.toolStatus}
                        </div>
                      )}
                      <div className="whitespace-pre-wrap">{msg.text || (msg.streaming ? 'Generating response...' : '')}</div>

                      {msg.pendingConfirmation && (
                        <div className="mt-3 p-3 rounded-xl bg-amber-50 border border-amber-300 space-y-2">
                          <div className="text-[11px] font-bold text-amber-900">Action Requires Explicit Confirmation</div>
                          <p className="text-xs text-amber-800">{msg.pendingConfirmation.confirmation_prompt}</p>
                          <div className="flex gap-2">
                            <button
                              type="button"
                              onClick={() => handleConfirmToolAction(msg.id, msg.pendingConfirmation)}
                              className="px-3 py-1.5 rounded-lg bg-forest text-white font-bold text-[11px] flex items-center gap-1"
                            >
                              <CheckCircle2 className="w-3.5 h-3.5" /> Confirm & Execute
                            </button>
                            <button
                              type="button"
                              onClick={() =>
                                setMessages((prev) =>
                                  prev.map((m) => (m.id === msg.id ? { ...m, pendingConfirmation: null } : m))
                                )
                              }
                              className="px-3 py-1.5 rounded-lg bg-white border border-gray-300 text-gray-700 text-[11px]"
                            >
                              Cancel
                            </button>
                          </div>
                        </div>
                      )}

                      {msg.sender === 'assistant' && !msg.streaming && (
                        <div className="mt-2.5 pt-2 border-t border-gray-100 flex flex-wrap items-center justify-between gap-2 text-[10px] text-gray-500">
                          <div className="flex items-center gap-1.5 flex-wrap">
                            {msg.modelName && (
                              <span className="px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 font-semibold">
                                Ollama · {msg.modelName}
                              </span>
                            )}
                            {msg.sources?.map((s, i) => (
                              <span key={i} className="px-1.5 py-0.5 rounded bg-gray-100 text-gray-600">{s}</span>
                            ))}
                          </div>

                          <div className="flex items-center gap-1">
                            <button
                              type="button"
                              onClick={() => handleSpeakToggle(msg)}
                              className="p-1 rounded hover:bg-gray-100 text-forest"
                              title={playingMessageId === msg.id ? 'Stop audio' : 'Read aloud'}
                            >
                              {playingMessageId === msg.id ? <Square className="w-3 h-3 fill-current" /> : <Volume2 className="w-3.5 h-3.5" />}
                            </button>
                            <button
                              type="button"
                              onClick={() => handleCopyMessage(msg)}
                              className="p-1 rounded hover:bg-gray-100 text-gray-600"
                              title="Copy response"
                            >
                              {copiedId === msg.id ? <Check className="w-3.5 h-3.5 text-green-600" /> : <Copy className="w-3.5 h-3.5" />}
                            </button>
                            {idx === messages.length - 1 && sessionId && (
                              <button
                                type="button"
                                onClick={handleRegenerate}
                                className="p-1 rounded hover:bg-gray-100 text-gray-600"
                                title="Regenerate response"
                              >
                                <RotateCcw className="w-3.5 h-3.5" />
                              </button>
                            )}
                            {msg.retryQuery && (
                              <button
                                type="button"
                                onClick={() => handleSend(null, msg.retryQuery)}
                                className="px-2 py-0.5 rounded bg-red-100 text-red-800 font-bold"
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
              {liveInterim && (
                <div className="text-xs italic text-forest bg-forest-50 px-3 py-1.5 rounded-xl border border-forest/20">
                  🎤 {liveInterim}...
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            {/* Composer */}
            <form onSubmit={(e) => handleSend(e)} className="p-3 border-t border-earth-border bg-white flex items-center gap-2">
              <button
                type="button"
                onClick={toggleVoiceListening}
                className={`p-2.5 rounded-xl border transition-all shrink-0 ${
                  isListening
                    ? 'bg-red-500 text-white border-red-600 animate-pulse'
                    : 'bg-forest-50 text-forest border-forest-200 hover:bg-forest-100'
                }`}
                title="Speak question in selected language"
              >
                {isListening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
              </button>

              {!isAuthenticated && messages.length > 0 && (
                <button
                  type="button"
                  onClick={handleClearConversation}
                  className="p-2.5 rounded-xl border border-gray-200 text-gray-500 hover:bg-gray-50"
                  title="Clear messages"
                >
                  <Eraser className="w-4 h-4" />
                </button>
              )}

              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask local Ollama AI about listings, bids, orders, pricing or farming..."
                className="flex-1 px-3.5 py-2.5 text-xs rounded-xl border border-gray-200 focus:border-forest focus:outline-none"
              />

              {streaming ? (
                <button
                  type="button"
                  onClick={handleStopGeneration}
                  className="px-4 py-2.5 rounded-xl bg-red-600 text-white text-xs font-bold flex items-center gap-1.5"
                >
                  <Square className="w-3.5 h-3.5 fill-current" /> Stop
                </button>
              ) : (
                <button
                  type="submit"
                  disabled={loading || !input.trim()}
                  className="px-4 py-2.5 rounded-xl bg-forest text-white text-xs font-bold hover:bg-forest-light disabled:opacity-50 flex items-center gap-1.5"
                >
                  <Send className="w-3.5 h-3.5" /> Send
                </button>
              )}
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default AssistantPage;
