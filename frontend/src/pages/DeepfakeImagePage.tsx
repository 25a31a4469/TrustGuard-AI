import React, { useState } from 'react';
import { Camera, Eye, Image as ImageIcon, Loader2, ShieldAlert, Upload } from 'lucide-react';
import { CameraCaptureModal } from '../components/CameraCaptureModal';
import { EvidencePanel } from '../components/EvidencePanel';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';
import { ScanResponse } from '../types';

export const DeepfakeImagePage: React.FC = () => {
  const { language, refreshAlerts } = useApp();
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string>('');
  const [cameraOpen, setCameraOpen] = useState(false);
  const [progress, setProgress] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [scan, setScan] = useState<ScanResponse | null>(null);

  const handleSelectFile = (f: File) => {
    setFile(f);
    setPreviewUrl(URL.createObjectURL(f));
    setScan(null);
    setError('');
  };

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError('Upload or capture an image (.png, .jpg, .jpeg, .webp) before running forensic analysis.');
      return;
    }
    setLoading(true);
    setError('');
    setProgress(0);
    try {
      const fd = new FormData();
      fd.append('image', file);
      fd.append('language', language);
      const res = await api.scanDeepfakeImage(fd, setProgress);
      setScan(res);
      await refreshAlerts();
    } catch (err: any) {
      setError(err.message || 'Image forensic scan failed.');
    } finally {
      setLoading(false);
    }
  };

  const result = scan?.result;

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        title="Deepfake Image Detector"
        subtitle="Inspect portraits, viral photos, and suspicious screenshots using OpenCV YuNet face detection, JPEG Error Level Analysis (ELA), 2D-FFT spectral frequency analysis, EXIF/C2PA metadata checks, and SHAP-explained forensic ML."
        badge="Image & Facial Forensics + SHAP"
        visualKind="deepfakeImage"
        Icon={ImageIcon}
        workflowSteps={[
          'Upload an image via drag-and-drop or capture a snapshot with your device camera.',
          'Runs YuNet face detection, 4x4 ELA residuals, 2D-FFT frequency falloff & EXIF checks.',
          'Inspect highlighted regions, SHAP attributions, confidence bounds, and next steps.',
        ]}
        exampleInput="Portrait photo compressed or edited in graphics software with smooth skin patches and missing EXIF."
        exampleOutput="Verdict (e.g. Possible manipulated image / Inconclusive) with localized regions & honest limitations — never relies on metadata alone."
      />

      <form onSubmit={handleAnalyze} className="saas-card rounded-2xl p-6 space-y-5">
        <div
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            const f = e.dataTransfer.files?.[0];
            if (f) handleSelectFile(f);
          }}
          className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-[#93C5FD] bg-[#EFF6FF]/60 p-6 text-center"
        >
          <Upload className="mb-2 h-8 w-8 text-[#2563EB]" />
          <p className="font-sans text-sm font-semibold text-[#123B70]">
            Drag and drop image (.png, .jpg, .jpeg, .webp) or select below
          </p>
          <p className="mt-1 font-serif text-xs text-[#475569]">Max 25 MB. Analyzed safely in memory.</p>
          <div className="mt-4 flex flex-wrap justify-center gap-3">
            <label className="cursor-pointer rounded-xl bg-[#123B70] px-4 py-2 font-sans text-xs font-semibold text-white hover:bg-[#1E40AF]">
              Choose Image
              <input
                type="file"
                accept=".png,.jpg,.jpeg,.webp"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) handleSelectFile(f);
                }}
              />
            </label>
            <button
              type="button"
              onClick={() => setCameraOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#BFDBFE] bg-white px-4 py-2 font-sans text-xs font-semibold text-[#123B70] hover:bg-[#DBEAFE]"
            >
              <Camera className="h-4 w-4 text-[#2563EB]" />
              <span>Use Camera</span>
            </button>
          </div>
          {file && (
            <div className="mt-3 font-mono text-xs text-[#123B70]">
              Selected: {file.name} ({Math.round(file.size / 1024)} KB)
            </div>
          )}
        </div>

        {previewUrl && (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2 items-start">
            <div className="relative overflow-hidden rounded-xl border border-slate-200 bg-slate-50">
              <img src={previewUrl} alt="Uploaded preview" className="w-full max-h-80 object-contain" />
              {result?.faces?.boxes?.map((box: any, i: number) => (
                <div
                  key={`face-${i}`}
                  style={{
                    left: `${box.x_pct}%`,
                    top: `${box.y_pct}%`,
                    width: `${box.w_pct}%`,
                    height: `${box.h_pct}%`,
                  }}
                  className="pointer-events-none absolute border-2 border-[#2563EB] bg-[#2563EB]/10"
                >
                  <span className="bg-[#2563EB] px-1 py-0.5 font-mono text-[10px] text-white">
                    Face {Math.round((box.confidence || 0) * 100)}%
                  </span>
                </div>
              ))}
              {result?.suspicious_regions?.map((reg: any, i: number) => (
                <div
                  key={`reg-${i}`}
                  style={{
                    left: `${reg.x_pct}%`,
                    top: `${reg.y_pct}%`,
                    width: `${reg.w_pct}%`,
                    height: `${reg.h_pct}%`,
                  }}
                  className="pointer-events-none absolute border-2 border-dashed border-[#DC2626] bg-[#DC2626]/10"
                />
              ))}
            </div>

            {result ? (
              <div className="space-y-3 rounded-xl border border-slate-200 bg-[#F8FAFC] p-4">
                <div className="flex items-center gap-2 font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
                  <Eye className="h-4 w-4 text-[#2563EB]" />
                  <span>Forensic Telemetry Summary</span>
                </div>
                <div className="font-display text-lg font-bold text-[#123B70]">{result.verdict}</div>
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="rounded-lg bg-white p-2.5 border border-slate-200">
                    <div className="text-[#64748B]">Dimensions</div>
                    <div className="font-mono font-semibold text-[#172B4D]">{result.dimensions?.width} x {result.dimensions?.height}</div>
                  </div>
                  <div className="rounded-lg bg-white p-2.5 border border-slate-200">
                    <div className="text-[#64748B]">Faces Detected (YuNet)</div>
                    <div className="font-mono font-semibold text-[#172B4D]">{result.faces?.faces_detected ?? 0}</div>
                  </div>
                  <div className="rounded-lg bg-white p-2.5 border border-slate-200">
                    <div className="text-[#64748B]">ELA Hotspot Ratio</div>
                    <div className="font-mono font-semibold text-[#172B4D]">{((result.forensic_features?.ela_hotspot_ratio || 0) * 100).toFixed(2)}%</div>
                  </div>
                  <div className="rounded-lg bg-white p-2.5 border border-slate-200">
                    <div className="text-[#64748B]">2D-FFT High Freq Ratio</div>
                    <div className="font-mono font-semibold text-[#172B4D]">{result.forensic_features?.fft_high_freq_ratio}</div>
                  </div>
                </div>
                {result.metadata?.ai_tags?.length > 0 && (
                  <div className="flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-2.5 font-sans text-xs text-[#B91C1C]">
                    <ShieldAlert className="h-4 w-4 shrink-0" />
                    <span>Metadata tags: {result.metadata.ai_tags.join(', ')}</span>
                  </div>
                )}
              </div>
            ) : (
              <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-5 font-serif text-sm text-[#475569]">
                Image staged cleanly. Click <strong>Run Forensic Image Scan</strong> to inspect face consistency, ELA resampling hotspots, and frequency distribution.
              </div>
            )}
          </div>
        )}

        {loading && (
          <div className="space-y-1.5">
            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
              <div className="h-full bg-[#2563EB] transition-all" style={{ width: `${Math.max(25, progress)}%` }} />
            </div>
            <p className="font-sans text-xs text-[#475569]">Running YuNet face detection, ELA blocks, 2D-FFT &amp; SHAP model...</p>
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
          className="inline-flex items-center gap-2 rounded-xl bg-[#123B70] px-5 py-2.5 font-sans text-sm font-semibold text-white transition hover:bg-[#1E40AF] disabled:opacity-60"
        >
          {loading && <Loader2 className="h-4 w-4 animate-spin" />}
          <span>{loading ? 'Analyzing Image...' : 'Run Forensic Image Scan'}</span>
        </button>
      </form>

      {scan && <EvidencePanel scan={scan} />}

      <CameraCaptureModal
        open={cameraOpen}
        title="Capture Photo for Deepfake Image Forensics"
        onClose={() => setCameraOpen(false)}
        onCapture={handleSelectFile}
      />
    </div>
  );
};
