import React, { useEffect, useState } from 'react';
import { Activity, CheckCircle2, HeartPulse, Loader2, Lock, RefreshCw, ShieldAlert } from 'lucide-react';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';

const STATUS_STYLE: Record<string, string> = {
  operational: 'border-green-200 bg-green-50 text-[#16A34A]',
  degraded: 'border-amber-200 bg-amber-50 text-[#D97706]',
  unavailable: 'border-red-200 bg-red-50 text-[#DC2626]',
};

export const SystemHealthPage: React.FC = () => {
  const { user } = useApp();
  const [health, setHealth] = useState<any>(null);
  const [diagnostics, setDiagnostics] = useState<any>(null);
  const [diagError, setDiagError] = useState('');
  const [loading, setLoading] = useState(true);

  const loadHealth = async () => {
    setLoading(true);
    try {
      const h = await api.getSystemHealth();
      setHealth(h);
      if (user?.role === 'admin') {
        try {
          const d = await api.getAdminDiagnostics();
          setDiagnostics(d);
          setDiagError('');
        } catch (err: any) {
          setDiagError(err.message || 'Admin diagnostics unavailable.');
        }
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHealth();
  }, [user]);

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        title="API & System Health Monitor"
        subtitle="Real-time availability, response latency, database connectivity, AI pipeline status, OpenCV vision/QR readiness, and role-gated administrator diagnostics — without exposing API keys or internal credentials."
        badge="Telemetry & Operational Diagnostics"
        visualKind="apiHealth"
        Icon={HeartPulse}
        rightSlot={
          <button
            type="button"
            onClick={loadHealth}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#123B70] px-4 py-2 font-sans text-xs font-semibold text-white hover:bg-[#1E40AF]"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Re-Check All Services</span>
          </button>
        }
      />

      {loading && !health ? (
        <div className="saas-card rounded-2xl p-8 flex items-center gap-2 font-sans text-sm text-[#475569]">
          <Loader2 className="h-5 w-5 animate-spin text-[#2563EB]" /> Probing system services...
        </div>
      ) : (
        health && (
          <div className="space-y-6">
            <div className="saas-card rounded-2xl p-5 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <Activity className="h-5 w-5 text-[#2563EB]" />
                <div>
                  <div className="font-sans text-xs font-bold uppercase text-[#64748B]">Overall Platform Status</div>
                  <div className="font-display text-xl font-bold text-[#123B70] uppercase">{health.overall_status}</div>
                </div>
              </div>
              <div className="font-mono text-xs text-[#64748B]">
                Last Checked: {new Date(health.checked_at).toLocaleString()}
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
              {(health.services || []).map((svc: any, i: number) => (
                <div key={i} className="saas-card rounded-2xl p-5 space-y-2.5">
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="font-lora text-sm font-bold text-[#123B70]">{svc.service}</h3>
                    <span className={`rounded-full border px-2.5 py-0.5 font-sans text-[10px] font-bold uppercase ${STATUS_STYLE[svc.status] || ''}`}>
                      {svc.status}
                    </span>
                  </div>
                  <p className="font-serif text-xs text-[#475569] leading-relaxed">{svc.detail}</p>
                  <div className="flex items-center justify-between border-t border-slate-100 pt-2 font-mono text-[11px] text-[#64748B]">
                    <span>Latency: {svc.latency_ms} ms</span>
                    <span>{svc.status === 'operational' ? <CheckCircle2 className="h-3.5 w-3.5 text-[#16A34A]" /> : <ShieldAlert className="h-3.5 w-3.5 text-[#D97706]" />}</span>
                  </div>
                </div>
              ))}
            </div>

            {/* Admin-Only Diagnostics Area */}
            <div className="saas-card rounded-2xl p-6 space-y-4">
              <div className="flex items-center gap-2">
                <Lock className="h-4 w-4 text-[#123B70]" />
                <h2 className="font-display text-lg font-bold text-[#123B70]">
                  Administrator Diagnostics Zone
                </h2>
              </div>

              {user?.role !== 'admin' ? (
                <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4 font-serif text-sm text-[#475569]">
                  Restricted: Extended database metrics and security posture flags are accessible exclusively to signed-in Administrator accounts (RBAC enforced on backend `/api/system/diagnostics`).
                </div>
              ) : diagError ? (
                <div className="rounded-xl border border-red-200 bg-red-50 p-3 font-sans text-xs text-[#B91C1C]">
                  {diagError}
                </div>
              ) : diagnostics ? (
                <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
                  <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4 space-y-1 text-xs">
                    <div className="font-sans font-bold text-[#123B70]">Database Records</div>
                    {Object.entries(diagnostics.database_counts || {}).map(([k, v]: any) => (
                      <div key={k} className="flex justify-between font-mono text-[#334155]">
                        <span>{k}</span>
                        <span className="font-bold">{v}</span>
                      </div>
                    ))}
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4 space-y-1 text-xs">
                    <div className="font-sans font-bold text-[#123B70]">Security Posture (Redacted)</div>
                    {Object.entries(diagnostics.security_posture || {}).map(([k, v]: any) => (
                      <div key={k} className="flex justify-between font-mono text-[#334155]">
                        <span>{k}</span>
                        <span className="font-bold">{String(v)}</span>
                      </div>
                    ))}
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4 space-y-1 text-xs">
                    <div className="font-sans font-bold text-[#123B70]">Cached Model Artifacts</div>
                    {(diagnostics.model_artifacts || []).map((f: string) => (
                      <div key={f} className="truncate font-mono text-[11px] text-[#475569]">{f}</div>
                    ))}
                  </div>
                </div>
              ) : null}
            </div>
          </div>
        )
      )}
    </div>
  );
};
