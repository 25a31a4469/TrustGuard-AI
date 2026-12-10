import React from 'react';
import { useTranslation } from 'react-i18next';
import { ArrowRight, CheckCircle2, LucideIcon } from 'lucide-react';
import { FeatureVisual, FeatureVisualKey } from './FeatureVisuals';

interface FeatureHeroBannerProps {
  title: string;
  subtitle: string;
  badge: string;
  visualKind: FeatureVisualKey;
  Icon: LucideIcon;
  workflowSteps?: string[];
  exampleInput?: string;
  exampleOutput?: string;
  onTryExample?: () => void;
  tryExampleLabel?: string;
  rightSlot?: React.ReactNode;
}

export const FeatureHeroBanner: React.FC<FeatureHeroBannerProps> = ({
  title,
  subtitle,
  badge,
  visualKind,
  Icon,
  workflowSteps,
  exampleInput,
  exampleOutput,
  onTryExample,
  tryExampleLabel,
  rightSlot,
}) => {
  const { t } = useTranslation();

  return (
    <div className="space-y-4">
      <div className="saas-card relative overflow-hidden rounded-2xl p-6 sm:p-7">
        <div className="grid grid-cols-1 items-center gap-6 lg:grid-cols-12">
          <div className="space-y-3 lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-[#BFDBFE] bg-[#DBEAFE]/70 px-3.5 py-1 font-sans text-xs font-semibold text-[#123B70]">
              <Icon className="h-3.5 w-3.5 text-[#2563EB]" />
              <span>{badge}</span>
            </div>
            <h1 className="font-display text-2xl font-bold tracking-tight text-[#123B70] sm:text-3xl">
              {title}
            </h1>
            <p className="max-w-2xl font-serif text-sm leading-relaxed text-[#334155]">
              {subtitle}
            </p>
            {(rightSlot || onTryExample) && (
              <div className="flex flex-wrap items-center gap-3 pt-1">
                {onTryExample && tryExampleLabel && (
                  <button
                    type="button"
                    onClick={onTryExample}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-[#123B70] px-4 py-2 font-sans text-xs font-semibold text-white transition hover:bg-[#1E40AF]"
                  >
                    <span>{tryExampleLabel}</span>
                    <ArrowRight className="h-3.5 w-3.5" />
                  </button>
                )}
                {rightSlot}
              </div>
            )}
          </div>
          <div className="lg:col-span-5">
            <div className="overflow-hidden rounded-xl border border-[#DBEAFE] bg-[#EFF6FF] p-2">
              <FeatureVisual kind={visualKind} className="w-full h-44 sm:h-48" />
            </div>
          </div>
        </div>

        {workflowSteps && workflowSteps.length > 0 && (
          <div className="mt-5 grid grid-cols-1 gap-2.5 border-t border-slate-200 pt-4 sm:grid-cols-3">
            {workflowSteps.map((step, idx) => (
              <div
                key={idx}
                className="flex items-center gap-2.5 rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5"
              >
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[#123B70] font-sans text-xs font-bold text-white">
                  {idx + 1}
                </span>
                <span className="font-sans text-xs font-medium text-[#172B4D]">{step}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {(exampleInput || exampleOutput) && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {exampleInput && (
            <div className="saas-card rounded-xl p-4 border-l-4 border-l-[#2563EB]">
              <div className="font-sans text-[11px] font-bold uppercase tracking-wider text-[#2563EB]">
                {t('common.exampleInput')}
              </div>
              <p className="mt-1 font-serif text-xs text-[#334155] leading-relaxed">{exampleInput}</p>
            </div>
          )}
          {exampleOutput && (
            <div className="saas-card rounded-xl p-4 border-l-4 border-l-[#16A34A]">
              <div className="flex items-center gap-1.5 font-sans text-[11px] font-bold uppercase tracking-wider text-[#16A34A]">
                <CheckCircle2 className="h-3.5 w-3.5" />
                {t('common.expectedResult')}
              </div>
              <p className="mt-1 font-serif text-xs text-[#334155] leading-relaxed">{exampleOutput}</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
