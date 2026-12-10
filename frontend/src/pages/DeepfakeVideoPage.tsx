import React, { useState } from 'react';
import { AlertTriangle, Clock, Film, Loader2, Upload, Volume2 } from 'lucide-react';
import { EvidencePanel } from '../components/EvidencePanel';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';
import { ScanResponse } from '../types';

export const DeepfakeVideoPage: React.FC = () => {
  const { language, refreshAlerts } = useApp();
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [progress, setProgress] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [scan, setScan] = useState<ScanResponse | null>(null);

  const handleFile = (f: File) => {
    setFile(f);
    setPreviewUrl(URL.createObjectURL(f));
    setScan(null);
    setError('');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError('Upload a video file (.mp4, .mov, or .webm) first.');
      return;
    }
    setLoading(true);
    setError('');
    setProgress(0);
    try {
      const fd = new FormData();
      fd.append('video', file);
      fd.append('language', language);
      const res = await api.scanDeepfakeVideo(fd, setProgress);
      setScan(res);
      await refreshAlerts();
    } catch (err: any) {
      setError(err.message || 'Video analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const result = scan?.result;
  const frames = result?.sampled_frames || [];
  const meta = result?.video_metadata;
  const sync = result?.audio_video_sync;

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        title="Deepfake Video Analyzer"
        subtitle="Extract keyframes from MP4, MOV, or WEBM clips using OpenCV, inspect facial tracking stability and spatial artifacts across timestamps, check audio-visual alignment with PyAV, and review SHAP feature impacts."
        badge="Video Frame & Temporal Forensics"
        visualKind="deepfakeVideo"
        Icon={Film}
        workflowSteps={[
          'Upload a short suspect video clip (.mp4, .mov, .webm up to 50 MB).',
          'OpenCV samples keyframes & detects faces while PyAV checks the audio stream.',
          'Review suspicious frame timeline, AV sync findings, limitations, and SHAP scores.',
        ]}
        exampleInput="Clip showing stiff facial regions against flickering edges or unnatural audio cadence."
        exampleOutput="Visual timeline highlighting elevated timestamps, temporal variance stats, and multi-signal confidence."
      />

      <form onSubmit={handleSubmit} className="saas-card rounded-2xl p-6 space-y-5">
        <div
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            const f = e.dataTransfer.files?.[0];
            if (f) handleFile(f);
          }}
          className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-[#93C5FD] bg-[#EFF6FF]/60 p-6 text-center"
        >
          <Upload className="mb-2 h-8 w-8 text-[#2563EB]" />
          <p className="font-sans text-sm font-semibold text-[#123B70]">
            Upload Video File (.mp4, .mov, .webm)
          </p>
          <p className="mt-1 font-serif text-xs text-[#475569]">Max 50 MB. Extracts up to 8 uniform keyframes safely.</p>
          <label className="mt-4 cursor-pointer rounded-xl bg-[#123B70] px-4 py-2 font-sans text-xs font-semibold text-white hover:bg-[#1E40AF]">
            Select Video File
            <input
              type="file"
              accept=".mp4,.mov,.webm"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleFile(f);
              }}
            />
          </label>
          {file && (
            <div className="mt-3 font-mono text-xs text-[#123B70]">
              Selected: {file.name} ({(file.size / (1024 * 1024)).toFixed(2)} MB)
            </div>
          )}
        </div>

        {previewUrl && (
          <div className="overflow-hidden rounded-xl border border-slate-200 bg-slate-900">
            <video src={previewUrl} controls className="w-full max-h-72 mx-auto" />
          </div>
        )}

        {loading && (
          <div className="space-y-1.5">
            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
              <div className="h-full bg-[#2563EB] transition-all" style={{ width: `${Math.max(20, progress)}%` }} />
            </div>
            <p className="font-sans text-xs text-[#475569]">Extracting OpenCV frames, running YuNet face tracking &amp; PyAV audio sync...</p>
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
          <span>{loading ? 'Analyzing Video Frames...' : 'Analyze Video Clip'}</span>
        </button>
      </form>

      {result && (
        <div className="space-y-5">
          {meta && (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="saas-card rounded-xl p-4">
                <div className="font-sans text-[11px] font-bold uppercase text-[#64748B]">Resolution</div>
                <div className="mt-1 font-mono text-sm font-bold text-[#123B70]">{meta.resolution}</div>
              </div>
              <div className="saas-card rounded-xl p-4">
                <div className="font-sans text-[11px] font-bold uppercase text-[#64748B]">Duration / FPS</div>
                <div className="mt-1 font-mono text-sm font-bold text-[#123B70]">{meta.duration_sec}s @ {meta.fps}fps</div>
              </div>
              <div className="saas-card rounded-xl p-4">
                <div className="font-sans text-[11px] font-bold uppercase text-[#64748B]">Faces Tracked</div>
                <div className="mt-1 font-mono text-sm font-bold text-[#123B70]">{meta.faces_detected_frames} / {meta.sampled_frames_count} frames</div>
              </div>
              <div className="saas-card rounded-xl p-4">
                <div className="font-sans text-[11px] font-bold uppercase text-[#64748B]">Flagged Timestamps</div>
                <div className="mt-1 font-mono text-sm font-bold text-[#DC2626]">
                  {result.suspicious_timestamps_sec?.length
                    ? result.suspicious_timestamps_sec.map((t: number) => `${t}s`).join(', ')
                    : 'None'}
                </div>
              </div>
            </div>
          )}

          {frames.length > 0 && (
            <div className="saas-card rounded-2xl p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="flex items-center gap-2 font-display text-lg font-bold text-[#123B70]">
                  <Clock className="h-4 w-4 text-[#2563EB]" />
                  <span>Visual Keyframe Timeline &amp; Frame Forensics</span>
                </h3>
                <span className="font-sans text-xs text-[#475569]">Red border indicates elevated spatial/FFT score</span>
              </div>

              {/* Timeline Bar */}
              <div className="flex items-center gap-1 rounded-xl bg-slate-100 p-2">
                {frames.map((fr: any, i: number) => (
                  <div
                    key={i}
                    title={`t=${fr.timestamp_sec}s • Score ${fr.frame_risk_score}`}
                    className={`h-3 flex-1 rounded ${
                      fr.suspicious ? 'bg-[#DC2626]' : fr.frame_risk_score >= 30 ? 'bg-[#D97706]' : 'bg-[#16A34A]'
                    }`}
                  />
                ))}
              </div>

              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                {frames.map((fr: any, idx: number) => (
                  <div
                    key={idx}
                    className={`overflow-hidden rounded-xl border bg-white ${
                      fr.suspicious ? 'border-red-300 ring-1 ring-red-200' : 'border-slate-200'
                    }`}
                  >
                    {fr.thumbnail && (
                      <img src={fr.thumbnail} alt={`Frame at ${fr.timestamp_sec}s`} className="h-24 w-full object-cover" />
                    )}
                    <div className="p-2.5 space-y-1 text-[11px]">
                      <div className="flex items-center justify-between font-mono font-bold">
                        <span className="text-[#123B70]">t = {fr.timestamp_sec}s</span>
                        <span className={fr.suspicious ? 'text-[#DC2626]' : 'text-[#16A34A]'}>
                          {fr.frame_risk_score}
                        </span>
                      </div>
                      <div className="truncate font-sans text-[#475569]">{fr.face_note}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {sync && (
            <div className="saas-card rounded-2xl p-5 flex items-start gap-3">
              {sync.av_sync_mismatch_score > 0.62 ? (
                <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-[#DC2626]" />
              ) : (
                <Volume2 className="mt-0.5 h-5 w-5 shrink-0 text-[#2563EB]" />
              )}
              <div>
                <h4 className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
                  Audio-Visual Synchronization Check
                </h4>
                <p className="mt-1 font-serif text-sm text-[#334155]">{sync.finding}</p>
              </div>
            </div>
          )}
        </div>
      )}

      {scan && <EvidencePanel scan={scan} />}
    </div>
  );
};
