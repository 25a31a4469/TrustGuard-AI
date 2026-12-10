import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { FileImage, Link2, Loader2, MessageSquareWarning } from 'lucide-react';
import { api } from '../services/api';
import { useApp } from '../context/AppContext';
import { ScanResponse } from '../types';
import { EvidencePanel } from '../components/EvidencePanel';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { RiskBadge } from '../components/RiskBadge';
import { VoiceInputButton } from '../components/VoiceInputButton';

export const ScamChatPage: React.FC = () => {
  const { t } = useTranslation();
  const { language, refreshAlerts } = useApp();
  const [text, setText] = useState('');
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScanResponse | null>(null);

  const loadSampleChat = () => {
    setText(
      `Hi, good morning.\nYour bank account will be blocked today. Click this link immediately and enter your OTP.\nVerify here: http://hdfc-kyc-urgent.xyz/otp\nPlease reply with the 6-digit code within 10 minutes.`
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const fd = new FormData();
      if (text.trim()) fd.append('text', text.trim());
      fd.append('language', language);
      if (imageFile) fd.append('image', imageFile);
      const res = await api.scanScamChat(fd);
      setResult(res);
      await refreshAlerts();
    } catch (err: any) {
      setError(err.message || 'Conversation analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const chatData = result?.result;

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        badge={t('scamChat.badge')}
        title={t('scamChat.title')}
        subtitle={t('scamChat.subtitle')}
        visualKind="scamChat"
        Icon={MessageSquareWarning}
        workflowSteps={[t('scamChat.wf1'), t('scamChat.wf2'), t('scamChat.wf3')]}
        exampleInput={t('scamChat.exInput')}
        exampleOutput={t('scamChat.exOutput')}
        onTryExample={loadSampleChat}
        tryExampleLabel={t('scamChat.loadSample')}
      />

      <form onSubmit={handleSubmit} className="saas-card rounded-2xl p-6 space-y-4">
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div>
            <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
              <label className="font-sans text-xs font-semibold text-[#172B4D]">{t('scamChat.pasteLabel')}</label>
              <VoiceInputButton onTranscript={(spoken) => setText((prev) => `${prev} ${spoken}`.trim())} />
            </div>
            <textarea
              rows={6}
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder={t('scamChat.pastePh')}
              className="w-full rounded-xl border border-slate-300 bg-white p-3.5 text-sm text-[#172B4D] placeholder-slate-400 focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
            />
          </div>

          <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-[#F8FAFC] p-5 text-center hover:border-[#2563EB]">
            {imagePreview ? (
              <img src={imagePreview} alt="Chat screenshot" className="max-h-40 rounded-lg object-contain mb-2" />
            ) : (
              <FileImage className="h-9 w-9 text-[#2563EB] mb-2" />
            )}
            <span className="font-sans text-sm font-semibold text-[#123B70]">
              {imageFile ? imageFile.name : t('scamChat.uploadLabel')}
            </span>
            <span className="mt-1 font-sans text-xs text-[#64748B]">{t('scamChat.uploadSub')}</span>
            <input
              type="file"
              accept=".png,.jpg,.jpeg,.webp"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0] || null;
                setImageFile(f);
                if (f) {
                  const r = new FileReader();
                  r.onload = () => setImagePreview(r.result as string);
                  r.readAsDataURL(f);
                }
              }}
            />
          </label>
        </div>

        {error && <div className="rounded-xl border border-red-200 bg-red-50 p-3 font-sans text-xs text-[#DC2626]">{error}</div>}

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#123B70] to-[#2563EB] px-6 py-3 font-sans text-sm font-bold text-white hover:brightness-110 disabled:opacity-50"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <MessageSquareWarning className="h-4 w-4" />}
            {loading ? t('scamChat.btnRunning') : t('scamChat.btnRun')}
          </button>
        </div>
      </form>

      {result && chatData && (
        <div className="space-y-5">
          <div className="saas-card rounded-2xl p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
                {t('scamChat.highlightTitle')}
              </h3>
              <span className="font-sans text-xs text-[#475569]">
                {t('scamChat.categoryLabel')} <strong className="text-[#123B70]">{result.threat_category}</strong>
              </span>
            </div>

            <div className="space-y-2.5">
              {(chatData.messages || []).map((m: any) => {
                const statusTxt =
                  m.status === 'suspicious'
                    ? t('scamChat.statusSuspicious')
                    : m.status === 'caution'
                    ? t('scamChat.statusCaution')
                    : t('scamChat.statusSafe');
                return (
                  <div
                    key={m.index}
                    className={`rounded-xl border p-3.5 ${
                      m.status === 'suspicious'
                        ? 'border-red-200 bg-red-50'
                        : m.status === 'caution'
                        ? 'border-amber-200 bg-amber-50'
                        : 'border-emerald-200 bg-emerald-50/70'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <p className="font-serif text-sm text-[#172B4D]">
                        <span className="mr-2 font-mono text-xs text-[#64748B]">#{m.index}</span>
                        {m.text}
                      </p>
                      <span
                        className={`shrink-0 rounded-full px-2.5 py-0.5 font-sans text-[10px] font-bold uppercase ${
                          m.status === 'suspicious'
                            ? 'bg-red-100 text-[#DC2626]'
                            : m.status === 'caution'
                            ? 'bg-amber-100 text-[#D97706]'
                            : 'bg-emerald-100 text-[#16A34A]'
                        }`}
                      >
                        {statusTxt}
                      </span>
                    </div>
                    {m.tags?.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {m.tags.map((tag: string, idx: number) => (
                          <span key={idx} className="rounded border border-red-200 bg-white px-2 py-0.5 font-sans text-[11px] font-medium text-[#DC2626]">
                            {tag}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            {chatData.embedded_url_scans?.length > 0 && (
              <div className="mt-4 border-t border-slate-200 pt-4">
                <div className="mb-2 flex items-center gap-2 font-sans text-xs font-bold text-[#D97706]">
                  <Link2 className="h-4 w-4" />
                  {t('scamChat.embeddedLinks')}
                </div>
                <div className="space-y-2">
                  {chatData.embedded_url_scans.map((u: any, i: number) => (
                    <div key={i} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-[#F8FAFC] p-3 text-xs">
                      <span className="font-mono text-[#123B70] break-all">{u.url}</span>
                      <RiskBadge level={u.risk_level} score={u.risk_score} size="sm" />
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          <EvidencePanel scan={result} />
        </div>
      )}
    </div>
  );
};
