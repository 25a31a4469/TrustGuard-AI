import React, { useState } from 'react';
import { CheckCircle2, Globe, Loader2, ShieldAlert, ShieldCheck, Upload } from 'lucide-react';
import { EvidencePanel } from '../components/EvidencePanel';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { VoiceInputButton } from '../components/VoiceInputButton';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';
import { ScanResponse } from '../types';

export const BrandGuardPage: React.FC = () => {
  const { language, refreshAlerts } = useApp();
  const [url, setUrl] = useState('');
  const [brandName, setBrandName] = useState('');
  const [messageText, setMessageText] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [progress, setProgress] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [scan, setScan] = useState<ScanResponse | null>(null);

  const loadSample = () => {
    setUrl('http://onlinesbi-kyc-update.xyz/login/pan');
    setBrandName('SBI');
    setMessageText('Urgent SBI YONO KYC suspended. Login within 1 hour to reactivate.');
    setError('');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim() && !brandName.trim() && !messageText.trim() && !file) {
      setError('Enter a suspect URL, brand name, message, or upload a screenshot.');
      return;
    }
    setLoading(true);
    setError('');
    setProgress(0);
    try {
      const fd = new FormData();
      if (url.trim()) fd.append('url', url.trim());
      if (brandName.trim()) fd.append('brand_name', brandName.trim());
      if (messageText.trim()) fd.append('message_text', messageText.trim());
      if (file) fd.append('image', file);
      fd.append('language', language);
      const res = await api.scanBrandGuard(fd, setProgress);
      setScan(res);
      await refreshAlerts();
    } catch (err: any) {
      setError(err.message || 'Brand impersonation scan failed.');
    } finally {
      setLoading(false);
    }
  };

  const result = scan?.result;

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        title="BrandGuard AI – Brand Impersonation Detector"
        subtitle="Check websites, subdomains, and screenshots for impersonation of Indian banks, UPI portals, government institutions (.gov.in), and IT recruiters using domain registry verification, typosquatting edit-distance, OCR, and SHAP explainability."
        badge="Anti-Spoofing & Domain Registry Guard"
        visualKind="brandGuard"
        Icon={ShieldCheck}
        workflowSteps={[
          'Submit a website URL, brand name claimed, message, or screenshot.',
          'Checks host similarity against official NPCI/Banking/Gov.in domain registries safely.',
          'Displays suspected brand, verified official domain, affiliation check & evidence.',
        ]}
        exampleInput="http://onlinesbi-kyc-update.xyz/login/pan claiming State Bank of India."
        exampleOutput="CRITICAL Spoofing Alert — Official domains are onlinesbi.sbi / sbi.co.in; unaffiliated lookalike detected."
        onTryExample={loadSample}
        tryExampleLabel="Load Brand Spoof Example"
      />

      <form onSubmit={handleSubmit} className="saas-card rounded-2xl p-6 space-y-4">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label className="mb-1 block font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
              Suspect Website URL
            </label>
            <input
              type="text"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://..."
              className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 font-mono text-xs text-[#172B4D]"
            />
          </div>
          <div>
            <label className="mb-1 block font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
              Claimed Brand / Institution
            </label>
            <input
              type="text"
              value={brandName}
              onChange={(e) => setBrandName(e.target.value)}
              placeholder="e.g. SBI, HDFC, Income Tax, Paytm, TCS"
              className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 font-sans text-sm text-[#172B4D]"
            />
          </div>
        </div>

        <div className="space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
              Suspicious Message / Login Prompt
            </label>
            <VoiceInputButton onTranscript={(spoken) => setMessageText((p) => `${p} ${spoken}`.trim())} />
          </div>
          <textarea
            rows={3}
            value={messageText}
            onChange={(e) => setMessageText(e.target.value)}
            placeholder="Paste SMS, email, or webpage text claiming to represent a trusted brand..."
            className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] p-3 font-serif text-sm text-[#172B4D]"
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-[#F8FAFC] p-3.5">
          <div className="flex items-center gap-2">
            <Upload className="h-4 w-4 text-[#2563EB]" />
            <span className="font-sans text-xs text-[#334155]">
              {file ? `Screenshot: ${file.name}` : 'Optional: Upload login page screenshot for OCR inspection'}
            </span>
          </div>
          <label className="cursor-pointer rounded-lg border border-[#BFDBFE] bg-white px-3 py-1.5 font-sans text-xs font-semibold text-[#123B70]">
            Browse Screenshot
            <input
              type="file"
              accept=".png,.jpg,.jpeg,.webp"
              className="hidden"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
          </label>
        </div>

        {loading && (
          <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
            <div className="h-full bg-[#2563EB]" style={{ width: `${Math.max(35, progress)}%` }} />
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 font-sans text-sm text-[#B91C1C]">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl bg-[#123B70] px-5 py-2.5 font-sans text-sm font-semibold text-white hover:bg-[#1E40AF] disabled:opacity-60"
        >
          {loading && <Loader2 className="h-4 w-4 animate-spin" />}
          <span>{loading ? 'Checking Brand Registry...' : 'Verify Brand Authenticity'}</span>
        </button>
      </form>

      {result && (
        <div className="saas-card rounded-2xl p-6 grid grid-cols-1 gap-4 md:grid-cols-3">
          <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4">
            <div className="font-sans text-[11px] font-bold uppercase text-[#64748B]">Suspected Brand</div>
            <div className="mt-1 font-display text-base font-bold text-[#123B70]">{result.suspected_brand}</div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4">
            <div className="font-sans text-[11px] font-bold uppercase text-[#64748B]">Official Domains Registry</div>
            <div className="mt-1 flex items-center gap-1.5 font-mono text-xs font-bold text-[#16A34A]">
              <Globe className="h-3.5 w-3.5" />
              <span>{result.official_domains?.join(', ') || 'Not listed in registry'}</span>
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4">
            <div className="font-sans text-[11px] font-bold uppercase text-[#64748B]">Affiliation Status</div>
            <div className={`mt-1 flex items-center gap-1.5 font-sans text-xs font-bold ${result.affiliation_verified ? 'text-[#16A34A]' : 'text-[#DC2626]'}`}>
              {result.affiliation_verified ? <CheckCircle2 className="h-4 w-4" /> : <ShieldAlert className="h-4 w-4" />}
              <span>{result.affiliation_verified ? 'Matches Official Domain Registry' : 'NOT Verified / Unofficial Host'}</span>
            </div>
          </div>
        </div>
      )}

      {scan && <EvidencePanel scan={scan} />}
    </div>
  );
};
