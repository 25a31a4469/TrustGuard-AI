import React, { useState } from 'react';
import { CheckSquare, GraduationCap, Loader2, Upload } from 'lucide-react';
import { EvidencePanel } from '../components/EvidencePanel';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { VoiceInputButton } from '../components/VoiceInputButton';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';
import { ScanResponse } from '../types';

const CATEGORIES = [
  'Internships',
  'Placements',
  'Scholarships',
  'Admissions',
  'Government Jobs',
  'Online Courses',
];

export const StudentShieldPage: React.FC = () => {
  const { language, refreshAlerts } = useApp();
  const [category, setCategory] = useState('Internships');
  const [company, setCompany] = useState('');
  const [email, setEmail] = useState('');
  const [website, setWebsite] = useState('');
  const [text, setText] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [progress, setProgress] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [scan, setScan] = useState<ScanResponse | null>(null);

  const loadSample = () => {
    setCategory('Internships');
    setCompany('Infosys Campus Wing');
    setEmail('hr.infosysplacement@gmail.com');
    setWebsite('http://infosys-internship-portal.xyz/register');
    setText(
      'Congratulations! Direct selection with no interview for Rs 45,000 stipend internship! Pay refundable registration and laptop kit fee of Rs 1,499 today within 12 hours or your seat will be cancelled.'
    );
    setError('');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!text.trim() && !website.trim() && !file) {
      setError('Paste offer details, enter a portal URL, or upload an offer letter screenshot.');
      return;
    }
    setLoading(true);
    setError('');
    setProgress(0);
    try {
      const fd = new FormData();
      fd.append('category', category);
      if (company.trim()) fd.append('company_or_institution', company.trim());
      if (email.trim()) fd.append('recruiter_email', email.trim());
      if (website.trim()) fd.append('website_url', website.trim());
      if (text.trim()) fd.append('text', text.trim());
      if (file) fd.append('image', file);
      fd.append('language', language);
      const res = await api.scanStudentShield(fd, setProgress);
      setScan(res);
      await refreshAlerts();
    } catch (err: any) {
      setError(err.message || 'Student opportunity scan failed.');
    } finally {
      setLoading(false);
    }
  };

  const result = scan?.result;

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        title="StudentShield AI – Student Fraud Protection"
        subtitle="Protect students from fake internships, placement registration-fee traps, bogus scholarships, fraudulent college admission portals, and sham recruitment letters via multi-signal domain, email, OCR, and fraud pattern inspection."
        badge="Student Career & Scholarship Guard"
        visualKind="studentShield"
        Icon={GraduationCap}
        workflowSteps={[
          'Choose opportunity category (Internships, Placements, Scholarships, Govt Jobs, etc.).',
          'Paste offer message/recruiter email, add portal URL, or upload offer letter image.',
          'Review fee-trap flags, email domain mismatch, URL safety, and verification checklist.',
        ]}
        exampleInput="Infosys internship from gmail.com recruiter asking Rs 1,499 refundable fee on .xyz domain."
        exampleOutput="CRITICAL Alert: Flags upfront registration fee trap, free webmail impersonation, and lookalike domain."
        onTryExample={loadSample}
        tryExampleLabel="Load Fake Internship Example"
      />

      <form onSubmit={handleSubmit} className="saas-card rounded-2xl p-6 space-y-5">
        <div className="space-y-2">
          <label className="block font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
            Opportunity Category
          </label>
          <div className="flex flex-wrap gap-2">
            {CATEGORIES.map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setCategory(cat)}
                className={`rounded-xl border px-3.5 py-2 font-sans text-xs font-semibold transition ${
                  category === cat
                    ? 'border-[#123B70] bg-[#123B70] text-white'
                    : 'border-slate-200 bg-[#F8FAFC] text-[#334155] hover:bg-[#EFF6FF]'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div>
            <label className="mb-1 block font-sans text-xs font-semibold text-[#123B70]">Company / Institution</label>
            <input
              type="text"
              value={company}
              onChange={(e) => setCompany(e.target.value)}
              placeholder="e.g. TCS / AICTE / University"
              className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 font-sans text-sm text-[#172B4D]"
            />
          </div>
          <div>
            <label className="mb-1 block font-sans text-xs font-semibold text-[#123B70]">Recruiter Email</label>
            <input
              type="text"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="e.g. hr@company.com"
              className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 font-sans text-sm text-[#172B4D]"
            />
          </div>
          <div>
            <label className="mb-1 block font-sans text-xs font-semibold text-[#123B70]">Portal / Application URL</label>
            <input
              type="text"
              value={website}
              onChange={(e) => setWebsite(e.target.value)}
              placeholder="https://..."
              className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 font-mono text-xs text-[#172B4D]"
            />
          </div>
        </div>

        <div className="space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label className="font-sans text-xs font-bold uppercase tracking-wider text-[#123B70]">
              Offer Description / WhatsApp / Email Text
            </label>
            <VoiceInputButton onTranscript={(spoken) => setText((prev) => `${prev} ${spoken}`.trim())} />
          </div>
          <textarea
            rows={4}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Paste job offer message, fee request, exam notification, or scholarship text..."
            className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] p-3 font-serif text-sm text-[#172B4D]"
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-[#F8FAFC] p-3.5">
          <div className="flex items-center gap-2.5">
            <Upload className="h-4 w-4 text-[#2563EB]" />
            <span className="font-sans text-xs font-medium text-[#334155]">
              {file ? `Offer Letter / Screenshot: ${file.name}` : 'Optional: Upload Offer Letter Screenshot (.png, .jpg, .webp)'}
            </span>
          </div>
          <label className="cursor-pointer rounded-lg border border-[#BFDBFE] bg-white px-3 py-1.5 font-sans text-xs font-semibold text-[#123B70] hover:bg-[#DBEAFE]">
            Browse Image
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
          <span>{loading ? 'Inspecting Opportunity...' : `Verify ${category} Offer`}</span>
        </button>
      </form>

      {result?.verification_checklist && (
        <div className="saas-card rounded-2xl p-5 space-y-3">
          <h3 className="flex items-center gap-2 font-display text-base font-bold text-[#123B70]">
            <CheckSquare className="h-4 w-4 text-[#16A34A]" />
            <span>Student Verification Checklist ({result.category})</span>
          </h3>
          <ul className="space-y-2">
            {result.verification_checklist.map((item: string, i: number) => (
              <li key={i} className="flex items-start gap-2.5 font-serif text-sm text-[#334155]">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#2563EB]" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {scan && <EvidencePanel scan={scan} />}
    </div>
  );
};
