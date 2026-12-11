import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { AlertTriangle, CheckCircle2, ExternalLink, FileImage, FileText, Loader2, Newspaper, SearchCheck, ShieldAlert, Trash2 } from 'lucide-react';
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
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);
  const [checkExternal, setCheckExternal] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScanResponse | null>(null);

  const handleImageSelect = (file: File | null) => {
    if (!file) return;
    if (!/\.(png|jpg|jpeg|webp|pdf)$/i.test(file.name)) {
      setError('Unsupported document format. Please choose PNG, JPG, JPEG, WEBP, or PDF.');
      return;
    }
    if (file.size > 25 * 1024 * 1024) {
      setError('File exceeds the 25 MB upload limit.');
      return;
    }
    setImageFile(file);
    setImagePreview(file.name.toLowerCase().endsWith('.pdf') ? null : URL.createObjectURL(file));
    setError(null);
  };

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
    setProgress(0);
    try {
      const fd = new FormData();
      if (headline.trim()) fd.append('headline', headline.trim());
      if (text.trim()) fd.append('text', text.trim());
      fd.append('language', language);
      fd.append('check_external', String(checkExternal));
      if (imageFile) fd.append('image', imageFile);

      const res = await api.scanFakeNews(fd, setProgress);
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
            <label
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                const f = e.dataTransfer.files?.[0];
                if (f) handleImageSelect(f);
              }}
              className="relative flex flex-1 cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-[#F8FAFC] p-6 text-center hover:border-[#2563EB]"
            >
              {imagePreview ? (
                <div className="space-y-2">
                  <img src={imagePreview} alt="Uploaded screenshot preview" className="mx-auto max-h-36 rounded-lg border border-slate-200 object-contain bg-white p-1" />
                  <span className="block font-sans text-xs font-semibold text-[#123B70]">{imageFile?.name}</span>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.preventDefault();
                      setImageFile(null);
                      setImagePreview(null);
                    }}
                    className="inline-flex items-center gap-1 rounded-lg bg-red-50 px-2.5 py-1 font-sans text-[11px] font-semibold text-[#DC2626] hover:bg-red-100"
                  >
                    <Trash2 className="h-3 w-3" /> Remove
                  </button>
                </div>
              ) : imageFile?.name.toLowerCase().endsWith('.pdf') ? (
                <div className="space-y-2">
                  <FileText className="mx-auto h-8 w-8 text-[#2563EB]" />
                  <span className="block font-sans text-xs font-semibold text-[#123B70]">{imageFile.name} (PDF)</span>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.preventDefault();
                      setImageFile(null);
                      setImagePreview(null);
                    }}
                    className="inline-flex items-center gap-1 rounded-lg bg-red-50 px-2.5 py-1 font-sans text-[11px] font-semibold text-[#DC2626] hover:bg-red-100"
                  >
                    <Trash2 className="h-3 w-3" /> Remove
                  </button>
                </div>
              ) : (
                <>
                  <FileImage className="h-8 w-8 text-[#2563EB] mb-2" />
                  <span className="font-sans text-sm font-semibold text-[#123B70]">
                    {t('fakeNews.uploadLabel')}
                  </span>
                  <span className="mt-1 font-sans text-xs text-[#64748B]">PNG, JPG, JPEG, WEBP, or PDF</span>
                </>
              )}
              <input
                type="file"
                accept=".png,.jpg,.jpeg,.webp,.pdf"
                className="hidden"
                onChange={(e) => handleImageSelect(e.target.files?.[0] || null)}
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

        {loading && (
          <div className="space-y-1.5">
            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
              <div className="h-full bg-[#2563EB] transition-all" style={{ width: `${Math.max(20, progress)}%` }} />
            </div>
            <p className="font-sans text-xs text-[#475569]">
              {progress < 100 ? `Uploading (${progress}%)...` : 'Extracting screenshot text & running NLP + SHAP analysis...'}
            </p>
          </div>
        )}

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
          <div className="saas-card rounded-2xl p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
                  {t('fakeNews.verdictLabel')}: {resData.verdict}
                </h3>
                <p className="mt-1 font-sans text-xs text-[#475569]">
                  Risk Band: <span className="font-semibold text-[#123B70]">{resData.risk_band || result.risk_level}</span>
                  {' • '}Final Risk Score: <span className="font-mono font-bold text-[#123B70]">{result.risk_score}/100</span>
                  {' • '}Detection Confidence: <span className="font-mono font-bold text-[#123B70]">{result.detection_confidence}%</span>
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-lg border border-slate-200 bg-[#F8FAFC] px-2.5 py-1 font-mono text-xs font-semibold text-[#475569]">
                  {t('fakeNews.mlSignal')}: {resData.ml_misleading_probability}%
                </span>
                {typeof resData.malicious_risk_score === 'number' && (
                  <span className="rounded-lg border border-blue-200 bg-[#EFF6FF] px-2.5 py-1 font-mono text-xs font-semibold text-[#123B70]">
                    Security Risk: {resData.malicious_risk_score}/100
                  </span>
                )}
              </div>
            </div>

            {(resData.manual_review_recommended || resData.verdict === 'NEEDS MANUAL REVIEW') && (
              <div className="flex items-start gap-2.5 rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-xs text-amber-900">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[#D97706]" />
                <div>
                  <span className="font-sans font-bold uppercase tracking-wide">Manual Review Recommended</span>
                  <p className="mt-0.5 font-serif text-[#78350F]">
                    {resData.verification_gate?.reasons?.length
                      ? resData.verification_gate.reasons.join(' ')
                      : 'Independent primary-source confirmation is recommended before acting on or forwarding this content.'}
                  </p>
                </div>
              </div>
            )}

            {resData.risk_reasoning && (
              <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3.5 text-xs">
                <div className="font-sans font-bold text-[#123B70]">Why It Received This Risk Classification</div>
                <p className="mt-1 font-serif leading-relaxed text-[#334155]">{resData.risk_reasoning}</p>
              </div>
            )}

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

            {resData.malicious_indicators?.length > 0 && (
              <div className="rounded-xl border border-red-200 bg-red-50/70 p-3.5 text-xs">
                <div className="flex items-center gap-1.5 font-sans font-bold text-[#DC2626]">
                  <ShieldAlert className="h-4 w-4" />
                  <span>Malicious Content & Security Indicators ({resData.malicious_indicators.length})</span>
                </div>
                <ul className="mt-2 space-y-1.5">
                  {resData.malicious_indicators.map((m: any, i: number) => (
                    <li key={i} className="font-serif text-[#7F1D1D]">
                      <span className="font-sans font-semibold">[{m.severity || 'HIGH'}] {m.indicator}:</span> {m.detail}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {(resData.evidence_cross_check || resData.trusted_sources_consulted?.length > 0) && (
              <div className="rounded-xl border border-slate-200 bg-white p-3.5 text-xs space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 font-sans font-bold text-[#123B70]">
                    <CheckCircle2 className="h-4 w-4 text-[#2563EB]" />
                    <span>Evidence Cross-Check: {resData.evidence_cross_check?.status || 'Unverified'}</span>
                  </div>
                </div>
                {resData.evidence_cross_check?.note && (
                  <p className="font-serif text-[#334155]">{resData.evidence_cross_check.note}</p>
                )}
                {resData.trusted_sources_consulted?.length > 0 && (
                  <div>
                    <div className="font-sans text-[11px] font-semibold uppercase tracking-wide text-[#64748B]">
                      Trusted Sources Consulted
                    </div>
                    <div className="mt-1 flex flex-wrap gap-1.5">
                      {resData.trusted_sources_consulted.map((src: string, idx: number) => (
                        <span key={idx} className="rounded-md border border-slate-200 bg-[#F8FAFC] px-2 py-0.5 font-sans text-[11px] text-[#334155]">
                          {src}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {resData.ocr_validation?.has_ocr && (
              <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 text-xs">
                <span className="font-sans font-semibold text-[#123B70]">OCR Cross-Validation ({resData.ocr_validation.alignment}): </span>
                <span className="font-serif text-[#334155]">{resData.ocr_validation.note}</span>
              </div>
            )}

            {(resData.ocr?.cleaned_text || resData.ocr?.text) && (
              <div className="mt-4 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF]/60 p-3.5 text-xs">
                <div className="font-sans font-bold text-[#123B70]">Extracted OCR Text ({resData.ocr.engine})</div>
                <p className="mt-1 whitespace-pre-line font-serif text-[#334155]">
                  {resData.ocr.cleaned_text || resData.ocr.text}
                </p>
                {resData.ocr.raw_text &&
                  resData.ocr.raw_text.trim() !== (resData.ocr.cleaned_text || resData.ocr.text).trim() && (
                    <details className="mt-2 border-t border-[#BFDBFE]/80 pt-2">
                      <summary className="cursor-pointer font-sans text-[11px] font-semibold text-[#2563EB] hover:underline">
                        View raw OCR text
                      </summary>
                      <p className="mt-1.5 whitespace-pre-line font-mono text-[11px] text-[#475569]">
                        {resData.ocr.raw_text}
                      </p>
                    </details>
                  )}
              </div>
            )}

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

            {resData.limitations?.length > 0 && (
              <div className="border-t border-slate-200 pt-3 text-xs">
                <div className="font-sans font-semibold text-[#64748B]">Verification Limitations</div>
                <ul className="mt-1 list-disc pl-4 space-y-0.5 font-serif text-[#475569]">
                  {resData.limitations.map((lim: string, i: number) => (
                    <li key={i}>{lim}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          <EvidencePanel scan={result} />
        </div>
      )}
    </div>
  );
};
