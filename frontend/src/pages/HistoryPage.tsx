import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Download, Eye, History, Loader2, Search, Trash2 } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';
import { RiskBadge } from '../components/RiskBadge';

export const HistoryPage: React.FC = () => {
  const { t } = useTranslation();
  const { language } = useApp();
  const [scans, setScans] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [q, setQ] = useState('');
  const [riskFilter, setRiskFilter] = useState('ALL');
  const [moduleFilter, setModuleFilter] = useState('ALL');
  const [sort, setSort] = useState('newest');

  const fetchScans = async () => {
    setLoading(true);
    try {
      const res = await api.listScans({ q, risk_level: riskFilter, module: moduleFilter, sort });
      setScans(res.scans);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchScans();
  }, [riskFilter, moduleFilter, sort]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    fetchScans();
  };

  const handleDelete = async (id: string) => {
    try {
      await api.deleteScan(id);
      setScans((prev) => prev.filter((s) => s.id !== id));
    } catch {
      // ignore
    }
  };

  return (
    <div className="space-y-6">
      <div className="saas-card rounded-2xl p-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="inline-flex items-center gap-2 font-sans text-xs font-bold uppercase tracking-wider text-[#2563EB]">
            <History className="h-4 w-4" />
            {t('history.badge')}
          </div>
          <h1 className="mt-1 font-display text-2xl font-bold text-[#123B70]">{t('history.title')}</h1>
          <p className="font-serif text-xs text-[#475569]">{t('history.subtitle')}</p>
        </div>
        <div className="rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] px-4 py-2.5 font-sans text-xs text-[#123B70]">
          {t('history.showing')} <strong className="font-bold">{scans.length}</strong> {t('history.records')}
        </div>
      </div>

      <div className="saas-card rounded-2xl p-4 flex flex-wrap items-center gap-3">
        <form onSubmit={handleSearch} className="flex flex-1 min-w-[220px] gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-[#64748B]" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder={t('history.searchPh')}
              className="w-full rounded-xl border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
            />
          </div>
          <button
            type="submit"
            className="rounded-xl bg-[#123B70] px-4 py-2 font-sans text-xs font-semibold text-white hover:bg-[#1E40AF]"
          >
            {t('common.search')}
          </button>
        </form>

        <select
          value={riskFilter}
          onChange={(e) => setRiskFilter(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-[#172B4D]"
        >
          <option value="ALL">{t('history.allRisks')}</option>
          <option value="CRITICAL">{t('common.riskLevels.CRITICAL')}</option>
          <option value="HIGH">{t('common.riskLevels.HIGH')}</option>
          <option value="MEDIUM">{t('common.riskLevels.MEDIUM')}</option>
          <option value="LOW">{t('common.riskLevels.LOW')}</option>
        </select>

        <select
          value={moduleFilter}
          onChange={(e) => setModuleFilter(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-[#172B4D]"
        >
          <option value="ALL">{t('history.allModules')}</option>
          <option value="multimodal">{t('history.modMultimodal')}</option>
          <option value="fake_news">{t('history.modFakeNews')}</option>
          <option value="deepfake_audio">{t('history.modAudio')}</option>
          <option value="phishing">{t('history.modPhishing')}</option>
          <option value="scam_chat">{t('history.modChat')}</option>
          <option value="document_verifier">{t('history.modDoc')}</option>
          <option value="regional_ai">{t('history.modRegional')}</option>
        </select>

        <select
          value={sort}
          onChange={(e) => setSort(e.target.value)}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-[#172B4D]"
        >
          <option value="newest">{t('history.sortNewest')}</option>
          <option value="oldest">{t('history.sortOldest')}</option>
          <option value="highest_risk">{t('history.sortRisk')}</option>
        </select>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-12 font-sans text-sm text-[#64748B]">
          <Loader2 className="mr-2 h-5 w-5 animate-spin text-[#2563EB]" /> {t('common.loading')}
        </div>
      ) : scans.length === 0 ? (
        <div className="saas-card rounded-2xl p-10 text-center font-serif text-sm text-[#64748B]">{t('history.empty')}</div>
      ) : (
        <div className="space-y-3">
          {scans.map((s) => (
            <div
              key={s.id}
              className="saas-card rounded-2xl p-4 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between"
            >
              <div className="space-y-1.5 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs font-bold text-[#2563EB]">{s.id}</span>
                  <RiskBadge level={s.risk_level} score={s.risk_score} size="sm" />
                  <span className="rounded border border-slate-200 bg-[#F8FAFC] px-2 py-0.5 font-sans text-[10px] font-semibold uppercase text-[#475569]">
                    {s.primary_module}
                  </span>
                  <span className="font-sans text-[11px] text-[#64748B]">{new Date(s.created_at).toLocaleString()}</span>
                </div>
                <h3 className="font-serif text-sm font-bold text-[#123B70]">{s.threat_category}</h3>
                <p className="font-serif text-xs text-[#475569] line-clamp-1">{s.input_preview || s.summary}</p>
              </div>

              <div className="flex shrink-0 flex-wrap items-center gap-2">
                <Link
                  to={`/evidence?scanId=${s.id}`}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] px-3 py-2 font-sans text-xs font-semibold text-[#123B70] hover:bg-[#DBEAFE]"
                >
                  <Eye className="h-3.5 w-3.5 text-[#2563EB]" />
                  {t('common.evidence')}
                </Link>
                <a
                  href={api.downloadPdfUrl(s.id, language)}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#123B70] px-3 py-2 font-sans text-xs font-semibold text-white hover:bg-[#1E40AF]"
                >
                  <Download className="h-3.5 w-3.5" />
                  {t('common.pdf')}
                </a>
                <button
                  type="button"
                  onClick={() => handleDelete(s.id)}
                  className="rounded-xl border border-slate-200 bg-white p-2 text-[#64748B] hover:border-red-300 hover:text-[#DC2626]"
                  title={t('common.delete')}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
