import React from 'react';
import { BarChart3, Info } from 'lucide-react';
import { ShapExplanation } from '../types';

export const ShapPanel: React.FC<{ explanations?: ShapExplanation[] }> = ({ explanations = [] }) => {
  if (!explanations || explanations.length === 0) {
    return null;
  }

  return (
    <div className="saas-card rounded-2xl p-5 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <BarChart3 className="h-4 w-4 text-[#2563EB]" />
          <h4 className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
            SHAP Feature Impact Attribution ({explanations.length})
          </h4>
        </div>
        <span className="rounded-full border border-[#BFDBFE] bg-[#EFF6FF] px-3 py-0.5 font-mono text-[11px] font-semibold text-[#123B70]">
          Real Shapley Values
        </span>
      </div>

      {explanations.map((exp, idx) => (
        <div key={idx} className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="font-lora text-sm font-bold text-[#123B70]">{exp.model_name}</div>
              {exp.explainer_type && (
                <div className="font-mono text-[11px] text-[#475569]">
                  {exp.explainer_type} • Predicted Risk Probability: {exp.predicted_risk_probability ?? 'N/A'}%
                </div>
              )}
            </div>
          </div>

          {!exp.shap_supported ? (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 font-sans text-xs text-amber-800">
              {exp.note || 'SHAP is not supported for this rule-based/deterministic component.'}
            </div>
          ) : !exp.top_features || exp.top_features.length === 0 ? (
            <div className="rounded-lg border border-slate-200 bg-white p-3 font-sans text-xs text-[#475569]">
              {exp.explanation_note || 'No matching model features contributed to this sample.'}
            </div>
          ) : (
            <div className="space-y-2">
              {exp.top_features.map((f, fIdx) => {
                const isUp = f.direction === 'increases_risk';
                const barW = Math.max(8, Math.min(100, f.impact_pct || 10));
                return (
                  <div key={fIdx} className="grid grid-cols-12 items-center gap-2 text-xs">
                    <div className="col-span-5 truncate font-mono text-[11px] text-[#172B4D]" title={`${f.feature} = ${f.value}`}>
                      {f.feature} <span className="text-[#64748B]">({f.value})</span>
                    </div>
                    <div className="col-span-5 h-2.5 overflow-hidden rounded-full bg-slate-200">
                      <div
                        className={`h-full rounded-full ${isUp ? 'bg-[#DC2626]' : 'bg-[#16A34A]'}`}
                        style={{ width: `${barW}%` }}
                      />
                    </div>
                    <div className={`col-span-2 text-right font-mono text-[11px] font-semibold ${isUp ? 'text-[#DC2626]' : 'text-[#16A34A]'}`}>
                      {f.shap_value > 0 ? `+${f.shap_value}` : f.shap_value}
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {exp.explanation_note && exp.top_features && exp.top_features.length > 0 && (
            <div className="flex items-start gap-2 pt-1 font-sans text-[11px] text-[#475569]">
              <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#2563EB]" />
              <span>{exp.explanation_note} (Note: SHAP explains how the ML model weighted inputs, separate from real-world fact verification.)</span>
            </div>
          )}
        </div>
      ))}
    </div>
  );
};
