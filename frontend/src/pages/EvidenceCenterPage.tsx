import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Layers, Loader2, Search } from 'lucide-react';
import { api } from '../services/api';
import { ScanResponse } from '../types';
import { EvidencePanel } from '../components/EvidencePanel';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { RiskBadge } from '../components/RiskBadge';

export const EvidenceCenterPage: React.FC = () => {
  const { t } = useTranslation();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialId = searchParams.get('scanId') || '';

  const [recentScans, setRecentScans] = useState<any[]>([]);
  const [selectedScan, setSelectedScan] = useState<ScanResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [lookupId, setLookupId] = useState(initialId);
  const [error, setError] = useState<string | null>(null);

  const loadScanById = async (id: string) => {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const detail = await api.getScan(id);
      setSelectedScan(detail);
      setLookupId(detail.id);
    } catch (err: any) {
      setError(err.message || 'Scan not found.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    api
      .listScans({ sort: 'newest' })
      .then((res) => {
        setRecentScans(res.scans);
        if (initialId) {
          loadScanById(initialId);
        } else if (res.scans.length > 0) {
          loadScanById(res.scans[0].id);
        } else {
          setLoading(false);
        }
      })
      .catch(() => setLoading(false));
  }, [initialId]);

  const handleSelect = (id: string) => {
    setSearchParams({ scanId: id });
    loadScanById(id);
  };

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        badge={t('evidence.badge')}
        title={t('evidence.title')}
        subtitle={t('evidence.subtitle')}
        visualKind="evidence"
        Icon={Layers}
        workflowSteps={[t('evidence.wf1'), t('evidence.wf2'), t('evidence.wf3')]}
      />

      <div className="saas-card rounded-2xl p-5 space-y-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
            {t('evidence.selectScan')}
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSelect(lookupId.trim());
            }}
            className="flex gap-2"
          >
            <input
              type="text"
              value={lookupId}
              onChange={(e) => setLookupId(e.target.value)}
              placeholder={t('evidence.enterIdPh')}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 font-mono text-xs text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
            />
            <button
              type="submit"
              className="inline-flex items-center gap-1 rounded-xl bg-[#123B70] px-3.5 py-2 font-sans text-xs font-semibold text-white hover:bg-[#1E40AF]"
            >
              <Search className="h-3.5 w-3.5" />
              {t('evidence.loadBtn')}
            </button>
          </form>
        </div>

        {recentScans.length > 0 && (
          <div className="flex gap-2 overflow-x-auto pb-1">
            {recentScans.slice(0, 8).map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => handleSelect(s.id)}
                className={`shrink-0 rounded-xl border px-3 py-2 text-left transition ${
                  selectedScan?.id === s.id
                    ? 'border-[#2563EB] bg-[#DBEAFE]'
                    : 'border-slate-200 bg-[#F8FAFC] hover:border-[#93C5FD]'
                }`}
              >
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[11px] font-semibold text-[#123B70]">{s.id}</span>
                  <RiskBadge level={s.risk_level} size="sm" />
                </div>
                <div className="mt-1 max-w-[200px] truncate font-sans text-[11px] text-[#475569]">
                  {s.threat_category}
                </div>
              </button>
            ))}
          </div>
        )}
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-14 font-sans text-sm text-[#64748B]">
          <Loader2 className="mr-2 h-5 w-5 animate-spin text-[#2563EB]" />
          {t('evidence.loading')}
        </div>
      ) : error ? (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 font-sans text-xs text-[#DC2626]">{error}</div>
      ) : selectedScan ? (
        <EvidencePanel scan={selectedScan} />
      ) : (
        <div className="saas-card rounded-2xl p-10 text-center font-serif text-sm text-[#64748B]">{t('evidence.empty')}</div>
      )}
    </div>
  );
};
