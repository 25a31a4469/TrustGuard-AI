import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { AlertTriangle, FileSearch, Loader2, ShieldAlert, UploadCloud } from 'lucide-react';
import { api } from '../services/api';
import { useApp } from '../context/AppContext';
import { ScanResponse } from '../types';
import { EvidencePanel } from '../components/EvidencePanel';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';

export const DocumentVerifierPage: React.FC = () => {
  const { t } = useTranslation();
  const { language, refreshAlerts } = useApp();
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [docType, setDocType] = useState('auto');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScanResponse | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!imageFile) {
      setError(t('docVerifier.errNoFile'));
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append('image', imageFile);
      fd.append('doc_type', docType);
      fd.append('language', language);
      const res = await api.scanDocument(fd);
      setResult(res);
      await refreshAlerts();
    } catch (err: any) {
      setError(err.message || 'Document forensic check failed.');
    } finally {
      setLoading(false);
    }
  };

  const docData = result?.result;

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        badge={t('docVerifier.badge')}
        title={t('docVerifier.title')}
        subtitle={t('docVerifier.subtitle')}
        visualKind="documentVerifier"
        Icon={FileSearch}
        workflowSteps={[t('docVerifier.wf1'), t('docVerifier.wf2'), t('docVerifier.wf3')]}
        exampleInput={t('docVerifier.exInput')}
        exampleOutput={t('docVerifier.exOutput')}
      />

      <form onSubmit={handleSubmit} className="saas-card rounded-2xl p-6 space-y-5">
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-[#F8FAFC] p-6 text-center hover:border-[#2563EB]">
              {imagePreview ? (
                <img src={imagePreview} alt="Document preview" className="max-h-56 rounded-lg object-contain mb-3" />
              ) : (
                <UploadCloud className="h-10 w-10 text-[#2563EB] mb-2" />
              )}
              <span className="font-sans text-sm font-semibold text-[#123B70]">
                {imageFile ? imageFile.name : t('docVerifier.uploadLabel')}
              </span>
              <span className="mt-1 font-sans text-xs text-[#64748B]">{t('docVerifier.uploadSub')}</span>
              <input
                type="file"
                accept=".png,.jpg,.jpeg,.webp"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0] || null;
                  setImageFile(f);
                  if (f) {
                    const r = new FileReader();
                    r.onload = () => setImagePreview(r.result as string);
                    r.readAsDataURL(f);
                  }
                }}
              />
            </label>
          </div>

          <div className="flex flex-col justify-between space-y-4 lg:col-span-5">
            <div>
              <label className="mb-1.5 block font-sans text-xs font-semibold text-[#172B4D]">{t('docVerifier.catLabel')}</label>
              <select
                value={docType}
                onChange={(e) => setDocType(e.target.value)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
              >
                <option value="auto">{t('docVerifier.catAuto')}</option>
                <option value="payment">{t('docVerifier.catPayment')}</option>
                <option value="official">{t('docVerifier.catOfficial')}</option>
              </select>
            </div>

            <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 font-sans text-xs text-amber-900 space-y-1.5">
              <div className="flex items-center gap-1.5 font-bold text-[#D97706]">
                <AlertTriangle className="h-4 w-4" />
                {t('docVerifier.safeguardTitle')}
              </div>
              <p className="font-serif leading-relaxed">{t('docVerifier.safeguardDesc')}</p>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#123B70] to-[#2563EB] px-6 py-3 font-sans text-sm font-bold text-white hover:brightness-110 disabled:opacity-50"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldAlert className="h-4 w-4" />}
              {loading ? t('docVerifier.btnRunning') : t('docVerifier.btnRun')}
            </button>
          </div>
        </div>

        {error && <div className="rounded-xl border border-red-200 bg-red-50 p-3 font-sans text-xs text-[#DC2626]">{error}</div>}
      </form>

      {result && docData && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
            <div className="saas-card rounded-2xl p-5 space-y-2">
              <h3 className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">{t('docVerifier.metaTitle')}</h3>
              <div className="font-sans text-xs text-[#334155] space-y-1.5">
                <div>{t('docVerifier.format')}: <strong className="text-[#123B70]">{docData.metadata?.format || '—'}</strong></div>
                <div>
                  {t('docVerifier.dimensions')}:{' '}
                  <strong className="text-[#123B70]">
                    {docData.metadata?.size?.width} × {docData.metadata?.size?.height}
                  </strong>
                </div>
                <div>{t('docVerifier.exifCount')}: <strong className="text-[#123B70]">{docData.metadata?.exif_fields_count ?? 0}</strong></div>
                <div>
                  {t('docVerifier.editSoftware')}:{' '}
                  <strong className={docData.metadata?.editing_tool_detected ? 'text-[#DC2626]' : 'text-[#16A34A]'}>
                    {docData.metadata?.software_tags?.length ? docData.metadata.software_tags.join(', ') : t('docVerifier.noneDetected')}
                  </strong>
                </div>
              </div>
            </div>

            <div className="saas-card rounded-2xl p-5 space-y-2">
              <h3 className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">{t('docVerifier.elaTitle')}</h3>
              <div className="font-sans text-xs text-[#334155] space-y-1.5">
                <div>{t('docVerifier.elaMean')}: <strong className="font-mono text-[#123B70]">{docData.forensics_ela?.ela_mean}</strong></div>
                <div>{t('docVerifier.elaHotspot')}: <strong className="font-mono text-[#123B70]">{docData.forensics_ela?.ela_hotspot_ratio}%</strong></div>
                <div>{t('docVerifier.sharpCv')}: <strong className="font-mono text-[#123B70]">{docData.forensics_ela?.sharpness_cv}</strong></div>
                <div>
                  {t('docVerifier.anomZones')}:{' '}
                  <strong className="text-[#D97706]">{docData.forensics_ela?.anomalous_regions?.length ?? 0}</strong>
                </div>
              </div>
            </div>

            <div className="saas-card rounded-2xl p-5 space-y-2">
              <h3 className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">{t('docVerifier.ocrTitle')}</h3>
              <div className="font-sans text-xs text-[#334155] space-y-1.5">
                <div>{t('docVerifier.amounts')}: <strong className="text-[#123B70]">{docData.extracted_fields?.detected_amounts?.join(', ') || '—'}</strong></div>
                <div>{t('docVerifier.upiIds')}: <strong className="text-[#123B70]">{docData.extracted_fields?.upi_ids?.join(', ') || '—'}</strong></div>
                <div>{t('docVerifier.utrs')}: <strong className="text-[#123B70]">{docData.extracted_fields?.utr_numbers?.join(', ') || '—'}</strong></div>
                <div>{t('docVerifier.timestamps')}: <strong className="text-[#123B70]">{docData.extracted_fields?.timestamps?.join(', ') || '—'}</strong></div>
              </div>
            </div>
          </div>

          {docData.ocr?.text && (
            <div className="saas-card rounded-2xl p-5">
              <div className="font-sans text-xs font-bold uppercase tracking-wider text-[#475569] mb-2">
                {t('docVerifier.ocrTextTitle')} ({docData.ocr.line_count})
              </div>
              <pre className="whitespace-pre-wrap rounded-xl border border-slate-200 bg-[#F8FAFC] p-3.5 font-mono text-xs text-[#172B4D]">
                {docData.ocr.text}
              </pre>
            </div>
          )}

          <EvidencePanel scan={result} />
        </div>
      )}
    </div>
  );
};
