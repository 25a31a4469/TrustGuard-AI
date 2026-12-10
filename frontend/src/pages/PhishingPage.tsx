import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Globe, Link2, Loader2, Lock, ShieldAlert } from 'lucide-react';
import { api } from '../services/api';
import { useApp } from '../context/AppContext';
import { ScanResponse } from '../types';
import { EvidencePanel } from '../components/EvidencePanel';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';

export const PhishingPage: React.FC = () => {
  const { t } = useTranslation();
  const { language, refreshAlerts } = useApp();
  const [url, setUrl] = useState('');
  const [checkNetwork, setCheckNetwork] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScanResponse | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.scanPhishing(url.trim(), checkNetwork, language);
      setResult(res);
      await refreshAlerts();
    } catch (err: any) {
      setError(err.message || 'Phishing scan failed.');
    } finally {
      setLoading(false);
    }
  };

  const urlData = result?.result;
  const dinfo = urlData?.domain_info;

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        badge={t('phishing.badge')}
        title={t('phishing.title')}
        subtitle={t('phishing.subtitle')}
        visualKind="phishing"
        Icon={Link2}
        workflowSteps={[t('phishing.wf1'), t('phishing.wf2'), t('phishing.wf3')]}
        exampleInput={t('phishing.exInput')}
        exampleOutput={t('phishing.exOutput')}
        onTryExample={() => setUrl('http://sbi-kyc-update.xyz/netbanking/verify-otp')}
        tryExampleLabel={t('phishing.loadSample')}
      />

      <form onSubmit={handleSubmit} className="saas-card rounded-2xl p-6 space-y-4">
        <div className="flex flex-col gap-3 sm:flex-row">
          <input
            type="text"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder={t('phishing.inputPh')}
            className="flex-1 rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm text-[#172B4D] placeholder-slate-400 focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
          />
          <button
            type="submit"
            disabled={loading || !url.trim()}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#123B70] to-[#2563EB] px-6 py-3 font-sans text-sm font-bold text-white hover:brightness-110 disabled:opacity-50"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldAlert className="h-4 w-4" />}
            {t('phishing.btnRun')}
          </button>
        </div>

        <label className="inline-flex items-center gap-2 font-sans text-xs text-[#334155]">
          <input
            type="checkbox"
            checked={checkNetwork}
            onChange={(e) => setCheckNetwork(e.target.checked)}
            className="rounded border-slate-300 text-[#2563EB]"
          />
          <span>{t('phishing.tlsCheck')}</span>
        </label>

        {error && <div className="rounded-xl border border-red-200 bg-red-50 p-3 font-sans text-xs text-[#DC2626]">{error}</div>}
      </form>

      {result && urlData && (
        <div className="space-y-5">
          <div className="saas-card rounded-2xl p-5">
            <h3 className="mb-4 flex items-center gap-2 font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
              <Globe className="h-4 w-4 text-[#2563EB]" />
              {t('phishing.telemetryTitle')}
            </h3>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {[
                [t('phishing.regDomain'), dinfo?.registered_domain],
                [t('phishing.protoTld'), `${dinfo?.scheme?.toUpperCase()} • .${dinfo?.tld}`],
                [t('phishing.resolvedIp'), dinfo?.resolved_ip || t('phishing.unresolved')],
                [
                  t('phishing.tlsCert'),
                  dinfo?.tls_valid === true
                    ? `Valid (${dinfo?.tls_issuer || 'Verified'})`
                    : dinfo?.tls_valid === false
                    ? 'Invalid / Untrusted'
                    : t('phishing.unresolved'),
                ],
              ].map(([k, v]) => (
                <div key={k} className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3.5">
                  <div className="font-sans text-[11px] font-medium text-[#64748B] flex items-center gap-1">
                    <Lock className="h-3 w-3 text-[#2563EB]" />
                    {k}
                  </div>
                  <div className="mt-1 font-mono text-xs font-semibold text-[#123B70] break-all">{v}</div>
                </div>
              ))}
            </div>
            {dinfo?.network_note && <p className="mt-3 font-sans text-xs text-[#64748B]">{dinfo.network_note}</p>}
          </div>

          <EvidencePanel scan={result} />
        </div>
      )}
    </div>
  );
};
