import React from 'react';
import { useTranslation } from 'react-i18next';
import { AlertTriangle, CheckCircle2, ShieldAlert, ShieldCheck } from 'lucide-react';
import { RiskLevel } from '../types';

const STYLES: Record<RiskLevel, { bg: string; border: string; text: string; Icon: React.ElementType }> = {
  CRITICAL: {
    bg: 'bg-red-50',
    border: 'border-red-200',
    text: 'text-[#DC2626]',
    Icon: ShieldAlert,
  },
  HIGH: {
    bg: 'bg-orange-50',
    border: 'border-orange-200',
    text: 'text-orange-700',
    Icon: AlertTriangle,
  },
  MEDIUM: {
    bg: 'bg-amber-50',
    border: 'border-amber-200',
    text: 'text-[#D97706]',
    Icon: AlertTriangle,
  },
  LOW: {
    bg: 'bg-emerald-50',
    border: 'border-emerald-200',
    text: 'text-[#16A34A]',
    Icon: ShieldCheck,
  },
};

export const RiskBadge: React.FC<{ level: string; score?: number; size?: 'sm' | 'md' | 'lg' }> = ({
  level,
  score,
  size = 'md',
}) => {
  const { t } = useTranslation();
  const norm = (level?.toUpperCase() as RiskLevel) || 'LOW';
  const cfg = STYLES[norm] || STYLES.LOW;
  const Icon = cfg.Icon;
  const pad =
    size === 'sm' ? 'px-2.5 py-0.5 text-xs' : size === 'lg' ? 'px-4 py-1.5 text-sm' : 'px-3 py-1 text-xs';

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-sans font-semibold tracking-wide ${cfg.bg} ${cfg.border} ${cfg.text} ${pad}`}
    >
      <Icon className={size === 'lg' ? 'h-4 w-4' : 'h-3.5 w-3.5'} />
      <span>{t(`common.riskLevels.${norm}`, norm)}</span>
      {typeof score === 'number' && <span className="opacity-80">• {score}/100</span>}
    </span>
  );
};

export const ScoreMeter: React.FC<{ score: number; confidence?: number; label?: string }> = ({
  score,
  confidence,
  label,
}) => {
  const { t } = useTranslation();
  const barColor =
    score >= 75
      ? 'bg-[#DC2626]'
      : score >= 50
      ? 'bg-orange-500'
      : score >= 26
      ? 'bg-[#D97706]'
      : 'bg-[#16A34A]';

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between font-sans text-xs font-semibold text-[#172B4D]">
        <span>{label || t('common.riskScore')}</span>
        <span className="font-mono text-sm font-bold text-[#123B70]">{score.toFixed(1)} / 100</span>
      </div>
      <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-200">
        <div
          className={`h-full rounded-full ${barColor} transition-all duration-500`}
          style={{ width: `${Math.min(100, Math.max(2, score))}%` }}
        />
      </div>
      {typeof confidence === 'number' && (
        <div className="flex items-center justify-between font-sans text-[11px] text-[#475569]">
          <span className="flex items-center gap-1">
            <CheckCircle2 className="h-3 w-3 text-[#2563EB]" />
            {t('common.confidence')}
          </span>
          <span className="font-mono font-semibold text-[#123B70]">{confidence.toFixed(1)}%</span>
        </div>
      )}
    </div>
  );
};
