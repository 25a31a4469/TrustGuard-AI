import React, { useState } from 'react';
import { AlertOctagon, Camera, Loader2, QrCode, ShieldCheck, Upload } from 'lucide-react';
import { CameraCaptureModal } from '../components/CameraCaptureModal';
import { EvidencePanel } from '../components/EvidencePanel';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';
import { ScanResponse } from '../types';

export const QrUpiScannerPage: React.FC = () => {
  const { language, refreshAlerts } = useApp();
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [payloadText, setPayloadText] = useState('');
  const [cameraOpen, setCameraOpen] = useState(false);
  const [progress, setProgress] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [scan, setScan] = useState<ScanResponse | null>(null);

  const handleSelectImage = (f: File) => {
    setImageFile(f);
    setPreviewUrl(URL.createObjectURL(f));
    setScan(null);
    setError('');
  };

  const handleLoadSample = () => {
    setImageFile(null);
    setPreviewUrl('');
    setPayloadText('upi://pay?pa=olxrefund-verify@ybl&pn=SBI%20KYC%20Desk&am=9999&tn=Receive%20cashback%20refund%20immediately');
    setError('');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!imageFile && !payloadText.trim()) {
      setError('Upload or capture a QR code image, or paste a upi://pay URI / payment URL.');
      return;
    }
    setLoading(true);
    setError('');
    setProgress(0);
    try {
      const fd = new FormData();
      if (imageFile) fd.append('image', imageFile);
      if (payloadText.trim()) fd.append('payload_text', payloadText.trim());
      fd.append('language', language);
      const res = await api.scanQrUpi(fd, setProgress);
      setScan(res);
      await refreshAlerts();
    } catch (err: any) {
      setError(err.message || 'QR / UPI scan failed.');
    } finally {
      setLoading(false);
    }
  };

  const result = scan?.result;
  const upi = result?.upi_details;

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        title="QR & UPI Security Scanner"
        subtitle="Decode QR screenshots or live camera frames locally with OpenCV QRCodeDetector, extract hidden payment URLs or upi://pay parameters, detect cashback/refund scams and fake bank handles — without ever initiating payments or opening links."
        badge="Quishing & UPI Fraud Defense"
        visualKind="qrUpi"
        Icon={QrCode}
        workflowSteps={[
          'Upload a QR image, capture with camera, or paste any upi://pay link.',
          'OpenCV decodes the QR silently; TrustGuard audits VPA, amount, notes & embedded URLs.',
          'Review destination details safely before touching any payment app.',
        ]}
        exampleInput="upi://pay?pa=olxrefund-verify@ybl&pn=SBI%20KYC%20Desk&am=9999&tn=Receive%20cashback%20refund"
        exampleOutput="CRITICAL Alert: QR codes debit money — flags refund/cashback lure & unverified institutional payee."
        onTryExample={handleLoadSample}
        tryExampleLabel="Load Fraudulent UPI URI Example"
      />

      <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 flex items-start gap-3">
        <AlertOctagon className="mt-0.5 h-5 w-5 shrink-0 text-[#D97706]" />
        <div className="font-sans text-xs text-amber-900 leading-relaxed">
          <strong>Safety Guarantee:</strong> TrustGuard AI operates strictly in read-only forensic mode. Decoded URLs are never opened in your browser, and UPI payment intents are never initiated. Remember: you NEVER need to scan a QR code or enter a UPI PIN to receive money.
        </div>
      </div>

      <form onSubmit={handleSubmit} className="saas-card rounded-2xl p-6 space-y-5">
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-[#93C5FD] bg-[#EFF6FF]/60 p-5 text-center">
            <Upload className="mb-2 h-7 w-7 text-[#2563EB]" />
            <p className="font-sans text-sm font-semibold text-[#123B70]">Upload or Capture QR Code Image</p>
            <div className="mt-3 flex flex-wrap justify-center gap-2.5">
              <label className="cursor-pointer rounded-xl bg-[#123B70] px-4 py-2 font-sans text-xs font-semibold text-white hover:bg-[#1E40AF]">
                Choose QR Image
                <input
                  type="file"
                  accept=".png,.jpg,.jpeg,.webp"
                  className="hidden"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) handleSelectImage(f);
                  }}
                />
              </label>
              <button
                type="button"
                onClick={() => setCameraOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[#BFDBFE] bg-white px-4 py-2 font-sans text-xs font-semibold text-[#123B70] hover:bg-[#DBEAFE]"
              >
                <Camera className="h-4 w-4 text-[#2563EB]" />
                <span>Scan with Camera</span>
              </button>
            </div>
            {previewUrl && (
              <img src={previewUrl} alt="QR preview" className="mt-3 h-36 rounded-lg border border-slate-200 object-contain bg-white p-1" />
            )}
          </div>

          <div className="space-y-2">
            <label className="block font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
              Or Paste UPI Payment URI / Payment URL
            </label>
            <textarea
              rows={6}
              value={payloadText}
              onChange={(e) => setPayloadText(e.target.value)}
              placeholder="upi://pay?pa=merchant@okaxis&pn=... OR https://..."
              className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] p-3 font-mono text-xs text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
            />
            <p className="font-sans text-[11px] text-[#64748B]">
              Supports upi://pay links, short payment links, and QR text payloads.
            </p>
          </div>
        </div>

        {loading && (
          <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
            <div className="h-full bg-[#2563EB]" style={{ width: `${Math.max(30, progress)}%` }} />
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
          <span>{loading ? 'Decoding & Auditing...' : 'Decode & Scan QR / UPI Safety'}</span>
        </button>
      </form>

      {result && (
        <div className="saas-card rounded-2xl p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="flex items-center gap-2 font-display text-lg font-bold text-[#123B70]">
              <ShieldCheck className="h-5 w-5 text-[#2563EB]" />
              <span>Decoded Payload Inspection</span>
            </h3>
            <span className="rounded-full bg-[#EFF6FF] px-3 py-1 font-mono text-xs font-semibold text-[#123B70]">
              {result.decoded_info?.method}
            </span>
          </div>

          <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3 font-mono text-xs break-all text-[#172B4D]">
            {result.raw_payload}
          </div>

          {upi && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
              <div className="rounded-xl border border-slate-200 bg-white p-3">
                <div className="text-[#64748B]">Payee VPA (`pa`)</div>
                <div className="mt-1 font-mono font-bold text-[#123B70]">{upi.payee_vpa || 'Missing'}</div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-3">
                <div className="text-[#64748B]">Payee Name (`pn`)</div>
                <div className="mt-1 font-sans font-bold text-[#123B70]">{upi.payee_name || 'Unspecified'}</div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-3">
                <div className="text-[#64748B]">Amount (`am`)</div>
                <div className="mt-1 font-mono font-bold text-[#DC2626]">{upi.amount ? `${upi.currency} ${upi.amount}` : 'Open / User-entered'}</div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-3">
                <div className="text-[#64748B]">Note (`tn`)</div>
                <div className="mt-1 font-sans font-semibold text-[#172B4D]">{upi.transaction_note || 'None'}</div>
              </div>
            </div>
          )}
        </div>
      )}

      {scan && <EvidencePanel scan={scan} />}

      <CameraCaptureModal
        open={cameraOpen}
        title="Scan QR Code with Device Camera"
        onClose={() => setCameraOpen(false)}
        onCapture={handleSelectImage}
      />
    </div>
  );
};
