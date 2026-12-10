import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { AudioWaveform, Loader2, ShieldAlert, UploadCloud, Volume2 } from 'lucide-react';
import { LANGUAGE_META, useApp } from '../context/AppContext';
import { api } from '../services/api';
import { ScanResponse, SupportedLanguage } from '../types';
import { EvidencePanel } from '../components/EvidencePanel';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';

export const DeepfakeAudioPage: React.FC = () => {
  const { t } = useTranslation();
  const { language, refreshAlerts } = useApp();
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [audioPreview, setAudioPreview] = useState<string | null>(null);
  const [selectedLang, setSelectedLang] = useState<SupportedLanguage>(language);
  const [transcriptOverride, setTranscriptOverride] = useState('');
  const [loading, setLoading] = useState(false);
  const [uploadPct, setUploadPct] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScanResponse | null>(null);

  useEffect(() => {
    setSelectedLang(language);
  }, [language]);

  const handleFile = (file: File | null) => {
    if (!file) return;
    setAudioFile(file);
    setAudioPreview(URL.createObjectURL(file));
    setError(null);
  };

  const loadSampleTranscript = () => {
    setTranscriptOverride('Mom I lost my phone at the hospital after an accident, send 25000 urgently to my friend UPI now.');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!audioFile) {
      setError(t('deepfakeAudio.errNoFile'));
      return;
    }
    setLoading(true);
    setError(null);
    setUploadPct(0);
    try {
      const fd = new FormData();
      fd.append('audio', audioFile);
      fd.append('language', selectedLang);
      if (transcriptOverride.trim()) fd.append('transcript_override', transcriptOverride.trim());
      const res = await api.scanDeepfakeAudio(fd, (pct) => setUploadPct(pct));
      setResult(res);
      await refreshAlerts();
    } catch (err: any) {
      setError(err.message || 'Audio forensic analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const audioData = result?.result;
  const imp = audioData?.voice_impersonation;

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        badge={t('deepfakeAudio.badge')}
        title={t('deepfakeAudio.title')}
        subtitle={t('deepfakeAudio.subtitle')}
        visualKind="deepfakeAudio"
        Icon={AudioWaveform}
        workflowSteps={[t('deepfakeAudio.wf1'), t('deepfakeAudio.wf2'), t('deepfakeAudio.wf3')]}
        exampleInput={t('deepfakeAudio.exInput')}
        exampleOutput={t('deepfakeAudio.exOutput')}
        onTryExample={loadSampleTranscript}
        tryExampleLabel={t('deepfakeAudio.loadExampleTranscript')}
      />

      <form onSubmit={handleSubmit} className="saas-card rounded-2xl p-6 space-y-5">
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <div className="lg:col-span-6">
            <label className="flex h-full cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-[#F8FAFC] p-6 text-center hover:border-[#2563EB] transition">
              <UploadCloud className="h-9 w-9 text-[#2563EB] mb-2" />
              <span className="font-sans text-sm font-semibold text-[#123B70]">
                {audioFile ? audioFile.name : t('deepfakeAudio.uploadTitle')}
              </span>
              <span className="mt-1 font-sans text-xs text-[#64748B]">{t('deepfakeAudio.uploadSub')}</span>
              <input
                type="file"
                accept=".wav,.mp3,.m4a,.ogg,.webm"
                className="hidden"
                onChange={(e) => handleFile(e.target.files?.[0] || null)}
              />
            </label>
          </div>

          <div className="space-y-4 lg:col-span-6">
            <div>
              <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">{t('deepfakeAudio.sttLang')}</label>
              <select
                value={selectedLang}
                onChange={(e) => setSelectedLang(e.target.value as SupportedLanguage)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
              >
                {Object.entries(LANGUAGE_META).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.native} ({v.name})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">{t('deepfakeAudio.transcriptLabel')}</label>
              <textarea
                rows={2}
                value={transcriptOverride}
                onChange={(e) => setTranscriptOverride(e.target.value)}
                placeholder={t('deepfakeAudio.transcriptPh')}
                className="w-full rounded-xl border border-slate-300 bg-white p-3 text-xs text-[#172B4D] placeholder-slate-400 focus:border-[#2563EB] focus:outline-none"
              />
            </div>

            {audioPreview && (
              <div className="rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] p-3">
                <div className="mb-1.5 flex items-center gap-2 font-sans text-xs font-semibold text-[#123B70]">
                  <Volume2 className="h-4 w-4 text-[#2563EB]" />
                  {t('deepfakeAudio.playerPreview')}
                </div>
                <audio controls src={audioPreview} className="w-full h-9" />
              </div>
            )}
          </div>
        </div>

        {loading && (
          <div className="flex items-center gap-3 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] p-3 font-sans text-xs font-semibold text-[#123B70]">
            <Loader2 className="h-4 w-4 animate-spin text-[#2563EB]" />
            <span>
              {t('deepfakeAudio.processing')} ({uploadPct}%)
            </span>
          </div>
        )}

        {error && <div className="rounded-xl border border-red-200 bg-red-50 p-3 font-sans text-xs text-[#DC2626]">{error}</div>}

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#123B70] to-[#2563EB] px-6 py-3 font-sans text-sm font-bold text-white hover:brightness-110 disabled:opacity-50"
          >
            <AudioWaveform className="h-4 w-4" />
            {loading ? t('deepfakeAudio.btnRunning') : t('deepfakeAudio.btnRun')}
          </button>
        </div>
      </form>

      {result && audioData && (
        <div className="space-y-5">
          <div className="saas-card rounded-2xl p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="font-display text-lg font-bold text-[#123B70]">{audioData.classification}</h3>
                <p className="font-sans text-xs text-[#475569]">
                  {t('deepfakeAudio.duration')}: {audioData.duration_sec}s • {t('deepfakeAudio.sampleRate')}:{' '}
                  {audioData.sample_rate} Hz • {t('deepfakeAudio.baselineScore')}: {audioData.ml_synthetic_probability}%
                </p>
              </div>
              <span className="rounded-full border border-[#BFDBFE] bg-[#EFF6FF] px-3 py-1 font-mono text-xs font-bold text-[#123B70]">
                {t('deepfakeAudio.modelConf')}: {audioData.model_confidence}%
              </span>
            </div>

            <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4">
              <div className="mb-2 font-sans text-[11px] font-bold uppercase tracking-wider text-[#475569]">
                {t('deepfakeAudio.waveformTitle')}
              </div>
              <div className="flex h-24 items-center gap-[2px]">
                {(audioData.waveform || []).map((amp: number, idx: number) => (
                  <div
                    key={idx}
                    className="flex-1 rounded-full bg-gradient-to-t from-[#123B70] to-[#2563EB]"
                    style={{ height: `${Math.max(8, Math.min(100, amp * 100))}%` }}
                  />
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
              {[
                [t('deepfakeAudio.pitchMean'), `${audioData.features?.pitch_mean_hz ?? 0} Hz`],
                [t('deepfakeAudio.pitchStd'), `${audioData.features?.pitch_std_hz ?? 0} Hz`],
                [t('deepfakeAudio.mfccVar'), `${audioData.features?.mfcc_variance_mean ?? 0}`],
                [t('deepfakeAudio.specFlat'), `${audioData.features?.spectral_flatness ?? 0}`],
                [t('deepfakeAudio.specContrast'), `${audioData.features?.spectral_contrast_mean ?? 0}`],
                [t('deepfakeAudio.voiceAct'), `${audioData.features?.voiced_activity_pct ?? 0}%`],
              ].map(([k, v]) => (
                <div key={k} className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3">
                  <div className="font-sans text-[11px] text-[#64748B]">{k}</div>
                  <div className="mt-1 font-mono text-sm font-bold text-[#123B70]">{v}</div>
                </div>
              ))}
            </div>

            <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4">
              <div className="font-sans text-xs font-bold text-[#2563EB]">
                {t('deepfakeAudio.sttTitle')} ({audioData.transcription?.stt_status})
              </div>
              <p className="mt-1 font-serif text-sm text-[#172B4D]">
                {audioData.transcription?.transcript || audioData.transcription?.stt_note || t('deepfakeAudio.noTranscript')}
              </p>
            </div>
          </div>

          <div className="saas-card rounded-2xl border-l-4 border-l-[#D97706] p-6 space-y-2">
            <div className="inline-flex items-center gap-2 rounded-full border border-amber-200 bg-amber-50 px-3 py-1 font-sans text-xs font-bold text-[#D97706]">
              <ShieldAlert className="h-3.5 w-3.5" />
              {t('deepfakeAudio.impBadge')}
            </div>
            <h3 className="font-serif text-lg font-bold text-[#123B70]">{imp?.warning_type}</h3>
            <p className="font-serif text-sm text-[#334155] leading-relaxed">{imp?.identity_warning}</p>
            <p className="font-sans text-xs font-bold text-[#2563EB]">
              {t('deepfakeAudio.actionLabel')} {imp?.recommended_action}
            </p>
          </div>

          <EvidencePanel scan={result} />
        </div>
      )}
    </div>
  );
};
