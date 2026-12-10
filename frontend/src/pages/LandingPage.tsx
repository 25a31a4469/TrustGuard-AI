import React from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  AudioWaveform,
  CheckCircle2,
  Eye,
  FileSearch,
  Globe,
  Languages,
  Layers,
  Link2,
  Lock,
  MapPin,
  MessageSquareWarning,
  Newspaper,
  ScanSearch,
  Shield,
  ShieldCheck,
  Users,
} from 'lucide-react';
import { LANGUAGE_META, useApp } from '../context/AppContext';
import { SupportedLanguage } from '../types';
import { FeatureVisual, FeatureVisualKey } from '../components/FeatureVisuals';

const CAPABILITIES: { key: string; to: string; visual: FeatureVisualKey; icon: React.ElementType }[] = [
  { key: 'crossModal', to: '/scanner', visual: 'multimodal', icon: ScanSearch },
  { key: 'fakeNews', to: '/fake-news', visual: 'fakeNews', icon: Newspaper },
  { key: 'deepfakeAudio', to: '/deepfake-audio', visual: 'deepfakeAudio', icon: AudioWaveform },
  { key: 'phishing', to: '/phishing', visual: 'phishing', icon: Link2 },
  { key: 'scamChat', to: '/scam-chat', visual: 'scamChat', icon: MessageSquareWarning },
  { key: 'docVerifier', to: '/document-verifier', visual: 'documentVerifier', icon: FileSearch },
  { key: 'regionalAi', to: '/regional-ai', visual: 'regionalAi', icon: Languages },
  { key: 'evidence', to: '/evidence', visual: 'evidence', icon: Layers },
  { key: 'familySafety', to: '/family-safety', visual: 'familySafety', icon: Users },
  { key: 'threatMap', to: '/threat-map', visual: 'threatMap', icon: MapPin },
];

export const LandingPage: React.FC = () => {
  const { t } = useTranslation();
  const { user, language, setLanguage } = useApp();

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#172B4D]">
      {/* Top SaaS Navigation */}
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
          <Link to="/" className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-[#123B70] to-[#2563EB] shadow-sm">
              <Shield className="h-5 w-5 text-white" strokeWidth={2.3} />
            </div>
            <div>
              <div className="font-display text-base font-extrabold text-[#123B70]">{t('common.appName')}</div>
              <div className="font-sans text-[10px] font-medium text-[#64748B]">{t('common.tagline')}</div>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-6 font-sans text-xs font-semibold text-[#334155]">
            <a href="#about" className="hover:text-[#2563EB] transition">{t('landing.navAbout')}</a>
            <a href="#how-it-works" className="hover:text-[#2563EB] transition">{t('landing.navHow')}</a>
            <a href="#features" className="hover:text-[#2563EB] transition">{t('landing.navFeatures')}</a>
            <a href="#languages" className="hover:text-[#2563EB] transition">{t('landing.navLanguages')}</a>
            <Link to="/threat-map" className="hover:text-[#2563EB] transition">{t('nav.threatMap')}</Link>
          </nav>

          <div className="flex items-center gap-2.5">
            <div className="flex items-center gap-1.5 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] px-2.5 py-1.5">
              <Globe className="h-3.5 w-3.5 text-[#2563EB]" />
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value as SupportedLanguage)}
                aria-label="Language"
                className="bg-transparent font-sans text-xs font-semibold text-[#123B70] focus:outline-none cursor-pointer"
              >
                {Object.entries(LANGUAGE_META).map(([code, meta]) => (
                  <option key={code} value={code}>
                    {meta.native}
                  </option>
                ))}
              </select>
            </div>

            {user ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#123B70] px-4 py-2 font-sans text-xs font-semibold text-white hover:bg-[#1E40AF]"
              >
                {t('landing.ctaDashboard')}
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="hidden sm:inline-flex items-center rounded-xl border border-slate-300 bg-white px-3.5 py-2 font-sans text-xs font-semibold text-[#123B70] hover:border-[#2563EB]"
                >
                  {t('common.signIn')}
                </Link>
                <Link
                  to="/register"
                  className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-[#123B70] to-[#2563EB] px-4 py-2 font-sans text-xs font-semibold text-white shadow-sm hover:brightness-110"
                >
                  {t('landing.getStarted')}
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-16 px-4 py-10 sm:px-6 lg:px-8">
        {/* Hero Section */}
        <motion.section
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="saas-card overflow-hidden rounded-3xl p-7 sm:p-11 bg-white"
        >
          <div className="grid grid-cols-1 items-center gap-10 lg:grid-cols-12">
            <div className="space-y-6 lg:col-span-7">
              <div className="inline-flex items-center gap-2 rounded-full border border-[#BFDBFE] bg-[#DBEAFE]/70 px-4 py-1.5 font-sans text-xs font-bold text-[#123B70]">
                <ShieldCheck className="h-4 w-4 text-[#2563EB]" />
                <span>{t('landing.heroBadge')}</span>
              </div>

              <h1 className="font-display text-3xl font-bold tracking-tight text-[#123B70] sm:text-5xl sm:leading-[1.15]">
                {t('landing.heroHeading')}
              </h1>

              <p className="max-w-2xl font-serif text-base leading-relaxed text-[#334155]">
                {t('landing.heroDesc')}
              </p>

              <div className="flex flex-wrap gap-3 pt-1">
                <Link
                  to={user ? '/dashboard' : '/register'}
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#123B70] to-[#2563EB] px-6 py-3 font-sans text-sm font-bold text-white shadow-md transition hover:brightness-110"
                >
                  <span>{t('landing.getStarted')}</span>
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <a
                  href="#features"
                  className="inline-flex items-center gap-2 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] px-5 py-3 font-sans text-sm font-semibold text-[#123B70] transition hover:bg-[#DBEAFE]"
                >
                  {t('landing.exploreFeatures')}
                </a>
                <Link
                  to="/scanner"
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-3 font-sans text-sm font-semibold text-[#172B4D] transition hover:border-[#2563EB]"
                >
                  {t('landing.ctaScanner')}
                </Link>
              </div>

              <div className="grid grid-cols-2 gap-3 pt-2 sm:grid-cols-4">
                {[
                  [t('landing.stat1Title'), t('landing.stat1Sub')],
                  [t('landing.stat2Title'), t('landing.stat2Sub')],
                  [t('landing.stat3Title'), t('landing.stat3Sub')],
                  [t('landing.stat4Title'), t('landing.stat4Sub')],
                ].map(([k, v]) => (
                  <div key={k} className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3">
                    <div className="font-sans text-xs font-bold text-[#123B70]">{k}</div>
                    <div className="mt-0.5 font-sans text-[11px] text-[#64748B]">{v}</div>
                  </div>
                ))}
              </div>
            </div>

            <div className="lg:col-span-5">
              <div className="rounded-2xl border border-[#BFDBFE] bg-[#EFF6FF] p-4 shadow-sm space-y-3">
                <FeatureVisual kind="multimodal" className="w-full h-56 sm:h-64" />
                <div className="rounded-xl border border-[#BFDBFE] bg-white p-3.5">
                  <div className="flex items-center justify-between font-sans text-xs font-bold text-[#123B70]">
                    <span>{t('landing.pipelineTitle')}</span>
                    <span className="rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 text-[10px] text-[#16A34A]">
                      {t('common.active')}
                    </span>
                  </div>
                  <p className="mt-1 font-serif text-xs text-[#475569]">{t('landing.pipelineDesc')}</p>
                </div>
              </div>
            </div>
          </div>
        </motion.section>

        {/* About TrustGuard AI */}
        <section id="about" className="grid grid-cols-1 gap-6 lg:grid-cols-12 items-center">
          <div className="saas-card rounded-2xl p-7 lg:col-span-7 space-y-3">
            <div className="font-sans text-xs font-bold uppercase tracking-wider text-[#2563EB]">
              {t('landing.aboutBadge')}
            </div>
            <h2 className="font-display text-2xl font-bold text-[#123B70] sm:text-3xl">
              {t('landing.aboutTitle')}
            </h2>
            <p className="font-serif text-sm leading-relaxed text-[#334155]">
              {t('landing.aboutDesc')}
            </p>
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:col-span-5">
            {[
              { icon: Eye, title: t('landing.why1Title'), desc: t('landing.why1Desc') },
              { icon: Lock, title: t('landing.why2Title'), desc: t('landing.why2Desc') },
              { icon: Layers, title: t('landing.why3Title'), desc: t('landing.why3Desc') },
              { icon: Users, title: t('landing.why4Title'), desc: t('landing.why4Desc') },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <div key={item.title} className="saas-card rounded-xl p-4">
                  <Icon className="h-5 w-5 text-[#2563EB] mb-2" />
                  <h3 className="font-serif text-sm font-bold text-[#123B70]">{item.title}</h3>
                  <p className="mt-1 font-sans text-xs text-[#475569] leading-relaxed">{item.desc}</p>
                </div>
              );
            })}
          </div>
        </section>

        {/* How It Works */}
        <section id="how-it-works" className="space-y-5">
          <div className="text-center max-w-2xl mx-auto space-y-2">
            <div className="font-sans text-xs font-bold uppercase tracking-wider text-[#2563EB]">
              {t('landing.howBadge')}
            </div>
            <h2 className="font-display text-2xl font-bold text-[#123B70] sm:text-3xl">
              {t('landing.howTitle')}
            </h2>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[1, 2, 3, 4].map((step) => (
              <div key={step} className="saas-card rounded-2xl p-5 space-y-2.5">
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-[#123B70] font-sans text-xs font-bold text-white">
                  {step}
                </div>
                <h3 className="font-serif text-base font-bold text-[#123B70]">
                  {t(`landing.howStep${step}Title`)}
                </h3>
                <p className="font-serif text-xs leading-relaxed text-[#475569]">
                  {t(`landing.howStep${step}Desc`)}
                </p>
              </div>
            ))}
          </div>
        </section>

        {/* Core AI Capabilities */}
        <section id="features" className="space-y-6">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h2 className="font-display text-2xl font-bold text-[#123B70] sm:text-3xl">
                {t('landing.modulesTitle')}
              </h2>
              <p className="mt-1 font-serif text-sm text-[#475569]">{t('landing.modulesSub')}</p>
            </div>
            <Link to="/dashboard" className="font-sans text-xs font-bold text-[#2563EB] hover:underline">
              {t('landing.openDashboardLink')}
            </Link>
          </div>

          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {CAPABILITIES.map((card) => {
              const Icon = card.icon;
              const title = t(`landing.cards.${card.key}.title`);
              const desc = t(`landing.cards.${card.key}.desc`);
              return (
                <Link
                  key={card.key}
                  to={card.to}
                  className="saas-card saas-card-hover group flex flex-col overflow-hidden rounded-2xl p-4"
                >
                  <div className="overflow-hidden rounded-xl border border-[#DBEAFE] bg-[#EFF6FF] p-1.5">
                    <FeatureVisual kind={card.visual} className="w-full h-36" />
                  </div>
                  <div className="mt-4 flex flex-1 flex-col justify-between">
                    <div>
                      <div className="flex items-center gap-2">
                        <Icon className="h-4 w-4 text-[#2563EB]" />
                        <h3 className="font-serif text-base font-bold text-[#123B70] group-hover:text-[#2563EB] transition">
                          {title}
                        </h3>
                      </div>
                      <p className="mt-1.5 font-serif text-xs leading-relaxed text-[#475569]">{desc}</p>
                    </div>
                    <div className="mt-4 inline-flex items-center gap-1 font-sans text-xs font-bold text-[#2563EB]">
                      {t('landing.openModule')}
                      <ArrowRight className="h-3.5 w-3.5 transition group-hover:translate-x-1" />
                    </div>
                  </div>
                </Link>
              );
            })}
          </div>
        </section>

        {/* Supported Languages + Cyber Safety Benefits */}
        <section id="languages" className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="saas-card rounded-2xl p-7 lg:col-span-6 space-y-4">
            <div className="font-sans text-xs font-bold uppercase tracking-wider text-[#2563EB]">
              {t('landing.langBadge')}
            </div>
            <h2 className="font-display text-2xl font-bold text-[#123B70]">{t('landing.langTitle')}</h2>
            <p className="font-serif text-sm text-[#475569]">{t('landing.langDesc')}</p>
            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 pt-1">
              {Object.entries(LANGUAGE_META).map(([code, meta]) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => setLanguage(code as SupportedLanguage)}
                  className={`rounded-xl border px-3 py-2.5 text-left transition ${
                    language === code
                      ? 'border-[#2563EB] bg-[#DBEAFE] text-[#123B70]'
                      : 'border-slate-200 bg-[#F8FAFC] text-[#334155] hover:border-[#93C5FD]'
                  }`}
                >
                  <div className="font-serif text-sm font-bold">{meta.native}</div>
                  <div className="font-sans text-[11px] text-[#64748B]">{meta.name}</div>
                </button>
              ))}
            </div>
          </div>

          <div className="saas-card rounded-2xl p-7 lg:col-span-6 space-y-4">
            <div className="font-sans text-xs font-bold uppercase tracking-wider text-[#16A34A]">
              {t('landing.benefitsBadge')}
            </div>
            <h2 className="font-display text-2xl font-bold text-[#123B70]">{t('landing.benefitsTitle')}</h2>
            <ul className="space-y-3 pt-1">
              {[1, 2, 3, 4].map((idx) => (
                <li key={idx} className="flex items-start gap-2.5 font-serif text-sm text-[#334155]">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#16A34A]" />
                  <span>{t(`landing.benefit${idx}`)}</span>
                </li>
              ))}
            </ul>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="mt-16 bg-[#123B70] text-white">
        <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 gap-8 md:grid-cols-3">
            <div className="space-y-2">
              <div className="flex items-center gap-2.5">
                <Shield className="h-5 w-5 text-[#DBEAFE]" />
                <span className="font-display text-lg font-bold">{t('common.appName')}</span>
              </div>
              <p className="font-serif text-xs text-blue-100 leading-relaxed">{t('common.tagline')}</p>
            </div>
            <div className="space-y-2 font-sans text-xs">
              <div className="font-bold uppercase tracking-wider text-[#DBEAFE]">{t('landing.footerLinks')}</div>
              <div className="grid grid-cols-2 gap-1.5 text-blue-100">
                <Link to="/dashboard" className="hover:underline">{t('nav.dashboard')}</Link>
                <Link to="/scanner" className="hover:underline">{t('nav.scanner')}</Link>
                <Link to="/threat-map" className="hover:underline">{t('nav.threatMap')}</Link>
                <Link to="/family-safety" className="hover:underline">{t('nav.familySafety')}</Link>
                <Link to="/login" className="hover:underline">{t('common.signIn')}</Link>
                <Link to="/register" className="hover:underline">{t('auth.tabRegister')}</Link>
              </div>
            </div>
            <div className="space-y-2 font-sans text-xs text-blue-100">
              <div className="font-bold uppercase tracking-wider text-[#DBEAFE]">{t('familySafety.helpline')}</div>
              <p className="font-serif leading-relaxed">{t('landing.footerSafetyNote')}</p>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
};
