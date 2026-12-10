import React from 'react';
import { useTranslation } from 'react-i18next';
import {
  AlertCircle,
  CheckCircle2,
  Download,
  Eye,
  FileText,
  HelpCircle,
  Info,
  ShieldAlert,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';
import { ScanResponse } from '../types';
import { RiskBadge, ScoreMeter } from './RiskBadge';
import { ShapPanel } from './ShapPanel';

export const EvidencePanel: React.FC<{ scan: ScanResponse }> = ({ scan }) => {
  const { t } = useTranslation();
  const { language } = useApp();
  const xai = scan.result?.explainable_ai || {};
  const evidenceItems = xai.evidence_items || scan.result?.indicators || [];
  const spans = xai.highlighted_spans || [];
  const unverified = xai.could_not_be_verified || [];
  const limitations = xai.model_limitations || scan.result?.limitations || [];
  const recommendations = xai.recommended_actions || scan.result?.recommendations || [];
  const locMeta = scan.result?.localization;
  const shapExps =
    xai.shap_explanations ||
    (scan.result?.shap_explanation ? [scan.result.shap_explanation] : []);

  return (
    <div className="space-y-5">
      <div className="saas-card rounded-2xl p-6">
        <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <RiskBadge level={scan.risk_level} score={scan.risk_score} size="lg" />
              <span className="rounded-full border border-[#BFDBFE] bg-[#EFF6FF] px-3 py-1 font-mono text-xs font-semibold text-[#123B70]">
                {t('evidence.scanIdPrefix')} {scan.id}
              </span>
              <span className="rounded-full border border-slate-200 bg-slate-100 px-3 py-1 font-sans text-xs font-semibold text-[#334155] uppercase">
                {scan.primary_module.replace('_', ' ')}
              </span>
            </div>
            <h3 className="font-display text-xl font-bold text-[#123B70]">{scan.threat_category}</h3>
            <p className="font-serif text-sm leading-relaxed text-[#334155]">{scan.summary}</p>
          </div>

          <div className="flex shrink-0 flex-col gap-3 sm:min-w-[240px]">
            <ScoreMeter score={scan.risk_score} confidence={scan.detection_confidence} />
            <a
              href={api.downloadPdfUrl(scan.id, language)}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#123B70] px-4 py-2.5 font-sans text-sm font-semibold text-white transition hover:bg-[#1E40AF]"
            >
              <Download className="h-4 w-4" />
              {t('common.downloadPdf')}
            </a>
          </div>
        </div>

        {locMeta?.note && (
          <div className="mt-3 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 font-sans text-xs text-amber-800">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#D97706]" />
            <span>
              <strong>{t('evidence.translationFallback')}:</strong> {locMeta.note}
            </span>
          </div>
        )}

        {xai.confidence_vs_probability_note && (
          <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] p-3 font-sans text-xs text-[#172B4D]">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#2563EB]" />
            <span>{xai.confidence_vs_probability_note}</span>
          </div>
        )}
      </div>

      {spans.length > 0 && (
        <div className="saas-card rounded-2xl p-5">
          <h4 className="mb-3 flex items-center gap-2 font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
            <Eye className="h-4 w-4 text-[#2563EB]" />
            {t('evidence.triggeredSpans')}
          </h4>
          <div className="space-y-2.5">
            {spans.map((sp: any, idx: number) => (
              <div
                key={idx}
                className={`rounded-xl border p-3.5 ${
                  sp.severity === 'HIGH' || sp.severity === 'CRITICAL'
                    ? 'border-red-200 bg-red-50/70'
                    : 'border-amber-200 bg-amber-50/70'
                }`}
              >
                <p className="font-serif text-sm font-medium text-[#172B4D]">"{sp.text}"</p>
                {sp.reasons?.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {sp.reasons.map((r: string, i: number) => (
                      <span
                        key={i}
                        className="rounded-md border border-amber-200 bg-white px-2 py-0.5 font-sans text-[11px] font-medium text-[#B45309]"
                      >
                        {r}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="saas-card rounded-2xl p-5">
          <h4 className="mb-3 flex items-center gap-2 font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
            <ShieldAlert className="h-4 w-4 text-[#DC2626]" />
            {t('evidence.detectedIndicators')} ({evidenceItems.length})
          </h4>
          {evidenceItems.length === 0 ? (
            <p className="font-serif text-sm text-[#475569]">{t('evidence.noIndicators')}</p>
          ) : (
            <div className="space-y-2.5">
              {evidenceItems.map((item: any, idx: number) => (
                <div key={idx} className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-sans text-sm font-semibold text-[#172B4D]">{item.indicator}</span>
                    <span className="rounded border border-[#BFDBFE] bg-[#EFF6FF] px-2 py-0.5 font-mono text-[10px] font-semibold text-[#123B70] uppercase">
                      {item.source_modality || scan.primary_module} • {item.severity || 'INFO'}
                    </span>
                  </div>
                  <p className="mt-1 font-serif text-xs leading-relaxed text-[#475569]">{item.detail}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="space-y-5">
          <div className="saas-card rounded-2xl p-5">
            <h4 className="mb-3 flex items-center gap-2 font-sans text-xs font-bold uppercase tracking-wider text-[#16A34A]">
              <CheckCircle2 className="h-4 w-4" />
              {t('evidence.recommendations')}
            </h4>
            <ul className="space-y-2">
              {recommendations.map((rec: string, i: number) => (
                <li key={i} className="flex items-start gap-2.5 font-serif text-sm text-[#172B4D]">
                  <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#16A34A]" />
                  <span>{rec}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="saas-card rounded-2xl p-5">
            <h4 className="mb-3 flex items-center gap-2 font-sans text-xs font-bold uppercase tracking-wider text-[#D97706]">
              <HelpCircle className="h-4 w-4" />
              {t('evidence.unverifiedTitle')}
            </h4>
            <div className="space-y-2 font-serif text-xs text-[#334155]">
              {unverified.map((u: string, i: number) => (
                <div key={`uv-${i}`} className="flex items-start gap-2">
                  <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#D97706]" />
                  <span>{u}</span>
                </div>
              ))}
              {limitations.map((lim: string, i: number) => (
                <div key={`lim-${i}`} className="flex items-start gap-2 text-[#64748B]">
                  <FileText className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#94A3B8]" />
                  <span>{lim}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      <ShapPanel explanations={shapExps} />
    </div>
  );
};
