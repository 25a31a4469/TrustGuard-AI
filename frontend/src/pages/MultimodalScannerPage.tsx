import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  AudioWaveform,
  FileImage,
  Film,
  Layers,
  Link2,
  Loader2,
  MessageSquareText,
  ScanSearch,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import { LANGUAGE_META, useApp } from '../context/AppContext';
import { api } from '../services/api';
import { ScanResponse, SupportedLanguage } from '../types';
import { EvidencePanel } from '../components/EvidencePanel';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { RiskBadge } from '../components/RiskBadge';
import { VoiceInputButton } from '../components/VoiceInputButton';

export const MultimodalScannerPage: React.FC = () => {
  const { t } = useTranslation();
  const { language, refreshAlerts } = useApp();
  const [selectedLang, setSelectedLang] = useState<SupportedLanguage>(language);
  const [text, setText] = useState('');
  const [url, setUrl] = useState('');
  const [contextMode, setContextMode] = useState('general');

  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [audioPreview, setAudioPreview] = useState<string | null>(null);
  const [videoFile, setVideoFile] = useState<File | null>(null);

  const [dragActive, setDragActive] = useState(false);
  const [loading, setLoading] = useState(false);
  const [uploadPct, setUploadPct] = useState(0);
  const [stageText, setStageText] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScanResponse | null>(null);

  useEffect(() => {
    setSelectedLang(language);
  }, [language]);

  const handleImageSelect = (file: File | null) => {
    if (!file) return;
    setImageFile(file);
    const reader = new FileReader();
    reader.onload = () => setImagePreview(reader.result as string);
    reader.readAsDataURL(file);
  };

  const handleAudioSelect = (file: File | null) => {
    if (!file) return;
    setAudioFile(file);
    setAudioPreview(URL.createObjectURL(file));
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
    const files = Array.from(e.dataTransfer.files);
    for (const f of files) {
      const lower = f.name.toLowerCase();
      if (/\.(png|jpg|jpeg|webp)$/.test(lower)) handleImageSelect(f);
      else if (/\.(wav|mp3|m4a|ogg)$/.test(lower)) handleAudioSelect(f);
      else if (/\.(mp4|mov|webm)$/.test(lower)) setVideoFile(f);
    }
  };

  const loadSampleMultiThreat = () => {
    setText(
      'URGENT SBI ALERT: Your YONO banking KYC expires in 2 hours. Share the 6-digit OTP sent to your phone or verify immediately to prevent permanent account freeze.'
    );
    setUrl('http://sbi-kyc-verify-portal.xyz/login/otp');
    setContextMode('general');
    setError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!text.trim() && !url.trim() && !imageFile && !audioFile && !videoFile) {
      setError(t('scanner.errEmpty'));
      return;
    }

    setLoading(true);
    setError(null);
    setUploadPct(0);
    setStageText(t('scanner.stageUpload'));

    try {
      const fd = new FormData();
      if (text.trim()) fd.append('text', text.trim());
      if (url.trim()) fd.append('url', url.trim());
      fd.append('language', selectedLang);
      fd.append('context_mode', contextMode);
      if (imageFile) fd.append('image', imageFile);
      if (audioFile) fd.append('audio', audioFile);
      if (videoFile) fd.append('video', videoFile);

      const res = await api.scanMultimodal(fd, (pct) => {
        setUploadPct(pct);
        if (pct >= 100) {
          setStageText(t('scanner.stageProcess'));
        }
      });

      setResult(res);
      await refreshAlerts();
    } catch (err: any) {
      setError(err.message || 'Multimodal analysis failed.');
    } finally {
      setLoading(false);
      setStageText('');
    }
  };

  const modalityScores = result?.result?.modality_scores || {};
  const methodology = result?.result?.scoring_methodology || {};

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        badge={t('scanner.badge')}
        title={t('scanner.title')}
        subtitle={t('scanner.subtitle')}
        visualKind="multimodal"
        Icon={ScanSearch}
        workflowSteps={[t('scanner.wf1'), t('scanner.wf2'), t('scanner.wf3')]}
        exampleInput={t('scanner.exInput')}
        exampleOutput={t('scanner.exOutput')}
        onTryExample={loadSampleMultiThreat}
        tryExampleLabel={t('scanner.loadSample')}
      />

      <form onSubmit={handleSubmit} className="saas-card rounded-2xl p-6 space-y-5">
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div className="space-y-4">
            <div>
              <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                <label className="flex items-center gap-2 font-sans text-xs font-semibold text-[#172B4D]">
                  <MessageSquareText className="h-4 w-4 text-[#2563EB]" />
                  {t('scanner.textLabel')}
                </label>
                <VoiceInputButton
                  language={selectedLang}
                  onTranscript={(spoken) => setText((prev) => `${prev} ${spoken}`.trim())}
                />
              </div>
              <textarea
                rows={4}
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder={t('scanner.textPh')}
                className="w-full rounded-xl border border-slate-300 bg-white p-3.5 text-sm text-[#172B4D] placeholder-slate-400 focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
              />
            </div>

            <div>
              <label className="mb-1.5 flex items-center gap-2 font-sans text-xs font-semibold text-[#172B4D]">
                <Link2 className="h-4 w-4 text-[#2563EB]" />
                {t('scanner.urlLabel')}
              </label>
              <input
                type="text"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder={t('scanner.urlPh')}
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-[#172B4D] placeholder-slate-400 focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
              />
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block font-sans text-xs font-semibold text-[#475569]">{t('scanner.contextLabel')}</label>
                <select
                  value={contextMode}
                  onChange={(e) => setContextMode(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-xs text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
                >
                  <option value="general">{t('scanner.ctxGeneral')}</option>
                  <option value="fake_news">{t('scanner.ctxFakeNews')}</option>
                  <option value="fact_check">AI Fact Check + Evidence Search</option>
                  <option value="student">StudentShield (Internship / Scholarship / Offer)</option>
                  <option value="document">{t('scanner.ctxDocument')}</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block font-sans text-xs font-semibold text-[#475569]">{t('scanner.outputLangLabel')}</label>
                <select
                  value={selectedLang}
                  onChange={(e) => setSelectedLang(e.target.value as SupportedLanguage)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-xs text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
                >
                  {Object.entries(LANGUAGE_META).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v.native} ({v.name})
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </div>

          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={handleDrop}
            className={`flex flex-col justify-between rounded-2xl border-2 border-dashed p-5 transition ${
              dragActive ? 'border-[#2563EB] bg-[#DBEAFE]/50' : 'border-slate-300 bg-[#F8FAFC]'
            }`}
          >
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <div className="rounded-xl bg-[#DBEAFE] p-2.5 text-[#123B70]">
                  <UploadCloud className="h-5 w-5" />
                </div>
                <div>
                  <div className="font-sans text-sm font-semibold text-[#123B70]">{t('scanner.dropTitle')}</div>
                  <div className="font-sans text-xs text-[#64748B]">{t('scanner.dropSub')}</div>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <label className="cursor-pointer rounded-xl border border-slate-200 bg-white p-3 hover:border-[#2563EB] transition">
                  <div className="flex items-center gap-2 font-sans text-xs font-semibold text-[#123B70]">
                    <FileImage className="h-4 w-4 text-[#2563EB]" />
                    <span>{imageFile ? t('scanner.replaceImg') : t('scanner.uploadImg')}</span>
                  </div>
                  <input
                    type="file"
                    accept=".png,.jpg,.jpeg,.webp"
                    className="hidden"
                    onChange={(e) => handleImageSelect(e.target.files?.[0] || null)}
                  />
                  <p className="mt-1 truncate font-sans text-[11px] text-[#64748B]">
                    {imageFile ? imageFile.name : t('scanner.imgHint')}
                  </p>
                </label>

                <label className="cursor-pointer rounded-xl border border-slate-200 bg-white p-3 hover:border-[#2563EB] transition">
                  <div className="flex items-center gap-2 font-sans text-xs font-semibold text-[#123B70]">
                    <AudioWaveform className="h-4 w-4 text-[#2563EB]" />
                    <span>{audioFile ? t('scanner.replaceAudio') : t('scanner.uploadAudio')}</span>
                  </div>
                  <input
                    type="file"
                    accept=".wav,.mp3,.m4a,.ogg"
                    className="hidden"
                    onChange={(e) => handleAudioSelect(e.target.files?.[0] || null)}
                  />
                  <p className="mt-1 truncate font-sans text-[11px] text-[#64748B]">
                    {audioFile ? audioFile.name : t('scanner.audioHint')}
                  </p>
                </label>

                <label className="cursor-pointer rounded-xl border border-slate-200 bg-white p-3 hover:border-[#2563EB] transition sm:col-span-2">
                  <div className="flex items-center justify-between gap-2 font-sans text-xs font-semibold text-[#123B70]">
                    <span className="flex items-center gap-2">
                      <Film className="h-4 w-4 text-[#2563EB]" />
                      <span>{videoFile ? `Video Ready: ${videoFile.name}` : 'Optional Video Clip (.mp4, .mov, .webm)'}</span>
                    </span>
                    {videoFile && (
                      <button
                        type="button"
                        onClick={(e) => {
                          e.preventDefault();
                          setVideoFile(null);
                        }}
                        className="text-[#DC2626] hover:underline"
                      >
                        Remove
                      </button>
                    )}
                  </div>
                  <input
                    type="file"
                    accept=".mp4,.mov,.webm"
                    className="hidden"
                    onChange={(e) => setVideoFile(e.target.files?.[0] || null)}
                  />
                  <p className="mt-1 truncate font-sans text-[11px] text-[#64748B]">
                    {videoFile ? `${(videoFile.size / (1024 * 1024)).toFixed(2)} MB staged for OpenCV & PyAV analysis` : 'Optional deepfake video + audio-visual sync inspection'}
                  </p>
                </label>
              </div>

              {(imagePreview || audioPreview) && (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {imagePreview && (
                    <div className="relative rounded-xl border border-slate-200 bg-white p-2">
                      <img src={imagePreview} alt="Preview" className="h-24 w-full rounded-lg object-contain" />
                      <button
                        type="button"
                        onClick={() => {
                          setImageFile(null);
                          setImagePreview(null);
                        }}
                        className="absolute right-2 top-2 rounded-lg bg-white p-1 text-[#DC2626] shadow-xs hover:bg-red-50"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  )}
                  {audioPreview && (
                    <div className="relative flex flex-col justify-center rounded-xl border border-slate-200 bg-white p-3">
                      <div className="mb-1.5 flex items-center justify-between font-sans text-[11px] text-[#334155]">
                        <span className="truncate pr-6">{audioFile?.name}</span>
                        <button
                          type="button"
                          onClick={() => {
                            setAudioFile(null);
                            setAudioPreview(null);
                          }}
                          className="text-[#DC2626]"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                      <audio controls src={audioPreview} className="h-8 w-full" />
                    </div>
                  )}
                </div>
              )}
            </div>

            <div className="mt-4 pt-3 border-t border-slate-200 flex items-center justify-between font-sans text-[11px] text-[#64748B]">
              <span>{t('scanner.missingPolicy')}</span>
              <span>{t('scanner.maxSize')}</span>
            </div>
          </div>
        </div>

        {loading && (
          <div className="rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] p-4 space-y-2">
            <div className="flex items-center justify-between font-sans text-xs font-semibold text-[#123B70]">
              <span className="flex items-center gap-2">
                <Loader2 className="h-4 w-4 animate-spin text-[#2563EB]" />
                {stageText}
              </span>
              <span className="font-mono">{uploadPct}%</span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
              <div
                className="h-full bg-gradient-to-r from-[#123B70] to-[#2563EB] transition-all"
                style={{ width: `${uploadPct}%` }}
              />
            </div>
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-3.5 font-sans text-xs text-[#DC2626]">
            {error}
          </div>
        )}

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#123B70] to-[#2563EB] px-7 py-3 font-sans text-sm font-bold text-white shadow-sm transition hover:brightness-110 disabled:opacity-50"
          >
            <Layers className="h-4 w-4" />
            {loading ? t('scanner.btnRunning') : t('scanner.btnRun')}
          </button>
        </div>
      </form>

      {result && (
        <div className="space-y-5">
          <div className="saas-card rounded-2xl p-5">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
                {t('scanner.fusionTitle')}
              </h3>
              <span className="font-sans text-xs text-[#64748B]">{methodology.formula}</span>
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {Object.entries(modalityScores).map(([mod, val]: [string, any]) => {
                const lvl = val >= 75 ? 'CRITICAL' : val >= 50 ? 'HIGH' : val >= 26 ? 'MEDIUM' : 'LOW';
                return (
                  <div key={mod} className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4">
                    <div className="flex items-center justify-between">
                      <span className="font-sans text-xs font-bold uppercase text-[#172B4D]">
                        {mod} {t('scanner.detectorSuffix')}
                      </span>
                      <RiskBadge level={lvl} score={val} size="sm" />
                    </div>
                    <div className="mt-2 font-sans text-[11px] text-[#64748B]">
                      {t('scanner.weightLabel')}: {((methodology.active_weights?.[mod] || 0) * 100).toFixed(0)}%
                    </div>
                  </div>
                );
              })}
            </div>
            {typeof methodology.corroboration_bonus === 'number' && methodology.corroboration_bonus > 0 && (
              <p className="mt-3 font-sans text-xs font-semibold text-[#D97706]">
                {t('scanner.bonusApplied')}: +{methodology.corroboration_bonus} pts
              </p>
            )}
          </div>

          {result.result?.localized_guidance && (
            <div className="saas-card rounded-2xl border border-[#BFDBFE] bg-[#EFF6FF] p-5">
              <div className="font-sans text-xs font-bold uppercase text-[#2563EB]">
                {t('scanner.localizedBanner')} ({result.result.localized_guidance.language_name})
              </div>
              <p className="mt-1.5 font-serif text-sm font-medium text-[#123B70]">
                {result.result.localized_guidance.warning}
              </p>
            </div>
          )}

          <EvidencePanel scan={result} />
        </div>
      )}
    </div>
  );
};
