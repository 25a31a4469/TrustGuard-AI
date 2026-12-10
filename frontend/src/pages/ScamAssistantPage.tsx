import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Bot, Loader2, PhoneCall, Send, ShieldCheck } from 'lucide-react';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { RiskBadge } from '../components/RiskBadge';
import { VoiceInputButton } from '../components/VoiceInputButton';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';

interface ChatTurn {
  role: 'user' | 'assistant';
  text: string;
  liveScans?: any[];
  recommendedScanners?: { label: string; route: string }[];
  actionSteps?: string[];
  translationStatus?: string;
}

const QUICK_PROMPTS = [
  'Someone is asking for my OTP to cancel a transaction. What should I do?',
  'I clicked a suspicious bank KYC link. What should I do next?',
  'Is this internship asking Rs 1499 registration fee genuine?',
  'How can I identify a deepfake voice scam from a family number?',
  'Someone sent a QR code to receive OLX cashback. Is it safe?',
  'How do I protect my elderly parents from online scams?',
];

export const ScamAssistantPage: React.FC = () => {
  const { language } = useApp();
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [turns, setTurns] = useState<ChatTurn[]>([
    {
      role: 'assistant',
      text: 'Welcome to TrustGuard Assistant. Ask any cyber-safety question, paste a suspicious WhatsApp text, URL, UPI link, or internship message — I will analyze any submitted indicators using live TrustGuard detectors and guide you to protective next steps.',
      recommendedScanners: [
        { label: 'Multimodal Scanner', route: '/scanner' },
        { label: 'QR & UPI Scanner', route: '/qr-upi' },
      ],
    },
  ]);

  const sendMessage = async (msgText: string) => {
    const cleaned = msgText.trim();
    if (!cleaned || loading) return;
    setError('');
    const nextTurns: ChatTurn[] = [...turns, { role: 'user', text: cleaned }];
    setTurns(nextTurns);
    setInput('');
    setLoading(true);
    try {
      const res = await api.askAssistant({
        message: cleaned,
        language,
        history: nextTurns.slice(-6).map((t) => ({ role: t.role, text: t.text })),
      });
      setTurns([
        ...nextTurns,
        {
          role: 'assistant',
          text: res.reply,
          liveScans: res.live_scans || [],
          recommendedScanners: res.recommended_scanners || [],
          actionSteps: res.action_steps || [],
          translationStatus: res.translation_status,
        },
      ]);
    } catch (err: any) {
      setError(err.message || 'Assistant could not respond.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        title="TrustGuard Assistant – Cybersecurity AI Guide"
        subtitle="Ask scam questions by text or microphone across 7 Indian languages, automatically scan pasted URLs, UPI URIs, or job offers using connected TrustGuard detectors, and receive urgent fraud triage guidance."
        badge="Interactive Cyber Triage + Voice Input"
        visualKind="scamAssistant"
        Icon={Bot}
        workflowSteps={[
          'Ask a question or paste suspicious SMS/URL/UPI/offer details (text or voice mic).',
          'Assistant detects context & triggers relevant local phishing, QR, or StudentShield checks.',
          'Follow actionable guidance, emergency 1930 reporting links & recommended scanners.',
        ]}
      />

      <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 text-xs font-sans text-[#991B1B]">
          <PhoneCall className="h-4 w-4 shrink-0 text-[#DC2626]" />
          <span>
            <strong>Active Financial Fraud Emergency:</strong> Freeze bank card/UPI immediately, dial <strong>1930</strong> (India National Cyber Crime Helpline), or file at <strong>cybercrime.gov.in</strong>.
          </span>
        </div>
      </div>

      {/* Quick Prompt Chips */}
      <div className="flex flex-wrap gap-2">
        {QUICK_PROMPTS.map((q) => (
          <button
            key={q}
            type="button"
            onClick={() => sendMessage(q)}
            className="rounded-xl border border-[#BFDBFE] bg-white px-3 py-1.5 font-sans text-xs font-medium text-[#123B70] transition hover:bg-[#EFF6FF]"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Conversation Container */}
      <div className="saas-card rounded-2xl p-5 space-y-4">
        <div className="max-h-[460px] space-y-4 overflow-y-auto pr-1">
          {turns.map((turn, idx) => (
            <div
              key={idx}
              className={`rounded-2xl p-4 ${
                turn.role === 'user'
                  ? 'ml-auto max-w-2xl bg-[#123B70] text-white'
                  : 'mr-auto max-w-3xl border border-slate-200 bg-[#F8FAFC] text-[#172B4D]'
              }`}
            >
              <div className="mb-1 flex items-center justify-between gap-2 font-sans text-[11px] font-bold uppercase tracking-wider opacity-80">
                <span>{turn.role === 'user' ? 'You' : 'TrustGuard Assistant'}</span>
                {turn.translationStatus && turn.translationStatus !== 'native_english' && (
                  <span className="rounded bg-white/80 px-2 py-0.5 text-[10px] text-[#123B70]">
                    {turn.translationStatus}
                  </span>
                )}
              </div>

              <div className="whitespace-pre-line font-serif text-sm leading-relaxed">{turn.text}</div>

              {turn.liveScans && turn.liveScans.length > 0 && (
                <div className="mt-3 space-y-2 border-t border-slate-200 pt-3">
                  <div className="font-sans text-[11px] font-bold uppercase text-[#2563EB]">
                    Live Connected Detector Findings
                  </div>
                  {turn.liveScans.map((ls, i) => (
                    <div key={i} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#BFDBFE] bg-white p-3 text-xs">
                      <div>
                        <span className="font-sans font-bold text-[#123B70]">{ls.module}: </span>
                        <span className="font-serif text-[#334155]">{ls.summary}</span>
                      </div>
                      <RiskBadge level={ls.risk_level} score={ls.risk_score} />
                    </div>
                  ))}
                </div>
              )}

              {turn.actionSteps && turn.actionSteps.length > 0 && (
                <ul className="mt-3 space-y-1 border-t border-slate-200 pt-3 font-sans text-xs text-[#334155]">
                  {turn.actionSteps.map((step, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#16A34A]" />
                      <span>{step}</span>
                    </li>
                  ))}
                </ul>
              )}

              {turn.recommendedScanners && turn.recommendedScanners.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2">
                  {turn.recommendedScanners.map((sc, i) => (
                    <Link
                      key={i}
                      to={sc.route}
                      className="inline-flex items-center gap-1 rounded-lg bg-[#EFF6FF] border border-[#BFDBFE] px-2.5 py-1 font-sans text-xs font-semibold text-[#123B70] hover:bg-[#DBEAFE]"
                    >
                      <span>Open {sc.label}</span>
                      <ArrowRight className="h-3 w-3" />
                    </Link>
                  ))}
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="flex items-center gap-2 font-sans text-xs text-[#475569]">
              <Loader2 className="h-4 w-4 animate-spin text-[#2563EB]" />
              <span>Analyzing question and running relevant detectors...</span>
            </div>
          )}
        </div>

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 font-sans text-xs text-[#B91C1C]">
            {error}
          </div>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage(input);
          }}
          className="space-y-3 border-t border-slate-200 pt-4"
        >
          <VoiceInputButton onTranscript={(spoken) => setInput((p) => `${p} ${spoken}`.trim())} />
          <div className="flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a cyber safety question or paste a suspicious URL / message..."
              className="flex-1 rounded-xl border border-slate-200 bg-[#F8FAFC] px-4 py-2.5 font-sans text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#123B70] px-5 py-2.5 font-sans text-sm font-semibold text-white hover:bg-[#1E40AF] disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              <span>Send</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
