import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { ExternalLink, FileImage, Loader2, Newspaper, SearchCheck } from 'lucide-react';
import { api } from '../services/api';
import { useApp } from '../context/AppContext';
import { ScanResponse } from '../types';
import { EvidencePanel } from '../components/EvidencePanel';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { VoiceInputButton } from '../components/VoiceInputButton';

export const FakeNewsPage: React.FC = () => {
  const { t } = useTranslation();
  const { language, refreshAlerts } = useApp();
  const [headline, setHeadline] = useState('');
  const [text, setText] = useState('');
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [checkExternal, setCheckExternal] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScanResponse | null>(null);

  const loadExample = () => {
    setHeadline('URGENT ALERT: RBI banning all 500 rupee notes starting midnight tonight!!');
    setText(
      'BREAKING: Authorities are hiding this secret decision! Forward this message to 10 WhatsApp groups immediately before it is deleted! 100% proven insider leak.'
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const fd = new FormData();
      if (headline.trim()) fd.append('headline', headline.trim());
      if (text.trim()) fd.append('text', text.trim());
      fd.append('language', language);
      fd.append('check_external', String(checkExternal));
      if (imageFile) fd.append('image', imageFile);

      const res = await api.scanFakeNews(fd);
      setResult(res);
      await refreshAlerts();
    } catch (err: any) {
      setError(err.message || 'Fake news analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const resData = result?.result;

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        badge={t('fakeNews.badge')}
        title={t('fakeNews.title')}
        subtitle={t('fakeNews.subtitle')}
        visualKind="fakeNews"
        Icon={Newspaper}
        workflowSteps={[t('fakeNews.wf1'), t('fakeNews.wf2'), t('fakeNews.wf3')]}
        exampleInput={t('fakeNews.exInput')}
        exampleOutput={t('fakeNews.exOutput')}
        onTryExample={loadExample}
        tryExampleLabel={t('fakeNews.loadSample')}
        rightSlot={
          <Link
            to="/fact-checker"
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] px-3.5 py-2 font-sans text-xs font-semibold text-[#123B70] hover:bg-[#DBEAFE]"
          >
            <SearchCheck className="h-3.5 w-3.5 text-[#2563EB]" />
            <span>Open Full AI Fact Checker</span>
          </Link>
        }
      />

      <form onSubmit={handleSubmit} className="saas-card rounded-2xl p-6 space-y-4">
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <div className="space-y-4">
            <div>
              <label className="mb-1.5 block font-sans text-xs font-semibold text-[#172B4D]">
                {t('fakeNews.headlineLabel')}
              </label>
              <input
                type="text"
                value={headline}
                onChange={(e) => setHeadline(e.target.value)}
                placeholder={t('fakeNews.headlinePh')}
                className="w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm text-[#172B4D] placeholder-slate-400 focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
              />
            </div>

            <div>
              <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                <label className="font-sans text-xs font-semibold text-[#172B4D]">
                  {t('fakeNews.bodyLabel')}
                </label>
                <VoiceInputButton onTranscript={(spoken) => setText((prev) => `${prev} ${spoken}`.trim())} />
              </div>
              <textarea
                rows={5}
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder={t('fakeNews.bodyPh')}
                className="w-full rounded-xl border border-slate-300 bg-white p-3.5 text-sm text-[#172B4D] placeholder-slate-400 focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
              />
            </div>
          </div>

          <div className="flex flex-col justify-between space-y-4">
            <label className="flex flex-1 cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-[#F8FAFC] p-6 text-center hover:border-[#2563EB]">
              <FileImage className="h-8 w-8 text-[#2563EB] mb-2" />
              <span className="font-sans text-sm font-semibold text-[#123B70]">
                {imageFile ? imageFile.name : t('fakeNews.uploadLabel')}
              </span>
              <span className="mt-1 font-sans text-xs text-[#64748B]">{t('fakeNews.uploadSub')}</span>
              <input
                type="file"
                accept=".png,.jpg,.jpeg,.webp"
                className="hidden"
                onChange={(e) => setImageFile(e.target.files?.[0] || null)}
              />
            </label>

            <label className="flex items-center gap-2.5 rounded-xl border border-slate-200 bg-[#F8FAFC] p-3 font-sans text-xs text-[#334155]">
              <input
                type="checkbox"
                checked={checkExternal}
                onChange={(e) => setCheckExternal(e.target.checked)}
                className="rounded border-slate-300 text-[#2563EB]"
              />
              <span>{t('fakeNews.extCheck')}</span>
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
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Newspaper className="h-4 w-4" />}
            {loading ? t('fakeNews.btnRunning') : t('fakeNews.btnRun')}
          </button>
        </div>
      </form>

      {result && resData && (
        <div className="space-y-5">
          <div className="saas-card rounded-2xl p-5">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
                {t('fakeNews.verdictLabel')}: {resData.verdict}
              </h3>
              <span className="font-mono text-xs font-semibold text-[#475569]">
                {t('fakeNews.mlSignal')}: {resData.ml_misleading_probability}%
              </span>
            </div>

            <div className="space-y-2.5">
              {(resData.highlighted_sentences || []).map((s: any, idx: number) => (
                <div
                  key={idx}
                  className={`rounded-xl border p-3.5 ${
                    s.flagged
                      ? s.severity === 'HIGH'
                        ? 'border-red-200 bg-red-50'
                        : 'border-amber-200 bg-amber-50'
                      : 'border-slate-200 bg-[#F8FAFC]'
                  }`}
                >
                  <p className="font-serif text-sm text-[#172B4D]">{s.sentence}</p>
                  {s.reasons?.length > 0 && (
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {s.reasons.map((r: string, i: number) => (
                        <span key={i} className="rounded border border-amber-200 bg-white px-2 py-0.5 font-sans text-[11px] font-medium text-[#B45309]">
                          {r}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>

            {resData.source_context?.matches?.length > 0 && (
              <div className="mt-4 border-t border-slate-200 pt-3">
                <div className="font-sans text-xs font-semibold text-[#334155] mb-2">{t('fakeNews.refTopics')}</div>
                <div className="flex flex-wrap gap-2">
                  {resData.source_context.matches.map((m: any, i: number) => (
                    <a
                      key={i}
                      href={m.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-lg border border-[#BFDBFE] bg-[#EFF6FF] px-2.5 py-1 font-sans text-xs font-medium text-[#123B70] hover:bg-[#DBEAFE]"
                    >
                      {m.title}
                      <ExternalLink className="h-3 w-3" />
                    </a>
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
