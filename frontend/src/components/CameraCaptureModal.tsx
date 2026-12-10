import React, { useEffect, useRef, useState } from 'react';
import { Camera, X } from 'lucide-react';

interface CameraCaptureModalProps {
  open: boolean;
  title?: string;
  onClose: () => void;
  onCapture: (file: File) => void;
}

export const CameraCaptureModal: React.FC<CameraCaptureModalProps> = ({
  open,
  title = 'Capture Image or QR Code',
  onClose,
  onCapture,
}) => {
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!open) return;
    let mounted = true;
    setError('');
    if (!navigator.mediaDevices?.getUserMedia) {
      setError('Camera capture is not supported in this browser or context. Use file upload instead.');
      return;
    }

    navigator.mediaDevices
      .getUserMedia({ video: { facingMode: 'environment' } })
      .then((stream) => {
        if (!mounted) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
        }
      })
      .catch(() => {
        setError('Camera permission denied or unavailable. Please upload an image file instead.');
      });

    return () => {
      mounted = false;
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
        streamRef.current = null;
      }
    };
  }, [open]);

  if (!open) return null;

  const handleSnap = () => {
    const vid = videoRef.current;
    if (!vid || vid.videoWidth === 0) return;
    const canvas = document.createElement('canvas');
    canvas.width = vid.videoWidth;
    canvas.height = vid.videoHeight;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.drawImage(vid, 0, 0);
    canvas.toBlob((blob) => {
      if (blob) {
        const file = new File([blob], `camera-capture-${Date.now()}.png`, { type: 'image/png' });
        onCapture(file);
        onClose();
      }
    }, 'image/png');
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#123B70]/45 p-4 backdrop-blur-xs">
      <div className="saas-card w-full max-w-lg rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="font-display text-lg font-bold text-[#123B70]">{title}</h3>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-[#475569] hover:bg-slate-100"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {error ? (
          <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 font-sans text-xs text-amber-800">
            {error}
          </div>
        ) : (
          <div className="overflow-hidden rounded-xl border border-slate-200 bg-slate-900">
            <video ref={videoRef} autoPlay playsInline className="w-full max-h-72 object-contain" />
          </div>
        )}

        <div className="flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl border border-slate-200 bg-white px-4 py-2 font-sans text-xs font-semibold text-[#334155]"
          >
            Cancel
          </button>
          {!error && (
            <button
              type="button"
              onClick={handleSnap}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#123B70] px-4 py-2 font-sans text-xs font-semibold text-white hover:bg-[#1E40AF]"
            >
              <Camera className="h-4 w-4" />
              <span>Capture Frame</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
