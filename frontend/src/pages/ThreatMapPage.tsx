import React, { useEffect, useMemo, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { useTranslation } from 'react-i18next';
import {
  AlertTriangle,
  Calendar,
  CheckCircle2,
  Filter,
  Layers,
  Loader2,
  MapPin,
  PlusCircle,
  ShieldCheck,
  UserCheck,
  WifiOff,
  X,
} from 'lucide-react';
import indiaGeoData from '../data/indiaStatesGeo.json';
import { api } from '../services/api';
import { RegionStatItem, ThreatReportItem } from '../types';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';

const CATEGORY_STYLE: Record<string, { color: string; code: string }> = {
  phishing: { color: '#2563EB', code: 'PH' },
  upi_scam: { color: '#D97706', code: 'UP' },
  job_scam: { color: '#4F46E5', code: 'JB' },
  bank_impersonation: { color: '#DC2626', code: 'BK' },
  fake_govt: { color: '#16A34A', code: 'GV' },
  voice_clone: { color: '#9333EA', code: 'VC' },
  digital_arrest: { color: '#EA580C', code: 'DA' },
  fake_news: { color: '#0284C7', code: 'FN' },
  fake_document: { color: '#123B70', code: 'DC' },
};

const ALL_CATEGORIES = [
  'phishing',
  'upi_scam',
  'job_scam',
  'bank_impersonation',
  'fake_govt',
  'voice_clone',
  'digital_arrest',
  'fake_news',
  'fake_document',
];

function projectIndia(lon: number, lat: number): [number, number] {
  const x = ((lon - 67.5) / (98.5 - 67.5)) * 520;
  const y = ((38.0 - lat) / (38.0 - 6.0)) * 560;
  return [x, y];
}

function geoRingToSvgPath(ring: number[][]): string {
  if (!ring.length) return '';
  return (
    ring
      .map((pt, idx) => {
        const [x, y] = projectIndia(pt[0], pt[1]);
        return `${idx === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(' ') + ' Z'
  );
}

export const ThreatMapPage: React.FC = () => {
  const { t, i18n } = useTranslation();

  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const markerLayerRef = useRef<L.LayerGroup | null>(null);
  const geoLayerRef = useRef<L.GeoJSON | null>(null);
  const tileErrorCountRef = useRef(0);

  const [categoryFilter, setCategoryFilter] = useState('ALL');
  const [sourceFilter, setSourceFilter] = useState('ALL');
  const [stateFilter, setStateFilter] = useState('ALL');
  const [daysFilter, setDaysFilter] = useState<number>(0);

  const [reports, setReports] = useState<ThreatReportItem[]>([]);
  const [regionStats, setRegionStats] = useState<RegionStatItem[]>([]);
  const [statesList, setStatesList] = useState<string[]>([]);
  const [verifiedCount, setVerifiedCount] = useState(0);
  const [userCount, setUserCount] = useState(0);
  const [verifiedIncCount, setVerifiedIncCount] = useState(0);
  const [loading, setLoading] = useState(true);

  const [useVectorFallback, setUseVectorFallback] = useState<boolean>(
    typeof navigator !== 'undefined' ? !navigator.onLine : false
  );
  const [tileFailed, setTileFailed] = useState(false);
  const [selectedReport, setSelectedReport] = useState<ThreatReportItem | null>(null);

  const [reportModalOpen, setReportModalOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [category, setCategory] = useState('upi_scam');
  const [repState, setRepState] = useState('Telangana');
  const [district, setDistrict] = useState('');
  const [incidentDate, setIncidentDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [description, setDescription] = useState('');
  const [supportingEvidence, setSupportingEvidence] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitMsg, setSubmitMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const fetchMapData = async () => {
    setLoading(true);
    try {
      const res = await api.getThreatMap({
        category: categoryFilter,
        source_type: sourceFilter,
        state: stateFilter,
        days: daysFilter > 0 ? daysFilter : undefined,
      });
      setReports(res.reports);
      setRegionStats(res.region_stats);
      setStatesList(res.available_states || []);
      setVerifiedCount(res.verified_reference_count);
      setUserCount(res.user_reported_count);
      setVerifiedIncCount(res.verified_incident_count || 0);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMapData();
  }, [categoryFilter, sourceFilter, stateFilter, daysFilter]);

  useEffect(() => {
    if (useVectorFallback) {
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
        markerLayerRef.current = null;
        geoLayerRef.current = null;
      }
      return;
    }

    if (!mapContainerRef.current || mapInstanceRef.current) return;

    const map = L.map(mapContainerRef.current, {
      center: [22.2, 79.2],
      zoom: 5,
      minZoom: 4,
      maxZoom: 16,
      zoomControl: true,
    });

    tileErrorCountRef.current = 0;
    const osmTiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 18,
    });

    osmTiles.on('tileerror', () => {
      tileErrorCountRef.current += 1;
      if (tileErrorCountRef.current >= 4) {
        setTileFailed(true);
        setUseVectorFallback(true);
      }
    });

    osmTiles.addTo(map);

    const geoLayer = L.geoJSON(indiaGeoData as any, {
      style: () => ({
        color: '#123B70',
        weight: 1.2,
        opacity: 0.65,
        fillColor: '#2563EB',
        fillOpacity: 0.06,
      }),
      onEachFeature: (feature, layer) => {
        const stName = feature?.properties?.name || 'India';
        layer.bindTooltip(stName, { sticky: true });
        layer.on('mouseover', () => {
          (layer as L.Path).setStyle({ fillOpacity: 0.2, weight: 2, color: '#2563EB' });
        });
        layer.on('mouseout', () => {
          geoLayer.resetStyle(layer);
        });
        layer.on('click', () => {
          setStateFilter((prev) => (prev === stName ? 'ALL' : stName));
          if ((layer as any).getBounds) {
            map.fitBounds((layer as any).getBounds(), { maxZoom: 7, padding: [20, 20] });
          }
        });
      },
    }).addTo(map);

    const markerGroup = L.layerGroup().addTo(map);
    mapInstanceRef.current = map;
    geoLayerRef.current = geoLayer;
    markerLayerRef.current = markerGroup;

    return () => {
      map.remove();
      mapInstanceRef.current = null;
      markerLayerRef.current = null;
      geoLayerRef.current = null;
    };
  }, [useVectorFallback]);

  useEffect(() => {
    if (!geoLayerRef.current) return;
    geoLayerRef.current.eachLayer((layer: any) => {
      const name = layer?.feature?.properties?.name;
      if (stateFilter !== 'ALL' && name === stateFilter) {
        layer.setStyle({ color: '#123B70', weight: 2.5, fillColor: '#2563EB', fillOpacity: 0.24 });
      } else {
        layer.setStyle({ color: '#123B70', weight: 1.2, opacity: 0.65, fillColor: '#2563EB', fillOpacity: 0.06 });
      }
    });
  }, [stateFilter]);

  useEffect(() => {
    const group = markerLayerRef.current;
    if (!group) return;
    group.clearLayers();

    reports.forEach((rep) => {
      const catStyle = CATEGORY_STYLE[rep.category] || { color: '#123B70', code: 'TH' };
      const isUser = rep.source_type === 'user_reported';
      const statusKey = rep.verification_status || (isUser ? 'unverified' : 'reference_advisory');
      const borderStyle = isUser ? '2px dashed #D97706' : '2px solid #FFFFFF';

      const icon = L.divIcon({
        className: 'tg-div-icon',
        html: `<div style="
          width:26px;height:26px;border-radius:9999px;
          background:${catStyle.color};color:#FFFFFF;
          border:${borderStyle};
          box-shadow:0 2px 8px rgba(18,59,112,0.35);
          display:flex;align-items:center;justify-content:center;
          font-size:9px;font-weight:800;font-family:Inter,sans-serif;cursor:pointer;
        ">${catStyle.code}</div>`,
        iconSize: [26, 26],
        iconAnchor: [13, 13],
      });

      const marker = L.marker([rep.latitude, rep.longitude], { icon });
      const catLabel = t(`threatMap.categories.${rep.category}`, rep.category);
      const statusLabel = t(`threatMap.status.${statusKey}`, statusKey);

      marker.bindPopup(`
        <div style="min-width:230px;max-width:280px;font-size:12px;line-height:1.45;color:#172B4D;">
          <div style="font-weight:700;color:${isUser ? '#D97706' : '#123B70'};margin-bottom:4px;font-size:11px;">
            ${statusLabel}
          </div>
          <div style="font-weight:700;color:#123B70;margin-bottom:4px;">${rep.title}</div>
          <div style="color:#475569;margin-bottom:6px;">
            ${rep.district ? rep.district + ', ' : ''}${rep.city}, ${rep.state_or_region}<br/>
            <span style="color:${catStyle.color};font-weight:700;">${catLabel}</span> • ${rep.incident_date || ''}
          </div>
          <div style="color:#334155;">${rep.description}</div>
        </div>
      `);
      marker.on('click', () => setSelectedReport(rep));
      marker.addTo(group);
    });
  }, [reports, i18n.language, t]);

  const svgStates = useMemo(() => {
    const features = (indiaGeoData as any).features || [];
    return features.map((f: any, idx: number) => {
      const name: string = f.properties?.name || `State-${idx}`;
      const geom = f.geometry || {};
      let d = '';
      if (geom.type === 'Polygon') {
        d = geom.coordinates.map(geoRingToSvgPath).join(' ');
      } else if (geom.type === 'MultiPolygon') {
        d = geom.coordinates.map((poly: number[][][]) => poly.map(geoRingToSvgPath).join(' ')).join(' ');
      }
      return { name, d };
    });
  }, []);

  const handleStateSelect = (stName: string) => {
    const next = stateFilter === stName ? 'ALL' : stName;
    setStateFilter(next);
    if (next !== 'ALL' && geoLayerRef.current && mapInstanceRef.current) {
      geoLayerRef.current.eachLayer((layer: any) => {
        if (layer?.feature?.properties?.name === next && layer.getBounds) {
          mapInstanceRef.current?.fitBounds(layer.getBounds(), { maxZoom: 7, padding: [20, 20] });
        }
      });
    } else if (next === 'ALL' && mapInstanceRef.current) {
      mapInstanceRef.current.setView([22.2, 79.2], 5);
    }
  };

  const handleReportSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (description.trim().length < 8) {
      setSubmitMsg({ type: 'err', text: t('threatMap.errDesc') });
      return;
    }
    setSubmitting(true);
    setSubmitMsg(null);
    try {
      await api.submitThreatReport({
        title: title.trim() || undefined,
        category,
        state: repState,
        district: district.trim(),
        description: description.trim(),
        incident_date: incidentDate,
        supporting_evidence: supportingEvidence.trim(),
      });
      setTitle('');
      setDistrict('');
      setDescription('');
      setSupportingEvidence('');
      setSubmitMsg({ type: 'ok', text: t('threatMap.submitSuccess') });
      await fetchMapData();
      setTimeout(() => {
        setReportModalOpen(false);
        setSubmitMsg(null);
      }, 1200);
    } catch (err: any) {
      setSubmitMsg({ type: 'err', text: err.message || 'Submission failed.' });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        badge={t('threatMap.badge')}
        title={t('threatMap.title')}
        subtitle={t('threatMap.subtitle')}
        visualKind="threatMap"
        Icon={MapPin}
        workflowSteps={[t('threatMap.wf1'), t('threatMap.wf2'), t('threatMap.wf3')]}
        rightSlot={
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => {
                setSubmitMsg(null);
                setReportModalOpen(true);
              }}
              className="inline-flex items-center gap-2 rounded-xl bg-[#D97706] px-4 py-2 font-sans text-xs font-bold text-white shadow-sm hover:bg-amber-700"
            >
              <PlusCircle className="h-4 w-4" />
              {t('threatMap.reportBtn')}
            </button>
            <button
              type="button"
              onClick={() => setUseVectorFallback((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] px-3.5 py-2 font-sans text-xs font-semibold text-[#123B70] hover:bg-[#DBEAFE]"
            >
              <Layers className="h-3.5 w-3.5 text-[#2563EB]" />
              {useVectorFallback ? t('threatMap.toggleLiveMap') : t('threatMap.toggleOfflineMap')}
            </button>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 font-sans text-[11px] font-semibold text-[#16A34A]">
              <CheckCircle2 className="h-3.5 w-3.5" />
              {t('threatMap.noApiKeyBadge')}
            </span>
          </div>
        }
      />

      {(tileFailed || useVectorFallback) && (
        <div className="flex items-center gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 font-sans text-xs text-amber-900">
          <WifiOff className="h-4 w-4 shrink-0 text-[#D97706]" />
          <span>{t('threatMap.offlineBanner')}</span>
        </div>
      )}

      <div className="saas-card rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5">
            <Filter className="h-4 w-4 text-[#2563EB]" />
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
            >
              <option value="ALL">{t('threatMap.filterAllCat')}</option>
              {ALL_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {t(`threatMap.categories.${c}`, c)}
                </option>
              ))}
            </select>

            <select
              value={sourceFilter}
              onChange={(e) => setSourceFilter(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
            >
              <option value="ALL">{t('threatMap.filterAllSrc')}</option>
              <option value="verified_reference">{t('threatMap.srcRef')}</option>
              <option value="user_reported">{t('threatMap.srcUser')}</option>
              <option value="verified_incident">{t('threatMap.srcVerified')}</option>
            </select>

            <select
              value={stateFilter}
              onChange={(e) => handleStateSelect(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
            >
              <option value="ALL">{t('threatMap.filterAllStates')}</option>
              {statesList.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>

            <select
              value={daysFilter}
              onChange={(e) => setDaysFilter(Number(e.target.value))}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
            >
              <option value={0}>{t('threatMap.filterAllDates')}</option>
              <option value={7}>{t('threatMap.days7')}</option>
              <option value={30}>{t('threatMap.days30')}</option>
              <option value={90}>{t('threatMap.days90')}</option>
            </select>
          </div>

          <div className="flex flex-wrap items-center gap-4 font-sans text-xs font-medium">
            <span className="flex items-center gap-1.5 text-[#123B70]">
              <span className="h-3 w-3 rounded-full border-2 border-white bg-[#2563EB] shadow-xs inline-block" />
              {t('threatMap.legendRef')} ({verifiedCount})
            </span>
            <span className="flex items-center gap-1.5 text-[#D97706]">
              <span className="h-3 w-3 rounded-full border-2 border-dashed border-[#D97706] bg-amber-100 inline-block" />
              {t('threatMap.legendUser')} ({userCount})
            </span>
            <span className="flex items-center gap-1.5 text-[#16A34A]">
              <span className="h-3 w-3 rounded-full bg-[#16A34A] inline-block" />
              {t('threatMap.legendVerified')} ({verifiedIncCount})
            </span>
          </div>
        </div>

        <div className="flex flex-wrap gap-2 border-t border-slate-200 pt-3">
          {ALL_CATEGORIES.map((cat) => {
            const st = CATEGORY_STYLE[cat];
            const active = categoryFilter === cat;
            return (
              <button
                key={cat}
                type="button"
                onClick={() => setCategoryFilter(active ? 'ALL' : cat)}
                className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 font-sans text-[11px] font-semibold transition ${
                  active
                    ? 'border-[#2563EB] bg-[#DBEAFE] text-[#123B70]'
                    : 'border-slate-200 bg-[#F8FAFC] text-[#475569] hover:border-[#93C5FD]'
                }`}
              >
                <span
                  className="inline-flex h-4 w-4 items-center justify-center rounded-full text-[8px] font-bold text-white"
                  style={{ backgroundColor: st.color }}
                >
                  {st.code}
                </span>
                <span>{t(`threatMap.categories.${cat}`, cat)}</span>
              </button>
            );
          })}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="saas-card overflow-hidden rounded-2xl p-2 lg:col-span-8">
          {!useVectorFallback ? (
            <div ref={mapContainerRef} className="h-[460px] w-full rounded-xl z-10" />
          ) : (
            <div className="relative h-[460px] w-full overflow-hidden rounded-xl bg-[#EFF6FF] flex items-center justify-center p-3">
              <svg viewBox="0 0 520 560" className="h-full w-full max-w-[500px]">
                {svgStates.map((st: any) => {
                  const isSel = stateFilter === st.name;
                  return (
                    <path
                      key={st.name}
                      d={st.d}
                      fill={isSel ? '#BFDBFE' : '#FFFFFF'}
                      stroke={isSel ? '#123B70' : '#3B82F6'}
                      strokeWidth={isSel ? 1.8 : 0.9}
                      className="cursor-pointer transition hover:fill-[#DBEAFE]"
                      onClick={() => handleStateSelect(st.name)}
                    >
                      <title>{st.name}</title>
                    </path>
                  );
                })}
                {reports.map((rep) => {
                  const [cx, cy] = projectIndia(rep.longitude, rep.latitude);
                  const st = CATEGORY_STYLE[rep.category] || { color: '#123B70', code: 'TH' };
                  const isUser = rep.source_type === 'user_reported';
                  return (
                    <g key={rep.id} className="cursor-pointer" onClick={() => setSelectedReport(rep)}>
                      <circle
                        cx={cx}
                        cy={cy}
                        r={9}
                        fill={st.color}
                        stroke={isUser ? '#D97706' : '#FFFFFF'}
                        strokeDasharray={isUser ? '3 2' : undefined}
                        strokeWidth={2}
                      />
                      <text x={cx} y={cy + 3} textAnchor="middle" fontSize="7" fontWeight="bold" fill="#FFFFFF">
                        {st.code}
                      </text>
                      <title>{`${rep.title} (${rep.state_or_region})`}</title>
                    </g>
                  );
                })}
              </svg>
              {selectedReport && (
                <div className="absolute bottom-3 left-3 right-3 rounded-xl border border-[#BFDBFE] bg-white p-3.5 text-xs shadow-lg">
                  <div className="flex items-center justify-between">
                    <span className="font-sans font-bold text-[#123B70]">{selectedReport.title}</span>
                    <button onClick={() => setSelectedReport(null)} className="text-[#64748B] hover:text-[#123B70]">
                      <X className="h-4 w-4" />
                    </button>
                  </div>
                  <p className="mt-1 font-serif text-[#475569]">
                    {selectedReport.city}, {selectedReport.state_or_region} • {selectedReport.description}
                  </p>
                </div>
              )}
            </div>
          )}
        </div>

        <div className="saas-card rounded-2xl p-5 lg:col-span-4 flex flex-col justify-between space-y-4">
          <div className="space-y-3">
            <div className="flex items-center justify-between gap-2">
              <div>
                <h3 className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
                  {t('threatMap.densityTitle')}
                </h3>
                <p className="font-sans text-[11px] text-[#64748B]">{t('threatMap.densityHint')}</p>
              </div>
              {stateFilter !== 'ALL' && (
                <button
                  type="button"
                  onClick={() => handleStateSelect('ALL')}
                  className="rounded-lg border border-[#BFDBFE] bg-[#EFF6FF] px-2.5 py-1 font-sans text-[11px] font-semibold text-[#123B70]"
                >
                  {t('threatMap.clearState')}
                </button>
              )}
            </div>

            {loading ? (
              <div className="flex items-center py-8 font-sans text-xs text-[#64748B]">
                <Loader2 className="mr-2 h-4 w-4 animate-spin text-[#2563EB]" /> {t('common.loading')}
              </div>
            ) : regionStats.length === 0 ? (
              <p className="py-8 text-center font-serif text-xs text-[#64748B]">{t('threatMap.noReportsFilter')}</p>
            ) : (
              <div className="space-y-2.5 max-h-[360px] overflow-y-auto pr-1">
                {regionStats.map((rs) => {
                  const isActive = stateFilter === rs.region;
                  const topCatLabel = t(`threatMap.categories.${rs.most_common_category}`, rs.most_common_category);
                  return (
                    <button
                      key={rs.region}
                      type="button"
                      onClick={() => handleStateSelect(rs.region)}
                      className={`w-full rounded-xl border p-3 text-left transition ${
                        isActive
                          ? 'border-[#2563EB] bg-[#DBEAFE]/70'
                          : 'border-slate-200 bg-[#F8FAFC] hover:border-[#93C5FD]'
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-serif text-xs font-bold text-[#123B70]">{rs.region}</span>
                        <span className="rounded-full bg-[#DBEAFE] px-2.5 py-0.5 font-mono text-[11px] font-bold text-[#123B70]">
                          {rs.count} {t('threatMap.incidentsLabel')}
                        </span>
                      </div>
                      <div className="mt-1.5 font-sans text-[11px] text-[#475569]">
                        {t('threatMap.topThreat')}: <strong className="text-[#2563EB]">{topCatLabel}</strong>
                      </div>
                      <div className="mt-0.5 flex items-center gap-1 font-sans text-[10px] text-[#64748B]">
                        <Calendar className="h-3 w-3" />
                        <span>
                          {t('threatMap.dateRange')}: {rs.earliest_date || '—'} → {rs.latest_date || '—'}
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </div>

      {reports.length === 0 ? (
        <div className="saas-card rounded-2xl p-8 text-center font-serif text-xs text-[#64748B]">
          {t('threatMap.noReportsFilter')}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {reports.map((r) => {
            const isUser = r.source_type === 'user_reported';
            const statusKey = r.verification_status || (isUser ? 'unverified' : 'reference_advisory');
            const catStyle = CATEGORY_STYLE[r.category] || { color: '#123B70', code: 'TH' };
            return (
              <div key={r.id} className="saas-card rounded-2xl p-4 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-sans text-[10px] font-bold uppercase ${
                      isUser
                        ? 'bg-amber-50 text-[#D97706] border border-amber-200'
                        : 'bg-[#EFF6FF] text-[#123B70] border border-[#BFDBFE]'
                    }`}
                  >
                    {isUser ? <UserCheck className="h-3 w-3" /> : <ShieldCheck className="h-3 w-3" />}
                    {t(`threatMap.status.${statusKey}`, statusKey)}
                  </span>
                  <span className="font-sans text-[11px] text-[#64748B]">
                    {r.district ? `${r.district}, ` : ''}
                    {r.state_or_region}
                  </span>
                </div>

                <h4 className="font-serif text-sm font-bold text-[#123B70]">{r.title}</h4>
                <div className="flex items-center justify-between font-sans text-[11px]">
                  <span className="font-bold" style={{ color: catStyle.color }}>
                    [{catStyle.code}] {t(`threatMap.categories.${r.category}`, r.category)}
                  </span>
                  <span className="text-[#64748B]">{r.incident_date}</span>
                </div>
                <p className="font-serif text-xs leading-relaxed text-[#475569]">{r.description}</p>
                {r.supporting_evidence && (
                  <p className="rounded-lg border border-slate-200 bg-[#F8FAFC] px-2.5 py-1.5 font-mono text-[11px] text-[#334155] break-all">
                    {r.supporting_evidence}
                  </p>
                )}
              </div>
            );
          })}
        </div>
      )}

      {reportModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#123B70]/45 p-4 backdrop-blur-xs">
          <div className="saas-card w-full max-w-lg rounded-2xl bg-white p-6 shadow-2xl space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between">
              <h3 className="flex items-center gap-2 font-display text-lg font-bold text-[#123B70]">
                <PlusCircle className="h-5 w-5 text-[#D97706]" />
                {t('threatMap.modalTitle')}
              </h3>
              <button
                type="button"
                onClick={() => setReportModalOpen(false)}
                className="rounded-lg p-1 text-[#64748B] hover:bg-slate-100 hover:text-[#123B70]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 font-sans text-xs text-amber-900">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[#D97706]" />
              <span>{t('threatMap.modalNotice')}</span>
            </div>

            <form onSubmit={handleReportSubmit} className="space-y-3.5">
              <div>
                <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">
                  {t('threatMap.fieldTitle')}
                </label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder={t('threatMap.fieldTitlePh')}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">
                    {t('threatMap.fieldCategory')}
                  </label>
                  <select
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-[#172B4D]"
                  >
                    {ALL_CATEGORIES.map((c) => (
                      <option key={c} value={c}>
                        {t(`threatMap.categories.${c}`, c)}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">
                    {t('threatMap.fieldState')}
                  </label>
                  <select
                    value={repState}
                    onChange={(e) => setRepState(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-[#172B4D]"
                  >
                    {(statesList.length ? statesList : ['Telangana', 'Karnataka', 'Maharashtra', 'Delhi', 'Tamil Nadu']).map(
                      (st) => (
                        <option key={st} value={st}>
                          {st}
                        </option>
                      )
                    )}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">
                    {t('threatMap.fieldDistrict')}
                  </label>
                  <input
                    type="text"
                    value={district}
                    onChange={(e) => setDistrict(e.target.value)}
                    placeholder={t('threatMap.fieldDistrictPh')}
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-[#172B4D]"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">
                    {t('threatMap.fieldDate')}
                  </label>
                  <input
                    type="date"
                    value={incidentDate}
                    onChange={(e) => setIncidentDate(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-[#172B4D]"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">
                  {t('threatMap.fieldDesc')} *
                </label>
                <textarea
                  rows={3}
                  required
                  minLength={8}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder={t('threatMap.fieldDescPh')}
                  className="w-full rounded-xl border border-slate-300 bg-white p-3 text-xs text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">
                  {t('threatMap.fieldEvidence')}
                </label>
                <input
                  type="text"
                  value={supportingEvidence}
                  onChange={(e) => setSupportingEvidence(e.target.value)}
                  placeholder={t('threatMap.fieldEvidencePh')}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-[#172B4D]"
                />
              </div>

              {submitMsg && (
                <div
                  className={`rounded-xl border p-2.5 font-sans text-xs ${
                    submitMsg.type === 'ok'
                      ? 'border-emerald-200 bg-emerald-50 text-[#16A34A]'
                      : 'border-red-200 bg-red-50 text-[#DC2626]'
                  }`}
                >
                  {submitMsg.text}
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setReportModalOpen(false)}
                  className="rounded-xl border border-slate-300 px-4 py-2 font-sans text-xs font-semibold text-[#475569] hover:bg-slate-50"
                >
                  {t('common.cancel')}
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="rounded-xl bg-[#123B70] px-5 py-2 font-sans text-xs font-bold text-white hover:bg-[#1E40AF] disabled:opacity-50"
                >
                  {submitting ? t('threatMap.submitting') : t('threatMap.submitReport')}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
