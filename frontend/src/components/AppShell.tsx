import React, { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Activity,
  AudioWaveform,
  BarChart3,
  Bell,
  Bot,
  CheckCheck,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  FileSearch,
  Globe,
  GraduationCap,
  HeartPulse,
  History,
  Home,
  Image as ImageIcon,
  Languages,
  Layers,
  Link2,
  LogIn,
  LogOut,
  MapPin,
  Megaphone,
  Menu,
  MessageSquareWarning,
  Newspaper,
  QrCode,
  ScanSearch,
  Settings,
  Shield,
  ShieldCheck,
  UserPlus,
  Users,
  Video,
  X,
} from 'lucide-react';
import { LANGUAGE_META, useApp } from '../context/AppContext';
import { api } from '../services/api';
import { SupportedLanguage } from '../types';
import { RiskBadge } from './RiskBadge';

interface NavItem {
  to: string;
  labelKey: string;
  fallbackLabel?: string;
  icon: React.ElementType;
  sectionKey?: string;
}

const NAV_ITEMS: NavItem[] = [
  // CORE DETECTION
  { to: '/', labelKey: 'nav.overview', icon: Home, sectionKey: 'nav.secCore' },
  { to: '/dashboard', labelKey: 'nav.dashboard', icon: Activity },
  { to: '/scanner', labelKey: 'nav.scanner', icon: ScanSearch },
  { to: '/fake-news', labelKey: 'nav.fakeNews', icon: Newspaper },
  { to: '/fact-checker', labelKey: 'nav.factChecker', fallbackLabel: 'AI Fact Checker', icon: CheckCircle2 },
  { to: '/deepfake-audio', labelKey: 'nav.deepfakeAudio', icon: AudioWaveform },
  { to: '/deepfake-image', labelKey: 'nav.deepfakeImage', fallbackLabel: 'Deepfake Image', icon: ImageIcon },
  { to: '/deepfake-video', labelKey: 'nav.deepfakeVideo', fallbackLabel: 'Deepfake Video', icon: Video },
  { to: '/phishing', labelKey: 'nav.phishing', icon: Link2 },
  { to: '/qr-upi', labelKey: 'nav.qrUpi', fallbackLabel: 'QR & UPI Scanner', icon: QrCode },
  { to: '/scam-chat', labelKey: 'nav.scamChat', icon: MessageSquareWarning },
  { to: '/document-verifier', labelKey: 'nav.docVerifier', icon: FileSearch },

  // INTELLIGENCE CENTER
  { to: '/brand-guard', labelKey: 'nav.brandGuard', fallbackLabel: 'BrandGuard AI', icon: ShieldCheck, sectionKey: 'nav.secIntelCenter' },
  { to: '/student-shield', labelKey: 'nav.studentShield', fallbackLabel: 'StudentShield AI', icon: GraduationCap },
  { to: '/assistant', labelKey: 'nav.assistant', fallbackLabel: 'TrustGuard Assistant', icon: Bot },
  { to: '/evidence', labelKey: 'nav.evidence', icon: Layers },

  // COMMUNITY & SAFETY
  { to: '/family-safety', labelKey: 'nav.familySafety', icon: Users, sectionKey: 'nav.secCommunity' },
  { to: '/community-reports', labelKey: 'nav.communityReports', fallbackLabel: 'Community Reports', icon: Megaphone },
  { to: '/threat-map', labelKey: 'nav.threatMap', icon: MapPin },
  { to: '/regional-ai', labelKey: 'nav.regionalAi', icon: Languages },

  // SYSTEM MANAGEMENT
  { to: '/history', labelKey: 'nav.history', icon: History, sectionKey: 'nav.secSystem' },
  { to: '/model-evaluation', labelKey: 'nav.modelEval', fallbackLabel: 'Model Evaluation', icon: BarChart3 },
  { to: '/system-health', labelKey: 'nav.systemHealth', fallbackLabel: 'API Health Monitor', icon: HeartPulse },
  { to: '/settings', labelKey: 'nav.settings', icon: Settings },
];

export const AppShell: React.FC = () => {
  const { t } = useTranslation();
  const { user, logout, language, setLanguage, alerts, unreadAlerts, refreshAlerts } = useApp();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [alertsOpen, setAlertsOpen] = useState(false);
  const [backendStatus, setBackendStatus] = useState<'checking' | 'online' | 'offline'>('checking');
  const navigate = useNavigate();

  const checkBackend = () => {
    setBackendStatus('checking');
    api
      .health()
      .then(() => setBackendStatus('online'))
      .catch(() => setBackendStatus('offline'));
  };

  useEffect(() => {
    checkBackend();
  }, []);

  const handleMarkAllRead = async () => {
    try {
      await api.markAllAlertsRead();
      await refreshAlerts();
    } catch {
      // ignore
    }
  };

  const handleAlertClick = async (alertId: string, scanId: string | null) => {
    try {
      await api.markAlertRead(alertId);
      await refreshAlerts();
    } catch {
      // ignore
    }
    setAlertsOpen(false);
    if (scanId) navigate(`/evidence?scanId=${scanId}`);
  };

  return (
    <div className="royal-subtle-bg min-h-screen bg-[#F8FAFC] text-[#172B4D] flex">
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-[#123B70]/35 backdrop-blur-xs lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Modern Collapsible Royal Blue + White Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 flex flex-col border-r border-slate-200 bg-white shadow-sm transition-all duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        } ${collapsed ? 'w-72 lg:w-20' : 'w-72'}`}
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-4 py-4">
          <Link
            to="/"
            className="flex items-center gap-3 min-w-0"
            onClick={() => setSidebarOpen(false)}
          >
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#123B70] to-[#2563EB] shadow-sm">
              <Shield className="h-5 w-5 text-white" strokeWidth={2.3} />
            </div>
            {!collapsed && (
              <div className="min-w-0">
                <div className="font-display text-sm font-extrabold tracking-wide text-[#123B70] truncate">
                  {t('common.appName')}
                </div>
                <div className="font-sans text-[10px] font-medium text-[#475569] truncate">
                  {t('nav.subtitle')}
                </div>
              </div>
            )}
          </Link>

          <button
            onClick={() => setCollapsed((c) => !c)}
            className="hidden lg:flex rounded-lg border border-slate-200 p-1.5 text-[#475569] hover:bg-[#EFF6FF] hover:text-[#123B70]"
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-label="Toggle sidebar"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>

          <button
            onClick={() => setSidebarOpen(false)}
            className="rounded-lg p-1.5 text-[#475569] hover:bg-slate-100 lg:hidden"
            aria-label={t('common.close')}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <React.Fragment key={item.to}>
                {item.sectionKey && !collapsed && (
                  <div className="px-3 pt-4 pb-1.5 font-sans text-[10px] font-bold uppercase tracking-widest text-[#64748B]">
                    {t(item.sectionKey)}
                  </div>
                )}
                <NavLink
                  to={item.to}
                  end={item.to === '/'}
                  title={collapsed ? t(item.labelKey) : undefined}
                  onClick={() => setSidebarOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-xl px-3 py-2.5 font-sans text-sm font-medium transition ${
                      collapsed ? 'justify-center' : ''
                    } ${
                      isActive
                        ? 'bg-[#DBEAFE] text-[#123B70] border border-[#93C5FD] font-semibold shadow-xs'
                        : 'text-[#334155] hover:bg-[#EFF6FF] hover:text-[#123B70] border border-transparent'
                    }`
                  }
                >
                  {({ isActive }) => (
                    <>
                      <Icon className={`h-4 w-4 shrink-0 ${isActive ? 'text-[#2563EB]' : 'text-[#64748B]'}`} />
                      {!collapsed && <span className="truncate">{t(item.labelKey, { defaultValue: item.fallbackLabel || item.labelKey })}</span>}
                    </>
                  )}
                </NavLink>
              </React.Fragment>
            );
          })}
        </nav>

        <div className="border-t border-slate-200 p-3.5">
          {user ? (
            <div className={`flex items-center ${collapsed ? 'justify-center' : 'justify-between'} gap-2 rounded-xl bg-[#F8FAFC] p-2.5 border border-slate-200`}>
              {!collapsed && (
                <div className="min-w-0">
                  <p className="truncate font-sans text-xs font-semibold text-[#123B70]">{user.full_name}</p>
                  <p className="truncate font-sans text-[11px] text-[#64748B]">{user.email}</p>
                </div>
              )}
              <button
                onClick={logout}
                title={t('common.signOut')}
                className="rounded-lg p-1.5 text-[#64748B] hover:bg-red-50 hover:text-[#DC2626]"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <div className="space-y-2">
              <Link
                to="/login"
                onClick={() => setSidebarOpen(false)}
                title={t('common.signIn')}
                className="flex items-center justify-center gap-2 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] px-3 py-2 font-sans text-xs font-semibold text-[#123B70] hover:bg-[#DBEAFE]"
              >
                <LogIn className="h-4 w-4 shrink-0" />
                {!collapsed && <span>{t('common.signIn')}</span>}
              </Link>
              {!collapsed && (
                <Link
                  to="/register"
                  onClick={() => setSidebarOpen(false)}
                  className="flex items-center justify-center gap-2 rounded-xl bg-[#123B70] px-3 py-2 font-sans text-xs font-semibold text-white hover:bg-[#1E40AF]"
                >
                  <UserPlus className="h-4 w-4 shrink-0" />
                  <span>{t('auth.tabRegister')}</span>
                </Link>
              )}
            </div>
          )}
        </div>
      </aside>

      {/* Main Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between gap-3 border-b border-slate-200 bg-white/95 px-4 py-3 backdrop-blur-md sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-xl border border-slate-200 bg-white p-2 text-[#123B70] hover:bg-[#EFF6FF] lg:hidden"
              aria-label="Menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 font-serif text-xs text-[#475569]">
              <ShieldCheck className="h-4 w-4 text-[#16A34A]" />
              <span>{t('common.tagline')}</span>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {/* Live Backend Connectivity Pill */}
            <button
              type="button"
              onClick={checkBackend}
              title="Click to re-check backend API connection"
              className={`hidden md:inline-flex items-center gap-1.5 rounded-xl border px-2.5 py-1.5 font-sans text-[11px] font-semibold transition ${
                backendStatus === 'online'
                  ? 'border-green-200 bg-green-50 text-[#16A34A]'
                  : backendStatus === 'offline'
                  ? 'border-red-200 bg-red-50 text-[#DC2626]'
                  : 'border-amber-200 bg-amber-50 text-[#D97706]'
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  backendStatus === 'online'
                    ? 'bg-[#16A34A]'
                    : backendStatus === 'offline'
                    ? 'bg-[#DC2626]'
                    : 'bg-[#D97706] animate-pulse'
                }`}
              />
              <span>
                {backendStatus === 'online'
                  ? 'API Connected'
                  : backendStatus === 'offline'
                  ? 'Backend Unreachable (Retry)'
                  : 'Waking Backend...'}
              </span>
            </button>

            {/* Native-Script Language Selector */}
            <div className="flex items-center gap-1.5 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] px-3 py-1.5 transition hover:border-[#2563EB]">
              <Globe className="h-3.5 w-3.5 text-[#2563EB] shrink-0" />
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value as SupportedLanguage)}
                aria-label="Language"
                className="bg-transparent font-sans text-xs font-semibold text-[#123B70] focus:outline-none cursor-pointer"
              >
                {Object.entries(LANGUAGE_META).map(([code, meta]) => (
                  <option key={code} value={code} className="bg-white text-[#172B4D]">
                    {meta.native}
                  </option>
                ))}
              </select>
            </div>

            <button
              onClick={() => navigate('/scanner')}
              className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-[#123B70] to-[#2563EB] px-3.5 py-2 font-sans text-xs font-semibold text-white shadow-sm transition hover:brightness-110"
            >
              <ScanSearch className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">{t('common.quickScan')}</span>
            </button>

            <div className="relative">
              <button
                onClick={() => setAlertsOpen((v) => !v)}
                className="relative rounded-xl border border-slate-200 bg-white p-2 text-[#334155] hover:border-[#93C5FD] hover:text-[#123B70]"
                aria-label={t('nav.alertsTitle')}
              >
                <Bell className="h-4 w-4" />
                {unreadAlerts > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-[#DC2626] px-1 font-sans text-[10px] font-bold text-white">
                    {unreadAlerts > 9 ? '9+' : unreadAlerts}
                  </span>
                )}
              </button>

              {alertsOpen && (
                <div className="absolute right-0 mt-2 w-80 sm:w-96 rounded-2xl border border-slate-200 bg-white p-4 shadow-xl z-50">
                  <div className="mb-3 flex items-center justify-between">
                    <span className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
                      {t('nav.alertsTitle')} ({unreadAlerts} {t('nav.unread')})
                    </span>
                    <button
                      onClick={handleMarkAllRead}
                      className="inline-flex items-center gap-1 font-sans text-[11px] font-medium text-[#2563EB] hover:underline"
                    >
                      <CheckCheck className="h-3.5 w-3.5" />
                      {t('nav.markAllRead')}
                    </button>
                  </div>
                  <div className="max-h-72 space-y-2 overflow-y-auto pr-1">
                    {alerts.length === 0 ? (
                      <p className="py-6 text-center font-serif text-xs text-[#64748B]">{t('nav.noAlerts')}</p>
                    ) : (
                      alerts.slice(0, 8).map((a) => (
                        <button
                          key={a.id}
                          onClick={() => handleAlertClick(a.id, a.scan_id)}
                          className={`w-full rounded-xl border p-2.5 text-left transition hover:border-[#2563EB] ${
                            a.is_read
                              ? 'border-slate-200 bg-slate-50 opacity-75'
                              : 'border-[#BFDBFE] bg-[#EFF6FF]/60'
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <RiskBadge level={a.severity} score={a.risk_score} size="sm" />
                            <span className="font-sans text-[10px] text-[#64748B]">
                              {new Date(a.created_at).toLocaleDateString()}
                            </span>
                          </div>
                          <p className="mt-1.5 font-sans text-xs font-semibold text-[#172B4D] line-clamp-1">
                            {a.threat_type}
                          </p>
                          <p className="mt-0.5 font-serif text-[11px] text-[#475569] line-clamp-2">{a.explanation}</p>
                        </button>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            <button
              onClick={() => navigate(user ? '/settings' : '/login')}
              className="hidden md:flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-1.5 font-sans text-xs font-semibold text-[#123B70] hover:border-[#93C5FD]"
            >
              <span className="h-2 w-2 rounded-full bg-[#16A34A]" />
              <span>{user ? user.full_name.split(' ')[0] : t('common.signIn')}</span>
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
