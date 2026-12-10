import React, { useRef, useState } from 'react';
import { Mic, MicOff, Upload } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';

const SPEECH_LOCALE: Record<string, string> = {
  en: 'en-IN',
  hi: 'hi-IN',
  te: 'te-IN',
  ta: 'ta-IN',
  kn: 'kn-IN',
  ml: 'ml-IN',
  bn: 'bn-IN',
};

interface VoiceInputButtonProps {
  onTranscript: (text: string) => void;
  language?: string;
}

export const VoiceInputButton: React.FC<VoiceInputButtonProps> = ({ onTranscript, language }) => {
  const { language: ctxLang } = useApp();
  const activeLang = language || ctxLang || 'en';
  const [listening, setListening] = useState(false);
  const [statusNote, setStatusNote] = useState('');
  const recognitionRef = useRef<any>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const toggleMic = () => {
    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRec) {
      setStatusNote('Browser live mic API unavailable — use Upload Voice Note or type manually.');
      return;
    }

    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
      return;
    }

    try {
      const rec = new SpeechRec();
      rec.lang = SPEECH_LOCALE[activeLang] || 'en-IN';
      rec.interimResults = false;
      rec.maxAlternatives = 1;

      rec.onstart = () => {
        setListening(true);
        setStatusNote(`Listening (${rec.lang})... Speak clearly.`);
      };
      rec.onresult = (event: any) => {
        const spoken = event?.results?.[0]?.[0]?.transcript || '';
        if (spoken) {
          onTranscript(spoken);
          setStatusNote('Voice transcript added — verify text below before scanning.');
        }
      };
      rec.onerror = (event: any) => {
        setListening(false);
        setStatusNote(
          event.error === 'not-allowed'
            ? 'Microphone permission denied. Allow mic access or upload an audio clip.'
            : `Speech recognition error (${event.error}). Use manual typing or audio upload.`
        );
      };
      rec.onend = () => setListening(false);

      recognitionRef.current = rec;
      rec.start();
    } catch {
      setListening(false);
      setStatusNote('Could not start microphone capture.');
    }
  };

  const handleAudioUploadFallback = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setStatusNote('Transcribing uploaded voice clip...');
    try {
      const fd = new FormData();
      fd.append('audio', file);
      fd.append('language', activeLang);
      const res = await api.transcribeVoice(fd);
      if (res.transcript) {
        onTranscript(res.transcript);
        setStatusNote('Audio transcribed cleanly — review text before analyzing.');
      } else {
        setStatusNote(res.stt_note || 'Speech-to-text could not extract speech; type manually.');
      }
    } catch (err: any) {
      setStatusNote(err.message || 'Audio transcription failed.');
    } finally {
      if (fileRef.current) fileRef.current.value = '';
    }
  };

  return (
    <div className="inline-flex flex-wrap items-center gap-2">
      <button
        type="button"
        onClick={toggleMic}
        className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 font-sans text-xs font-semibold transition ${
          listening
            ? 'border-red-300 bg-red-50 text-[#DC2626]'
            : 'border-[#BFDBFE] bg-[#EFF6FF] text-[#123B70] hover:bg-[#DBEAFE]'
        }`}
      >
        {listening ? <MicOff className="h-3.5 w-3.5" /> : <Mic className="h-3.5 w-3.5 text-[#2563EB]" />}
        <span>{listening ? 'Stop Mic' : 'Voice Input'}</span>
      </button>

      <input
        ref={fileRef}
        type="file"
        accept=".wav,.mp3,.m4a,.ogg,.webm"
        className="hidden"
        onChange={handleAudioUploadFallback}
      />
      <button
        type="button"
        onClick={() => fileRef.current?.click()}
        className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 font-sans text-xs font-medium text-[#334155] hover:bg-slate-50"
      >
        <Upload className="h-3.5 w-3.5 text-[#2563EB]" />
        <span>Audio Fallback</span>
      </button>

      {statusNote && (
        <span className="font-sans text-[11px] text-[#475569]">{statusNote}</span>
      )}
    </div>
  );
};
