import React, { useState, useRef, useEffect } from 'react';
import { Mic, MicOff, AlertCircle } from 'lucide-react';
import { speechService } from '../../services/speechService';
import { useLanguage } from '../../i18n';

/**
 * Reusable Explicit-Action Voice Dictation Button for form fields.
 * Uses Web Speech API live dictation and retains manual typing fallback.
 */
export default function VoiceFieldButton({
  onTranscript,
  onTranscriptChange,
  language,
  label = 'Field',
  className = '',
  size = 'sm',
  title
}) {
  const { currentLang } = useLanguage();
  const [isListening, setIsListening] = useState(false);
  const [livePreview, setLivePreview] = useState('');
  const [error, setError] = useState(null);
  const recognizerRef = useRef(null);

  const activeLang = language || currentLang || 'en';

  useEffect(() => {
    return () => {
      if (recognizerRef.current) {
        try { recognizerRef.current.abort(); } catch {}
      }
    };
  }, []);

  const emitTranscript = (text, isFinal) => {
    if (onTranscriptChange) {
      onTranscriptChange(text, isFinal);
    }
    if (isFinal && onTranscript) {
      onTranscript(text);
    }
  };

  const handleClick = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setError(null);

    if (isListening) {
      if (recognizerRef.current) {
        try { recognizerRef.current.stop(); } catch {}
        recognizerRef.current = null;
      }
      setIsListening(false);
      setLivePreview('');
      return;
    }

    if (!speechService.isSupported()) {
      setError('Speech recognition is unavailable in this browser. Please type manually.');
      return;
    }

    const recognizer = speechService.createRecognizer({
      lang: activeLang,
      onInterim: (interim) => setLivePreview(interim),
      onFinal: (finalText) => {
        setLivePreview('');
        emitTranscript(finalText, true);
      },
      onError: (errMsg) => {
        setError(errMsg);
        setIsListening(false);
        setLivePreview('');
      },
      onEnd: () => {
        setIsListening(false);
        setLivePreview('');
      }
    });

    if (recognizer) {
      recognizerRef.current = recognizer;
      try {
        recognizer.start();
        setIsListening(true);
      } catch {
        setError('Could not access microphone.');
        setIsListening(false);
      }
    }
  };

  const isSmall = size === 'sm';
  const btnTitle = title || (isListening ? `Listening for ${label}... click to stop` : `Speak ${label} via voice`);

  return (
    <div className={`inline-flex items-center gap-1.5 ${className}`}>
      <button
        type="button"
        onClick={handleClick}
        title={btnTitle}
        aria-label={btnTitle}
        className={`flex items-center justify-center rounded-lg transition-all border ${
          isSmall ? 'p-1.5 text-xs' : 'px-2.5 py-1.5 text-xs font-medium'
        } ${
          isListening
            ? 'bg-red-500 text-white border-red-600 animate-pulse shadow-sm'
            : 'bg-forest-50 text-forest border-forest-200 hover:bg-forest-100'
        }`}
      >
        {isListening ? <MicOff className="w-3.5 h-3.5" /> : <Mic className="w-3.5 h-3.5" />}
        {!isSmall && <span className="ml-1">{isListening ? 'Stop' : 'Speak'}</span>}
      </button>

      {isListening && livePreview && (
        <span className="text-[11px] text-forest bg-forest-50 px-2 py-0.5 rounded-md border border-forest-200 truncate max-w-[140px]">
          {livePreview}...
        </span>
      )}

      {error && (
        <span className="text-[11px] text-amber-700 bg-amber-50 px-1.5 py-0.5 rounded flex items-center gap-1" title={error}>
          <AlertCircle className="w-3 h-3 shrink-0" />
          <span className="hidden sm:inline truncate max-w-[160px]">{error}</span>
        </span>
      )}
    </div>
  );
}
