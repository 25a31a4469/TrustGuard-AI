import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { AudioWaveform, Languages, Loader2, Square, Volume2 } from 'lucide-react';
import { LANGUAGE_META, useApp } from '../context/AppContext';
import { api } from '../services/api';
import { ScanResponse, SupportedLanguage } from '../types';
import { EvidencePanel } from '../components/EvidencePanel';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { VoiceInputButton } from '../components/VoiceInputButton';

export const RegionalAiPage: React.FC = () => {
  const { t } = useTranslation();
  const { language, setLanguage, speakText, stopSpeech, refreshAlerts } = useApp();
  const [targetLang, setTargetLang] = useState<SupportedLanguage>(language === 'en' ? 'te' : language);
  const [text, setText] = useState('');
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScanResponse | null>(null);

  useEffect(() => {
    if (language !== 'en') setTargetLang(language);
  }, [language]);

  const loadTeluguSample = () => {
    setTargetLang('te');
    setText(
      'మీ బ్యాంక్ ఖాతా ఈ రోజు బ్లాక్ అవుతుంది. వెంటనే మీ 6 అంకెల OTP మరియు UPI PIN పంపండి లేదా లింక్ క్లిక్ చేయండి: http://sbi-telugu-kyc.xyz'
    );
  };

  const loadHindiSample = () => {
    setTargetLang('hi');
    setText('आपका केवाईसी आज बंद हो जाएगा। तुरंत ओटीपी बताएं और पैसे भेजें।');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const fd = new FormData();
      if (text.trim()) fd.append('text', text.trim());
      fd.append('target_language', targetLang);
      if (audioFile) fd.append('audio', audioFile);

      const res = await api.scanRegional(fd);
      setResult(res);
      setLanguage(targetLang);
      await refreshAlerts();
    } catch (err: any) {
      setError(err.message || 'Regional analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const regData = result?.result;

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        badge={t('regionalAi.badge')}
        title={t('regionalAi.title')}
        subtitle={t('regionalAi.subtitle')}
        visualKind="regionalAi"
        Icon={Languages}
        workflowSteps={[t('regionalAi.wf1'), t('regionalAi.wf2'), t('regionalAi.wf3')]}
        exampleInput={t('regionalAi.exInput')}
        exampleOutput={t('regionalAi.exOutput')}
        onTryExample={loadTeluguSample}
        tryExampleLabel={t('regionalAi.sampleTe')}
        rightSlot={
          <button
            type="button"
            onClick={loadHindiSample}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] px-3.5 py-2 font-sans text-xs font-semibold text-[#123B70] hover:bg-[#DBEAFE]"
          >
            {t('regionalAi.sampleHi')}
          </button>
        }
      />

      <form onSubmit={handleSubmit} className="saas-card rounded-2xl p-6 space-y-4">
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          <div className="lg:col-span-8">
            <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
              <label className="font-sans text-xs font-semibold text-[#172B4D]">{t('regionalAi.inputLabel')}</label>
              <VoiceInputButton
                language={targetLang}
                onTranscript={(spoken) => setText((prev) => `${prev} ${spoken}`.trim())}
              />
            </div>
            <textarea
              rows={5}
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder={t('regionalAi.inputPh')}
              className="w-full rounded-xl border border-slate-300 bg-white p-3.5 text-sm text-[#172B4D] placeholder-slate-400 focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
            />
          </div>

          <div className="space-y-4 lg:col-span-4">
            <div>
              <label className="mb-1.5 block font-sans text-xs font-semibold text-[#172B4D]">
                {t('regionalAi.outputLangLabel')}
              </label>
              <select
                value={targetLang}
                onChange={(e) => setTargetLang(e.target.value as SupportedLanguage)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
              >
                {Object.entries(LANGUAGE_META).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.native} ({v.name})
                  </option>
                ))}
              </select>
            </div>

            <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-[#F8FAFC] p-4 text-center hover:border-[#2563EB]">
              <AudioWaveform className="h-6 w-6 text-[#2563EB] mb-1" />
              <span className="font-sans text-xs font-semibold text-[#123B70]">
                {audioFile ? audioFile.name : t('regionalAi.audioLabel')}
              </span>
              <input
                type="file"
                accept=".wav,.mp3,.m4a,.ogg,.webm"
                className="hidden"
                onChange={(e) => setAudioFile(e.target.files?.[0] || null)}
              />
            </label>
          </div>
        </div>

        {error && <div className="rounded-xl border border-red-200 bg-red-50 p-3 font-sans text-xs text-[#DC2626]">{error}</div>}

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#123B70] to-[#2563EB] px-6 py-3 font-sans text-sm font-bold text-white hover:brightness-110 disabled:opacity-50"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Languages className="h-4 w-4" />}
            {loading ? t('regionalAi.btnRunning') : t('regionalAi.btnRun')}
          </button>
        </div>
      </form>

      {result && regData && (
        <div className="space-y-5">
          <div className="saas-card rounded-2xl border-l-4 border-l-[#2563EB] p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="font-sans text-xs font-bold uppercase tracking-wider text-[#2563EB]">
                  {t('regionalAi.detected')}: {regData.detected_language_name} → {t('regionalAi.explanationIn')}{' '}
                  {regData.target_language_name}
                </span>
                <h3 className="mt-1 font-display text-lg font-bold text-[#123B70]">{regData.localized_warning}</h3>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => speakText(regData.localized_warning, targetLang)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#123B70] px-3.5 py-2 font-sans text-xs font-semibold text-white hover:bg-[#1E40AF]"
                >
                  <Volume2 className="h-4 w-4" />
                  {t('regionalAi.playWarning')}
                </button>
                <button
                  type="button"
                  onClick={() => speakText(regData.telugu_voice_guidance, 'te')}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] px-3.5 py-2 font-sans text-xs font-semibold text-[#123B70] hover:bg-[#DBEAFE]"
                >
                  <Volume2 className="h-4 w-4 text-[#2563EB]" />
                  {t('regionalAi.teluguVoice')}
                </button>
                <button
                  type="button"
                  onClick={stopSpeech}
                  className="rounded-xl border border-slate-300 bg-white p-2 text-[#475569] hover:text-[#123B70]"
                  title="Stop"
                >
                  <Square className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4">
                <div className="font-sans text-[11px] font-semibold text-[#64748B]">
                  {t('regionalAi.enTrans')} ({regData.translation_status})
                </div>
                <p className="mt-1 font-serif text-sm text-[#172B4D]">{regData.english_translation}</p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4">
                <div className="font-sans text-[11px] font-semibold text-[#64748B]">
                  {t('regionalAi.locAnalysis')} ({regData.target_language_name})
                </div>
                <p className="mt-1 font-serif text-sm text-[#172B4D]">{regData.localized_explanation}</p>
              </div>
            </div>
          </div>

          <EvidencePanel scan={result} />
        </div>
      )}
    </div>
  );
};
