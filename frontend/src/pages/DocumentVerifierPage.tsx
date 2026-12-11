import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { AlertTriangle, FileSearch, FileText, Loader2, ShieldAlert, Trash2, UploadCloud } from 'lucide-react';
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
  const [progress, setProgress] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScanResponse | null>(null);

  const handleFileSelect = (f: File | null) => {
    if (!f) return;
    if (!/\.(png|jpg|jpeg|webp|pdf)$/i.test(f.name)) {
      setError('Unsupported document format. Allowed: PNG, JPG, JPEG, WEBP, or PDF.');
      return;
    }
    if (f.size > 25 * 1024 * 1024) {
      setError('File exceeds the 25 MB limit.');
      return;
    }
    setImageFile(f);
    setError(null);
    if (f.name.toLowerCase().endsWith('.pdf')) {
      setImagePreview(null);
    } else {
      const r = new FileReader();
      r.onload = () => setImagePreview(r.result as string);
      r.readAsDataURL(f);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!imageFile) {
      setError(t('docVerifier.errNoFile'));
      return;
    }
    setLoading(true);
    setError(null);
    setProgress(0);
    try {
      const fd = new FormData();
      fd.append('image', imageFile);
      fd.append('doc_type', docType);
      fd.append('language', language);
      const res = await api.scanDocument(fd, setProgress);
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
            <label
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                const f = e.dataTransfer.files?.[0];
                if (f) handleFileSelect(f);
              }}
              className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-[#F8FAFC] p-6 text-center hover:border-[#2563EB]"
            >
              {imagePreview ? (
                <img src={imagePreview} alt="Document preview" className="max-h-56 rounded-lg object-contain mb-3" />
              ) : imageFile?.name.toLowerCase().endsWith('.pdf') ? (
                <div className="mb-3 flex flex-col items-center gap-1 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] px-5 py-4 text-[#123B70]">
                  <FileText className="h-8 w-8 text-[#2563EB]" />
                  <span className="font-mono text-xs font-semibold">PDF Document Ready ({(imageFile.size / 1024).toFixed(1)} KB)</span>
                </div>
              ) : (
                <UploadCloud className="h-10 w-10 text-[#2563EB] mb-2" />
              )}
              <span className="font-sans text-sm font-semibold text-[#123B70]">
                {imageFile ? imageFile.name : t('docVerifier.uploadLabel')}
              </span>
              <span className="mt-1 font-sans text-xs text-[#64748B]">PNG, JPG, JPEG, WEBP, or PDF (Max 25 MB)</span>
              {imageFile && (
                <button
                  type="button"
                  onClick={(e) => {
                    e.preventDefault();
                    setImageFile(null);
                    setImagePreview(null);
                  }}
                  className="mt-2 inline-flex items-center gap-1 rounded-lg bg-red-50 px-2.5 py-1 font-sans text-[11px] font-semibold text-[#DC2626] hover:bg-red-100"
                >
                  <Trash2 className="h-3 w-3" /> Remove
                </button>
              )}
              <input
                type="file"
                accept=".png,.jpg,.jpeg,.webp,.pdf"
                className="hidden"
                onChange={(e) => handleFileSelect(e.target.files?.[0] || null)}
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

        {loading && (
          <div className="space-y-1.5">
            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
              <div className="h-full bg-[#2563EB] transition-all" style={{ width: `${Math.max(20, progress)}%` }} />
            </div>
            <p className="font-sans text-xs text-[#475569]">
              {progress < 100 ? `Uploading (${progress}%)...` : 'Running OCR text extraction & forensic verification...'}
            </p>
          </div>
        )}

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
                {t('docVerifier.ocrTextTitle')} ({docData.ocr.line_count}) • Engine: {docData.ocr.engine || 'OCR'}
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
