import React, { useState } from 'react';
import { AlertCircle, CheckCircle2, ExternalLink, Loader2, SearchCheck } from 'lucide-react';
import { EvidencePanel } from '../components/EvidencePanel';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { VoiceInputButton } from '../components/VoiceInputButton';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';
import { ScanResponse } from '../types';

const VERDICT_STYLE: Record<string, string> = {
  'Supported by available evidence': 'border-green-200 bg-green-50 text-[#16A34A]',
  'Contradicted by available evidence': 'border-red-200 bg-red-50 text-[#DC2626]',
  'Partially supported': 'border-blue-200 bg-blue-50 text-[#2563EB]',
  'Insufficient evidence': 'border-amber-200 bg-amber-50 text-[#D97706]',
  'Outdated information': 'border-amber-300 bg-amber-50 text-[#B45309]',
};

export const FactCheckerPage: React.FC = () => {
  const { language, refreshAlerts } = useApp();
  const [headline, setHeadline] = useState('');
  const [text, setText] = useState('');
  const [externalLookup, setExternalLookup] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [scan, setScan] = useState<ScanResponse | null>(null);

  const loadSample = () => {
    setHeadline('ISRO Chandrayaan-3 South Pole Landing & Old Curfew Rumor');
    setText(
      'ISRO successfully landed Chandrayaan-3 near the lunar south pole in 2023. Meanwhile a viral message claims the Reserve Bank of India banned all Rs 500 notes starting tonight without any official notification!'
    );
    setError('');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (text.trim().length < 10) {
      setError('Enter a factual claim or article excerpt of at least 10 characters.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await api.scanFactCheck({
        headline: headline.trim() || undefined,
        text: text.trim(),
        external_lookup: externalLookup,
        language,
      });
      setScan(res);
      await refreshAlerts();
    } catch (err: any) {
      setError(err.message || 'Fact check failed.');
    } finally {
      setLoading(false);
    }
  };

  const result = scan?.result;

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        title="Advanced AI Fact Checker"
        subtitle="Decompose news claims or viral forwards into individual factual statements, extract named entities and dates, retrieve real evidence snippets from public references, and display transparent evidence verdicts without inventing links."
        badge="Claim-by-Claim Evidence Verification"
        visualKind="factChecker"
        Icon={SearchCheck}
        workflowSteps={[
          'Paste or speak a news claim, forwarded alert, or article snippet.',
          'Extracts entities/dates and queries Wikipedia & DuckDuckGo reference feeds cleanly.',
          'Compares each claim and returns authentic source URLs, snippets, and limitations.',
        ]}
        exampleInput="Mixed viral claim containing a verifiable 2023 ISRO milestone alongside an unverified currency ban alert."
        exampleOutput="Separates Supported/Partially Supported entities from Insufficient/Contradicted assertions with genuine source links."
        onTryExample={loadSample}
        tryExampleLabel="Load Mixed Claim Example"
      />

      <form onSubmit={handleSubmit} className="saas-card rounded-2xl p-6 space-y-4">
        <div className="space-y-1.5">
          <label className="block font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
            Headline / Topic (Optional)
          </label>
          <input
            type="text"
            value={headline}
            onChange={(e) => setHeadline(e.target.value)}
            placeholder="e.g. Viral message claiming banking policy change"
            className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 font-sans text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
          />
        </div>

        <div className="space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
              Factual Claim / Article Text
            </label>
            <VoiceInputButton onTranscript={(spoken) => setText((prev) => `${prev} ${spoken}`.trim())} />
          </div>
          <textarea
            rows={5}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Paste one or more claims with dates, figures, or organization names..."
            className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] p-3.5 font-serif text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
          />
        </div>

        <label className="inline-flex items-center gap-2 font-sans text-xs font-medium text-[#334155]">
          <input
            type="checkbox"
            checked={externalLookup}
            onChange={(e) => setExternalLookup(e.target.checked)}
            className="rounded border-slate-300 text-[#123B70]"
          />
          <span>Enable live read-only public web reference lookup (Wikipedia / DuckDuckGo)</span>
        </label>

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 font-sans text-sm text-[#B91C1C]">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl bg-[#123B70] px-5 py-2.5 font-sans text-sm font-semibold text-white hover:bg-[#1E40AF] disabled:opacity-60"
        >
          {loading && <Loader2 className="h-4 w-4 animate-spin" />}
          <span>{loading ? 'Verifying Claims & Evidence...' : 'Run Evidence Fact Check'}</span>
        </button>
      </form>

      {result && (
        <div className="space-y-5">
          {result.preliminary_analysis_only && (
            <div className="flex items-start gap-2.5 rounded-xl border border-amber-300 bg-amber-50 p-4 font-sans text-xs text-amber-900">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#D97706]" />
              <span>
                <strong>Preliminary Analysis Only:</strong> External web evidence search was disabled or unreachable. Claims could not be externally verified and are graded conservatively.
              </span>
            </div>
          )}

          <div className="saas-card rounded-2xl p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-display text-lg font-bold text-[#123B70]">
                Overall Verdict: {result.overall_verdict}
              </h3>
              <span className={`rounded-full border px-3 py-1 font-sans text-xs font-bold ${VERDICT_STYLE[result.overall_verdict] || 'border-slate-200 bg-slate-100'}`}>
                {result.overall_verdict}
              </span>
            </div>

            {(result.extracted_entities?.length > 0 || result.extracted_dates?.length > 0) && (
              <div className="flex flex-wrap gap-2">
                {result.extracted_entities?.map((ent: string, i: number) => (
                  <span key={`e-${i}`} className="rounded-lg border border-[#BFDBFE] bg-[#EFF6FF] px-2.5 py-1 font-sans text-xs font-semibold text-[#123B70]">
                    Entity: {ent}
                  </span>
                ))}
                {result.extracted_dates?.map((dt: string, i: number) => (
                  <span key={`d-${i}`} className="rounded-lg border border-slate-200 bg-slate-100 px-2.5 py-1 font-mono text-xs text-[#334155]">
                    Year: {dt}
                  </span>
                ))}
              </div>
            )}

            <div className="space-y-3">
              {(result.claims_analyzed || []).map((c: any, idx: number) => (
                <div key={idx} className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-sans text-xs font-bold text-[#123B70]">Claim #{idx + 1}</span>
                    <span className={`rounded-full border px-2.5 py-0.5 font-sans text-[11px] font-bold ${VERDICT_STYLE[c.verdict] || 'border-slate-200 bg-white'}`}>
                      {c.verdict}
                    </span>
                  </div>
                  <p className="font-serif text-sm font-medium text-[#172B4D]">"{c.claim}"</p>
                  <p className="font-sans text-xs text-[#475569]">{c.explanation}</p>
                  {c.sources?.length > 0 && (
                    <div className="pt-2 space-y-1.5">
                      {c.sources.map((src: any, sIdx: number) => (
                        <div key={sIdx} className="rounded-lg border border-slate-200 bg-white p-2.5 text-xs">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <a
                              href={src.source_url}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 font-sans font-bold text-[#2563EB] hover:underline"
                            >
                              <CheckCircle2 className="h-3.5 w-3.5 text-[#16A34A]" />
                              <span>{src.source_name}</span>
                              <ExternalLink className="h-3 w-3" />
                            </a>
                            {src.published_date && (
                              <span className="font-mono text-[11px] text-[#64748B]">Updated: {src.published_date}</span>
                            )}
                          </div>
                          <p className="mt-1 font-serif text-[#475569]">{src.snippet}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {scan && <EvidencePanel scan={scan} />}
    </div>
  );
};
