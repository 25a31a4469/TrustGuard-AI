import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  Check,
  Copy,
  Download,
  FileImage,
  Loader2,
  PhoneCall,
  ShieldCheck,
  Square,
  Users,
  Volume2,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';
import { ScanResponse } from '../types';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { RiskBadge } from '../components/RiskBadge';

export const FamilySafetyPage: React.FC = () => {
  const { t } = useTranslation();
  const { language, familySimpleMode, setFamilySimpleMode, speakText, stopSpeech, refreshAlerts } = useApp();
  const [text, setText] = useState('');
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScanResponse | null>(null);
  const [copied, setCopied] = useState(false);

  const tips = (t('familySafety.tips', { returnObjects: true }) as { title: string; body: string }[]) || [];

  const handleSimpleCheck = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!text.trim() && !imageFile) {
      setError(t('familySafety.errEmpty'));
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const fd = new FormData();
      if (text.trim()) fd.append('text', text.trim());
      if (imageFile) fd.append('image', imageFile);
      fd.append('language', language);
      const res = await api.scanMultimodal(fd);
      setResult(res);
      await refreshAlerts();
    } catch (err: any) {
      setError(err.message || 'Check failed.');
    } finally {
      setLoading(false);
    }
  };

  const voiceGuidance =
    result?.result?.localized_guidance?.voice_guidance ||
    result?.summary ||
    `${t('familySafety.warnTitle')} ${t('familySafety.helpline')}`;

  const shareText = result
    ? `TRUSTGUARD AI\n${result.risk_level} (${result.risk_score}/100)\n${result.threat_category}\n${result.summary}`
    : '';

  const copyShare = () => {
    if (!shareText) return;
    navigator.clipboard.writeText(shareText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        badge={t('familySafety.badge')}
        title={t('familySafety.title')}
        subtitle={t('familySafety.subtitle')}
        visualKind="familySafety"
        Icon={Users}
        workflowSteps={[t('familySafety.wf1'), t('familySafety.wf2'), t('familySafety.wf3')]}
        rightSlot={
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => setFamilySimpleMode(!familySimpleMode)}
              className={`rounded-xl border px-4 py-2 font-sans text-xs font-bold transition ${
                familySimpleMode
                  ? 'border-[#16A34A] bg-emerald-50 text-[#16A34A]'
                  : 'border-slate-300 bg-white text-[#172B4D]'
              }`}
            >
              {familySimpleMode ? t('familySafety.simpleOn') : t('familySafety.simpleOff')}
            </button>
            <button
              type="button"
              onClick={() => speakText(voiceGuidance, language)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] px-3.5 py-2 font-sans text-xs font-semibold text-[#123B70] hover:bg-[#DBEAFE]"
            >
              <Volume2 className="h-4 w-4 text-[#2563EB]" />
              {t('familySafety.listenVoice')}
            </button>
            <button
              type="button"
              onClick={stopSpeech}
              className="rounded-xl border border-slate-300 bg-white p-2 text-[#475569]"
              title="Stop"
            >
              <Square className="h-3.5 w-3.5" />
            </button>
          </div>
        }
      />

      <form onSubmit={handleSimpleCheck} className="saas-card rounded-2xl p-6 space-y-4">
        <h2 className={`font-display ${familySimpleMode ? 'text-2xl' : 'text-lg'} font-bold text-[#123B70]`}>
          {t('familySafety.quickTitle')}
        </h2>
        <textarea
          rows={familySimpleMode ? 4 : 3}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={t('familySafety.quickPh')}
          className={`w-full rounded-xl border border-slate-300 bg-white p-4 text-[#172B4D] placeholder-slate-400 focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE] ${
            familySimpleMode ? 'text-base' : 'text-sm'
          }`}
        />

        <div className="flex flex-wrap items-center justify-between gap-3">
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-slate-300 bg-[#F8FAFC] px-4 py-2.5 font-sans text-xs font-semibold text-[#123B70] hover:border-[#2563EB]">
            <FileImage className="h-4 w-4 text-[#2563EB]" />
            <span>{imageFile ? imageFile.name : t('familySafety.attachImg')}</span>
            <input
              type="file"
              accept=".png,.jpg,.jpeg,.webp"
              className="hidden"
              onChange={(e) => setImageFile(e.target.files?.[0] || null)}
            />
          </label>

          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#123B70] to-[#2563EB] px-6 py-3 font-sans text-sm font-bold text-white hover:brightness-110 disabled:opacity-50"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
            {t('familySafety.btnCheck')}
          </button>
        </div>
        {error && <p className="font-sans text-xs text-[#DC2626]">{error}</p>}
      </form>

      {result && (
        <div
          className={`saas-card rounded-2xl border-l-4 p-6 space-y-4 ${
            result.risk_level === 'CRITICAL' || result.risk_level === 'HIGH'
              ? 'border-l-[#DC2626] bg-red-50/50'
              : result.risk_level === 'MEDIUM'
              ? 'border-l-[#D97706] bg-amber-50/50'
              : 'border-l-[#16A34A] bg-emerald-50/50'
          }`}
        >
          <div className="flex flex-wrap items-center justify-between gap-3">
            <RiskBadge level={result.risk_level} score={result.risk_score} size="lg" />
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => speakText(voiceGuidance, language)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[#BFDBFE] bg-white px-3.5 py-2 font-sans text-xs font-semibold text-[#123B70]"
              >
                <Volume2 className="h-4 w-4 text-[#2563EB]" />
                {t('familySafety.listenVoice')}
              </button>
              <button
                type="button"
                onClick={copyShare}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#123B70] px-3.5 py-2 font-sans text-xs font-semibold text-white"
              >
                {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                {copied ? t('familySafety.copiedBtn') : t('familySafety.shareBtn')}
              </button>
              <a
                href={api.downloadPdfUrl(result.id, language)}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 font-sans text-xs font-semibold text-[#172B4D]"
              >
                <Download className="h-4 w-4" />
                {t('common.pdf')}
              </a>
            </div>
          </div>

          <h3 className={`font-display ${familySimpleMode ? 'text-2xl' : 'text-lg'} font-bold text-[#123B70]`}>
            {result.risk_level === 'LOW' ? t('familySafety.safeTitle') : t('familySafety.warnTitle')}
          </h3>
          <p className={`font-serif ${familySimpleMode ? 'text-base' : 'text-sm'} text-[#334155] leading-relaxed`}>
            {result.summary}
          </p>
        </div>
      )}

      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="font-display text-lg font-bold text-[#123B70]">{t('familySafety.guideTitle')}</h3>
          <span className="inline-flex items-center gap-1.5 font-sans text-xs font-bold text-[#D97706]">
            <PhoneCall className="h-3.5 w-3.5" />
            {t('familySafety.helpline')}
          </span>
        </div>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {tips.map((tip) => (
            <div key={tip.title} className="saas-card rounded-2xl p-5">
              <h4 className={`font-serif ${familySimpleMode ? 'text-lg' : 'text-sm'} font-bold text-[#123B70]`}>
                {tip.title}
              </h4>
              <p className={`mt-2 font-serif leading-relaxed text-[#475569] ${familySimpleMode ? 'text-base' : 'text-xs'}`}>
                {tip.body}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
