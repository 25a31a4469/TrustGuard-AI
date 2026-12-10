import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, Filter, Loader2, Lock, Megaphone, Search, ShieldAlert } from 'lucide-react';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';

const CATEGORIES = [
  { value: 'fake_job', label: 'Fake Job / Internship Offer' },
  { value: 'suspicious_phone', label: 'Suspicious Phone / Impersonation' },
  { value: 'phishing_url', label: 'Phishing URL / Fake Portal' },
  { value: 'upi_scam', label: 'UPI / QR Payment Fraud' },
  { value: 'fake_govt_scheme', label: 'Fake Government Scheme' },
  { value: 'voice_impersonation', label: 'Voice Cloning / Audio Scam' },
  { value: 'fraudulent_social_account', label: 'Fraudulent Social Media Account' },
];

const INDIAN_STATES = [
  'Andhra Pradesh', 'Assam', 'Bihar', 'Delhi', 'Gujarat', 'Haryana', 'Karnataka',
  'Kerala', 'Madhya Pradesh', 'Maharashtra', 'Odisha', 'Punjab', 'Rajasthan',
  'Tamil Nadu', 'Telangana', 'Uttar Pradesh', 'West Bengal',
];

const STATUS_BADGE: Record<string, string> = {
  unverified: 'border-amber-200 bg-amber-50 text-[#B45309]',
  under_review: 'border-blue-200 bg-blue-50 text-[#2563EB]',
  verified: 'border-green-200 bg-green-50 text-[#16A34A]',
  rejected: 'border-red-200 bg-red-50 text-[#DC2626]',
  reference_advisory: 'border-[#BFDBFE] bg-[#EFF6FF] text-[#123B70]',
};

export const CommunityReportsPage: React.FC = () => {
  const { user } = useApp();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [filterCat, setFilterCat] = useState('ALL');
  const [filterStatus, setFilterStatus] = useState('ALL');
  const [searchQ, setSearchQ] = useState('');

  // Form states
  const [cat, setCat] = useState('phishing_url');
  const [stateName, setStateName] = useState('Telangana');
  const [district, setDistrict] = useState('');
  const [incidentDate, setIncidentDate] = useState(new Date().toISOString().slice(0, 10));
  const [reportedUrl, setReportedUrl] = useState('');
  const [description, setDescription] = useState('');
  const [evidence, setEvidence] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitMsg, setSubmitMsg] = useState('');
  const [submitErr, setSubmitErr] = useState('');

  const loadReports = async () => {
    setLoading(true);
    try {
      const res = await api.listCommunityReports({
        category: filterCat,
        status_filter: filterStatus,
        q: searchQ.trim() || undefined,
      });
      setData(res);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReports();
  }, [filterCat, filterStatus]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setSubmitErr('');
    setSubmitMsg('');
    try {
      const res = await api.submitCommunityReport({
        category: cat,
        state_or_region: stateName,
        district: district.trim(),
        incident_date: incidentDate,
        reported_url: reportedUrl.trim(),
        description: description.trim(),
        supporting_evidence: evidence.trim(),
      });
      setSubmitMsg(res.message);
      if (!res.duplicate_detected) {
        setDescription('');
        setEvidence('');
        setReportedUrl('');
      }
      await loadReports();
    } catch (err: any) {
      setSubmitErr(err.message || 'Could not submit community report.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleModerate = async (reportId: string, status: string) => {
    try {
      await api.moderateCommunityReport(reportId, { verification_status: status });
      await loadReports();
    } catch (err: any) {
      setSubmitErr(err.message || 'Moderation failed.');
    }
  };

  const isAdmin = user?.role === 'admin';

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        title="Community Threat Intelligence"
        subtitle="Submit suspicious job offers, phishing domains, UPI fraud schemes, and social scams safely. Automatic privacy redaction masks personal phone/account numbers before public storage, prevents duplicates, and separates citizen reports from verified reference advisories."
        badge="Privacy-Preserving Citizen Reporting"
        visualKind="communityReports"
        Icon={Megaphone}
        workflowSteps={[
          'Registered users submit a scam pattern with state, date, and optional URL/evidence.',
          'Backend masks personal phone numbers & bank digits and detects duplicates via hash.',
          'Aggregated reports appear on India Threat Map marked clearly as Unverified vs Verified.',
        ]}
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Submit Form */}
        <div className="saas-card rounded-2xl p-6 lg:col-span-5 space-y-4">
          <h2 className="font-display text-lg font-bold text-[#123B70]">Submit Community Scam Report</h2>
          <p className="font-serif text-xs text-[#475569]">
            Privacy guarantee: Do not enter private passwords/PINs. Any 10-digit phone numbers or account numbers are masked automatically before public listing.
          </p>

          {!user ? (
            <div className="rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] p-4 space-y-3">
              <div className="flex items-center gap-2 font-sans text-xs font-bold text-[#123B70]">
                <Lock className="h-4 w-4 text-[#2563EB]" />
                <span>Sign In Required to Submit Reports</span>
              </div>
              <p className="font-serif text-xs text-[#334155]">
                Only registered users can post community threat reports to prevent spam and duplicate abuse.
              </p>
              <Link
                to="/login"
                className="inline-block rounded-xl bg-[#123B70] px-4 py-2 font-sans text-xs font-semibold text-white"
              >
                Sign In to Report
              </Link>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-3.5">
              <div>
                <label className="mb-1 block font-sans text-xs font-semibold text-[#123B70]">Threat Category</label>
                <select
                  value={cat}
                  onChange={(e) => setCat(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 font-sans text-sm"
                >
                  {CATEGORIES.map((c) => (
                    <option key={c.value} value={c.value}>{c.label}</option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block font-sans text-xs font-semibold text-[#123B70]">State</label>
                  <select
                    value={stateName}
                    onChange={(e) => setStateName(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 font-sans text-sm"
                  >
                    {INDIAN_STATES.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-sans text-xs font-semibold text-[#123B70]">District (Optional)</label>
                  <input
                    type="text"
                    value={district}
                    onChange={(e) => setDistrict(e.target.value)}
                    placeholder="e.g. Hyderabad"
                    className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 font-sans text-sm"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block font-sans text-xs font-semibold text-[#123B70]">Incident Date</label>
                  <input
                    type="date"
                    value={incidentDate}
                    onChange={(e) => setIncidentDate(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 font-sans text-sm"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-sans text-xs font-semibold text-[#123B70]">Suspicious URL (Optional)</label>
                  <input
                    type="text"
                    value={reportedUrl}
                    onChange={(e) => setReportedUrl(e.target.value)}
                    placeholder="http://..."
                    className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 font-mono text-xs"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block font-sans text-xs font-semibold text-[#123B70]">Pattern Description</label>
                <textarea
                  rows={3}
                  required
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Describe how the scam operated without including private bank/phone digits..."
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] p-3 font-serif text-sm"
                />
              </div>

              <div>
                <label className="mb-1 block font-sans text-xs font-semibold text-[#123B70]">Supporting Notes (Optional)</label>
                <input
                  type="text"
                  value={evidence}
                  onChange={(e) => setEvidence(e.target.value)}
                  placeholder="e.g. Scan ID TG-... or header observation"
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 font-sans text-sm"
                />
              </div>

              {submitMsg && (
                <div className="rounded-xl border border-green-200 bg-green-50 p-3 font-sans text-xs text-[#16A34A]">
                  {submitMsg}
                </div>
              )}
              {submitErr && (
                <div className="rounded-xl border border-red-200 bg-red-50 p-3 font-sans text-xs text-[#B91C1C]">
                  {submitErr}
                </div>
              )}

              <button
                type="submit"
                disabled={submitting}
                className="w-full rounded-xl bg-[#123B70] py-2.5 font-sans text-sm font-semibold text-white hover:bg-[#1E40AF] disabled:opacity-60"
              >
                {submitting ? 'Submitting...' : 'Submit Unverified Community Report'}
              </button>
            </form>
          )}
        </div>

        {/* Feed & Separate Advisories */}
        <div className="space-y-5 lg:col-span-7">
          {data?.status_summary && (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {Object.entries(data.status_summary).map(([st, cnt]: any) => (
                <div key={st} className="saas-card rounded-xl p-3 text-center">
                  <div className="font-sans text-[10px] font-bold uppercase text-[#64748B]">{st.replace('_', ' ')}</div>
                  <div className="mt-1 font-display text-xl font-bold text-[#123B70]">{cnt}</div>
                </div>
              ))}
            </div>
          )}

          <div className="saas-card rounded-2xl p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="flex items-center gap-2 font-display text-lg font-bold text-[#123B70]">
                <Filter className="h-4 w-4 text-[#2563EB]" />
                <span>Citizen-Submitted Community Reports</span>
              </h3>
            </div>

            <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
              <div className="relative">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-[#64748B]" />
                <input
                  type="text"
                  value={searchQ}
                  onChange={(e) => setSearchQ(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && loadReports()}
                  placeholder="Search reports..."
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] pl-9 pr-3 py-2 font-sans text-xs"
                />
              </div>
              <select
                value={filterCat}
                onChange={(e) => setFilterCat(e.target.value)}
                className="rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 font-sans text-xs"
              >
                <option value="ALL">All Categories</option>
                {CATEGORIES.map((c) => (
                  <option key={c.value} value={c.value}>{c.label}</option>
                ))}
              </select>
              <select
                value={filterStatus}
                onChange={(e) => setFilterStatus(e.target.value)}
                className="rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 font-sans text-xs"
              >
                <option value="ALL">All Statuses</option>
                <option value="unverified">Unverified</option>
                <option value="under_review">Under Review</option>
                <option value="verified">Verified</option>
                <option value="rejected">Rejected</option>
              </select>
            </div>

            {loading ? (
              <div className="flex items-center gap-2 py-6 font-sans text-xs text-[#475569]">
                <Loader2 className="h-4 w-4 animate-spin" /> Loading reports...
              </div>
            ) : !data?.community_reports?.length ? (
              <p className="font-serif text-sm text-[#64748B] py-4">No matching citizen reports yet.</p>
            ) : (
              <div className="space-y-3 max-h-[380px] overflow-y-auto pr-1">
                {data.community_reports.map((rep: any) => (
                  <div key={rep.id} className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4 space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-sans text-sm font-bold text-[#123B70]">
                        {rep.state_or_region}{rep.district ? ` (${rep.district})` : ''} • {rep.category}
                      </span>
                      <span className={`rounded-full border px-2.5 py-0.5 font-sans text-[11px] font-bold uppercase ${STATUS_BADGE[rep.verification_status] || ''}`}>
                        {rep.verification_status.replace('_', ' ')}
                      </span>
                    </div>
                    <p className="font-serif text-xs text-[#334155] leading-relaxed">{rep.description}</p>
                    {rep.reported_url && (
                      <div className="font-mono text-[11px] text-[#DC2626] break-all">Reported Indicator: {rep.reported_url}</div>
                    )}
                    <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#64748B]">
                      <span>ID: {rep.id} • Incident Date: {rep.incident_date}</span>
                      {isAdmin && (
                        <div className="flex gap-1.5">
                          <button type="button" onClick={() => handleModerate(rep.id, 'under_review')} className="rounded bg-blue-100 px-2 py-0.5 font-semibold text-[#1E40AF]">Review</button>
                          <button type="button" onClick={() => handleModerate(rep.id, 'verified')} className="rounded bg-green-100 px-2 py-0.5 font-semibold text-[#16A34A]">Verify</button>
                          <button type="button" onClick={() => handleModerate(rep.id, 'rejected')} className="rounded bg-red-100 px-2 py-0.5 font-semibold text-[#DC2626]">Reject</button>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {data?.verified_advisories?.length > 0 && (
            <div className="saas-card rounded-2xl p-5 space-y-3">
              <h3 className="flex items-center gap-2 font-display text-base font-bold text-[#123B70]">
                <CheckCircle2 className="h-4 w-4 text-[#16A34A]" />
                <span>Reference Advisories (Separate from Citizen Reports)</span>
              </h3>
              <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                {data.verified_advisories.slice(0, 4).map((adv: any) => (
                  <div key={adv.id} className="rounded-xl border border-[#BFDBFE] bg-[#EFF6FF]/60 p-3 text-xs">
                    <div className="flex items-center gap-1.5 font-sans font-bold text-[#123B70]">
                      <ShieldAlert className="h-3.5 w-3.5 text-[#2563EB]" />
                      <span>{adv.title}</span>
                    </div>
                    <p className="mt-1 font-serif text-[11px] text-[#475569]">{adv.state_or_region} — {adv.description}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
