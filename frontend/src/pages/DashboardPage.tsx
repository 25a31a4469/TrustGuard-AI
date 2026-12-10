import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  AudioWaveform,
  BarChart3,
  Bot,
  CheckCircle2,
  FileSearch,
  GraduationCap,
  HeartPulse,
  History,
  Image as ImageIcon,
  Languages,
  Layers,
  Link2,
  Loader2,
  MapPin,
  Megaphone,
  MessageSquareWarning,
  Newspaper,
  QrCode,
  ScanSearch,
  ShieldAlert,
  ShieldCheck,
  Users,
  Video,
  Zap,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';
import { DashboardStats } from '../types';
import { RiskBadge } from '../components/RiskBadge';

const PIE_COLORS = ['#123B70', '#2563EB', '#D97706', '#DC2626', '#16A34A', '#4F46E5', '#0284C7'];
const SEV_COLORS: Record<string, string> = {
  LOW: '#16A34A',
  MEDIUM: '#D97706',
  HIGH: '#EA580C',
  CRITICAL: '#DC2626',
};

const QUICK_MODULES = [
  { to: '/scanner', key: 'nav.scanner', icon: ScanSearch },
  { to: '/qr-upi', key: 'nav.qrUpi', icon: QrCode },
  { to: '/deepfake-image', key: 'nav.deepfakeImage', icon: ImageIcon },
  { to: '/deepfake-video', key: 'nav.deepfakeVideo', icon: Video },
  { to: '/fact-checker', key: 'nav.factChecker', icon: CheckCircle2 },
  { to: '/student-shield', key: 'nav.studentShield', icon: GraduationCap },
  { to: '/brand-guard', key: 'nav.brandGuard', icon: ShieldCheck },
  { to: '/assistant', key: 'nav.assistant', icon: Bot },
  { to: '/fake-news', key: 'nav.fakeNews', icon: Newspaper },
  { to: '/deepfake-audio', key: 'nav.deepfakeAudio', icon: AudioWaveform },
  { to: '/phishing', key: 'nav.phishing', icon: Link2 },
  { to: '/scam-chat', key: 'nav.scamChat', icon: MessageSquareWarning },
  { to: '/document-verifier', key: 'nav.docVerifier', icon: FileSearch },
  { to: '/community-reports', key: 'nav.communityReports', icon: Megaphone },
  { to: '/threat-map', key: 'nav.threatMap', icon: MapPin },
];

export const DashboardPage: React.FC = () => {
  const { t } = useTranslation();
  const { user, language, refreshAlerts } = useApp();
  const navigate = useNavigate();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [quickInput, setQuickInput] = useState('');
  const [quickLoading, setQuickLoading] = useState(false);
  const [quickError, setQuickError] = useState<string | null>(null);

  const loadStats = async () => {
    try {
      const data = await api.dashboardStats();
      setStats(data);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats();
  }, []);

  const handleQuickScan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!quickInput.trim()) return;
    setQuickLoading(true);
    setQuickError(null);
    try {
      const isUrlOnly = /^https?:\/\/\S+$/i.test(quickInput.trim());
      const fd = new FormData();
      if (isUrlOnly) fd.append('url', quickInput.trim());
      else fd.append('text', quickInput.trim());
      fd.append('language', language);
      const res = await api.scanMultimodal(fd);
      await refreshAlerts();
      await loadStats();
      navigate(`/evidence?scanId=${res.id}`);
    } catch (err: any) {
      setQuickError(err.message || 'Quick scan failed.');
    } finally {
      setQuickLoading(false);
    }
  };

  // Derive real security recommendations from persisted alerts or fallback best practices
  const liveRecommendations =
    stats?.recent_alerts && stats.recent_alerts.length > 0
      ? Array.from(new Set(stats.recent_alerts.map((a) => a.recommended_action).filter(Boolean))).slice(0, 4)
      : [
          t('dashboard.recFallback1'),
          t('dashboard.recFallback2'),
          t('dashboard.recFallback3'),
        ];

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="saas-card rounded-2xl bg-gradient-to-r from-[#123B70] to-[#1E40AF] p-6 text-white shadow-sm">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 font-sans text-xs font-semibold text-[#DBEAFE]">
              <Activity className="h-3.5 w-3.5" />
              <span>{t('dashboard.badge')}</span>
            </div>
            <h1 className="font-display text-2xl font-bold sm:text-3xl">
              {user ? `${t('dashboard.welcome')}, ${user.full_name}` : t('dashboard.welcomeGuest')}
            </h1>
            <p className="max-w-2xl font-serif text-sm text-blue-100">{t('dashboard.subtitle')}</p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link
              to="/scanner"
              className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 font-sans text-xs font-bold text-[#123B70] shadow-sm hover:bg-[#EFF6FF]"
            >
              <ScanSearch className="h-4 w-4" />
              {t('dashboard.openScanner')}
            </Link>
            <Link
              to="/history"
              className="inline-flex items-center gap-2 rounded-xl border border-white/30 bg-white/10 px-4 py-2.5 font-sans text-xs font-semibold text-white hover:bg-white/20"
            >
              <History className="h-4 w-4" />
              {t('dashboard.viewHistory')}
            </Link>
          </div>
        </div>
      </div>

      {/* 4 Database-Derived KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          {
            label: t('dashboard.kpiTotal'),
            value: stats?.total_scans ?? 0,
            icon: ScanSearch,
            accent: 'text-[#123B70] bg-[#DBEAFE] border-[#93C5FD]',
            sub: t('dashboard.kpiTotalSub'),
          },
          {
            label: t('dashboard.kpiSuspicious'),
            value: stats?.suspicious_detected ?? 0,
            icon: AlertTriangle,
            accent: 'text-[#D97706] bg-amber-50 border-amber-200',
            sub: t('dashboard.kpiSuspiciousSub'),
          },
          {
            label: t('dashboard.kpiHighRisk'),
            value: stats?.high_risk_alerts ?? 0,
            icon: ShieldAlert,
            accent: 'text-[#DC2626] bg-red-50 border-red-200',
            sub: `${stats?.unread_alerts ?? 0} ${t('dashboard.kpiHighRiskSub')}`,
          },
          {
            label: t('dashboard.kpiAvg'),
            value: stats ? `${stats.average_risk_score}` : '0',
            icon: ShieldCheck,
            accent: 'text-[#16A34A] bg-emerald-50 border-emerald-200',
            sub: t('dashboard.kpiAvgSub'),
          },
        ].map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="saas-card rounded-2xl p-5">
              <div className="flex items-center justify-between">
                <span className="font-sans text-xs font-semibold text-[#475569]">{card.label}</span>
                <div className={`rounded-xl border p-2 ${card.accent}`}>
                  <Icon className="h-4 w-4" />
                </div>
              </div>
              <div className="mt-3 font-display text-3xl font-bold text-[#123B70]">
                {loading ? '...' : card.value}
              </div>
              <div className="mt-1 font-sans text-[11px] text-[#64748B]">{card.sub}</div>
            </div>
          );
        })}
      </div>

      {/* Quick Scan */}
      <div className="saas-card rounded-2xl p-5">
        <div className="mb-3 flex items-center gap-2 font-serif text-sm font-bold text-[#123B70]">
          <Zap className="h-4 w-4 text-[#2563EB]" />
          {t('dashboard.quickTitle')}
        </div>
        <form onSubmit={handleQuickScan} className="flex flex-col gap-3 sm:flex-row">
          <input
            type="text"
            value={quickInput}
            onChange={(e) => setQuickInput(e.target.value)}
            placeholder={t('dashboard.quickPh')}
            className="flex-1 rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm text-[#172B4D] placeholder-slate-400 focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
          />
          <button
            type="submit"
            disabled={quickLoading || !quickInput.trim()}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#123B70] to-[#2563EB] px-6 py-3 font-sans text-sm font-bold text-white transition hover:brightness-110 disabled:opacity-50"
          >
            {quickLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <ScanSearch className="h-4 w-4" />}
            {t('dashboard.analyzeNow')}
          </button>
        </form>
        {quickError && <p className="mt-2 font-sans text-xs text-[#DC2626]">{quickError}</p>}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <div className="saas-card rounded-2xl p-5">
          <h3 className="mb-4 font-serif text-sm font-bold text-[#123B70]">{t('dashboard.chartTrends')}</h3>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={stats?.detection_trends || []}>
                <defs>
                  <linearGradient id="tgBlue" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#2563EB" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#2563EB" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fill: '#475569', fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fill: '#475569', fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#CBD5E1', color: '#172B4D', fontSize: 12 }} />
                <Area type="monotone" dataKey="total" name={t('dashboard.chartTotal')} stroke="#123B70" fill="url(#tgBlue)" />
                <Area type="monotone" dataKey="flagged" name={t('dashboard.chartFlagged')} stroke="#DC2626" fillOpacity={0.15} fill="#DC2626" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="saas-card rounded-2xl p-5">
          <h3 className="mb-4 font-serif text-sm font-bold text-[#123B70]">{t('dashboard.chartSeverity')}</h3>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={(stats?.severity_distribution || []).map((item) => ({
                  ...item,
                  label: t(`common.riskLevels.${item.severity}`, item.severity),
                }))}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="label" tick={{ fill: '#475569', fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fill: '#475569', fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#CBD5E1', color: '#172B4D', fontSize: 12 }} />
                <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                  {(stats?.severity_distribution || []).map((entry) => (
                    <Cell key={entry.severity} fill={SEV_COLORS[entry.severity] || '#2563EB'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="saas-card rounded-2xl p-5">
          <h3 className="mb-4 font-serif text-sm font-bold text-[#123B70]">{t('dashboard.chartCategories')}</h3>
          {!stats || stats.category_distribution.length === 0 ? (
            <div className="flex h-56 items-center justify-center text-center font-serif text-xs text-[#64748B]">
              {t('dashboard.noCategories')}
            </div>
          ) : (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={stats.category_distribution}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={45}
                    outerRadius={78}
                    paddingAngle={3}
                  >
                    {stats.category_distribution.map((_, idx) => (
                      <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#CBD5E1', color: '#172B4D', fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Quick Access to All Detection Modules */}
      <div className="saas-card rounded-2xl p-5 space-y-3">
        <h3 className="font-serif text-sm font-bold text-[#123B70]">{t('dashboard.quickAccessTitle')}</h3>
        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-5">
          {QUICK_MODULES.map((m) => {
            const Icon = m.icon;
            return (
              <Link
                key={m.to}
                to={m.to}
                className="flex items-center gap-2.5 rounded-xl border border-slate-200 bg-[#F8FAFC] p-3 font-sans text-xs font-semibold text-[#123B70] transition hover:border-[#2563EB] hover:bg-[#EFF6FF]"
              >
                <Icon className="h-4 w-4 shrink-0 text-[#2563EB]" />
                <span className="truncate">{t(m.key)}</span>
              </Link>
            );
          })}
        </div>
      </div>

      {/* Recent Scans, Alerts & Security Recommendations */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <div className="saas-card rounded-2xl p-5">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="font-serif text-sm font-bold text-[#123B70]">{t('dashboard.recentScans')}</h3>
            <Link to="/history" className="font-sans text-xs font-semibold text-[#2563EB] hover:underline">
              {t('dashboard.seeAll')}
            </Link>
          </div>
          {!stats || stats.recent_scans.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 p-6 text-center font-serif text-xs text-[#64748B]">
              {t('dashboard.noScans')}
            </div>
          ) : (
            <div className="space-y-2.5">
              {stats.recent_scans.map((s) => (
                <Link
                  key={s.id}
                  to={`/evidence?scanId=${s.id}`}
                  className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 bg-[#F8FAFC] p-3 transition hover:border-[#2563EB]"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-[11px] font-semibold text-[#2563EB]">{s.id}</span>
                      <span className="font-sans text-[10px] uppercase text-[#64748B]">{s.primary_module}</span>
                    </div>
                    <p className="mt-0.5 truncate font-sans text-xs font-semibold text-[#172B4D]">{s.threat_category}</p>
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5">
                    <RiskBadge level={s.risk_level} score={s.risk_score} size="sm" />
                    <ArrowUpRight className="h-4 w-4 text-[#64748B]" />
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>

        <div className="saas-card rounded-2xl p-5">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="font-serif text-sm font-bold text-[#123B70]">{t('dashboard.recentAlerts')}</h3>
            <span className="font-sans text-[11px] text-[#64748B]">{t('dashboard.autoGenerated')}</span>
          </div>
          {!stats || stats.recent_alerts.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 p-6 text-center font-serif text-xs text-[#64748B]">
              {t('dashboard.noAlerts')}
            </div>
          ) : (
            <div className="space-y-2.5">
              {stats.recent_alerts.slice(0, 5).map((a) => (
                <div
                  key={a.id}
                  onClick={() => a.scan_id && navigate(`/evidence?scanId=${a.scan_id}`)}
                  className="cursor-pointer rounded-xl border border-slate-200 bg-[#F8FAFC] p-3 transition hover:border-amber-400"
                >
                  <div className="flex items-center justify-between gap-2">
                    <RiskBadge level={a.severity} score={a.risk_score} size="sm" />
                    <span className="font-sans text-[10px] text-[#64748B]">
                      {new Date(a.created_at).toLocaleDateString()}
                    </span>
                  </div>
                  <p className="mt-1.5 font-sans text-xs font-semibold text-[#172B4D]">{a.threat_type}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="saas-card rounded-2xl p-5">
          <h3 className="mb-4 flex items-center gap-2 font-serif text-sm font-bold text-[#123B70]">
            <ShieldCheck className="h-4 w-4 text-[#16A34A]" />
            {t('dashboard.secRecsTitle')}
          </h3>
          <ul className="space-y-3">
            {liveRecommendations.map((rec, idx) => (
              <li
                key={idx}
                className="flex items-start gap-2.5 rounded-xl border border-[#DBEAFE] bg-[#EFF6FF]/60 p-3 font-serif text-xs leading-relaxed text-[#172B4D]"
              >
                <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#123B70] font-sans text-[10px] font-bold text-white">
                  {idx + 1}
                </span>
                <span>{rec}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
};
