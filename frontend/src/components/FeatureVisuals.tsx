import React from 'react';

export type FeatureVisualKey =
  | 'multimodal'
  | 'fakeNews'
  | 'deepfakeAudio'
  | 'phishing'
  | 'scamChat'
  | 'documentVerifier'
  | 'regionalAi'
  | 'evidence'
  | 'familySafety'
  | 'threatMap'
  | 'deepfakeImage'
  | 'deepfakeVideo'
  | 'qrUpi'
  | 'factChecker'
  | 'studentShield'
  | 'scamAssistant'
  | 'communityReports'
  | 'brandGuard'
  | 'modelEval'
  | 'apiHealth';

export const FeatureVisual: React.FC<{ kind: FeatureVisualKey; className?: string }> = ({
  kind,
  className = 'w-full h-48',
}) => {
  switch (kind) {
    case 'multimodal':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="Multimodal Threat Convergence Diagram">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          {/* 4 Input Nodes */}
          {[
            { y: 20, label: 'TEXT / SMS', sub: 'NLP Intent', color: '#2563EB' },
            { y: 68, label: 'AUDIO CLIP', sub: 'Librosa DSP', color: '#123B70' },
            { y: 116, label: 'SCREENSHOT', sub: 'OCR + ELA', color: '#2563EB' },
            { y: 164, label: 'SUSPECT URL', sub: 'TLS + Brand', color: '#123B70' },
          ].map((item) => (
            <g key={item.label}>
              <rect x="16" y={item.y} width="112" height="36" rx="8" fill="#FFFFFF" stroke="#BFDBFE" strokeWidth="1.5" />
              <circle cx="30" cy={item.y + 18} r="5" fill={item.color} />
              <text x="42" y={item.y + 15} fontSize="9.5" fontWeight="700" fill="#172B4D">{item.label}</text>
              <text x="42" y={item.y + 27} fontSize="8" fill="#64748B">{item.sub}</text>
              <path d={`M128 ${item.y + 18} C165 ${item.y + 18}, 168 110, 198 110`} fill="none" stroke="#3B82F6" strokeWidth="1.8" strokeDasharray="4 2" />
            </g>
          ))}
          {/* Central Fusion Engine */}
          <rect x="198" y="62" width="102" height="96" rx="14" fill="#123B70" />
          <path d="M249 76 L269 85 V103 C269 116 260 126 249 131 C238 126 229 116 229 103 V85 Z" fill="#2563EB" stroke="#DBEAFE" strokeWidth="1.5" />
          <path d="M242 103 L247 108 L257 96" fill="none" stroke="#FFFFFF" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
          <text x="249" y="146" textAnchor="middle" fontSize="9" fontWeight="700" fill="#FFFFFF">AI FUSION CORE</text>
          {/* Arrow to Unified Report */}
          <line x1="300" y1="110" x2="322" y2="110" stroke="#123B70" strokeWidth="2" />
          <polygon points="321,106 329,110 321,114" fill="#123B70" />
          {/* Output Card */}
          <rect x="330" y="64" width="76" height="92" rx="10" fill="#FFFFFF" stroke="#93C5FD" strokeWidth="1.5" />
          <rect x="338" y="75" width="60" height="14" rx="4" fill="#FEE2E2" />
          <text x="368" y="85" textAnchor="middle" fontSize="8" fontWeight="700" fill="#DC2626">RISK SCORE</text>
          <rect x="338" y="96" width="60" height="8" rx="3" fill="#DBEAFE" />
          <rect x="338" y="110" width="48" height="8" rx="3" fill="#E2E8F0" />
          <rect x="338" y="124" width="54" height="8" rx="3" fill="#E2E8F0" />
          <text x="368" y="147" textAnchor="middle" fontSize="8" fontWeight="700" fill="#123B70">XAI REPORT</text>
        </svg>
      );

    case 'fakeNews':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="AI examining suspicious news article">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          <rect x="28" y="22" width="220" height="176" rx="10" fill="#FFFFFF" stroke="#CBD5E1" strokeWidth="1.5" />
          <rect x="44" y="36" width="90" height="12" rx="3" fill="#123B70" />
          <text x="89" y="45" textAnchor="middle" fontSize="7.5" fontWeight="700" fill="#FFFFFF">DIGITAL NEWS CLAIM</text>
          {/* Suspicious Highlighted Headline */}
          <rect x="44" y="58" width="188" height="26" rx="5" fill="#FEF3C7" stroke="#D97706" strokeWidth="1.2" />
          <rect x="52" y="65" width="150" height="5" rx="2" fill="#B45309" />
          <rect x="52" y="74" width="110" height="4" rx="2" fill="#D97706" />
          {/* Neutral lines */}
          <rect x="44" y="96" width="188" height="6" rx="2" fill="#CBD5E1" />
          <rect x="44" y="108" width="166" height="6" rx="2" fill="#CBD5E1" />
          {/* Flagged Sentence */}
          <rect x="44" y="124" width="188" height="24" rx="5" fill="#FEE2E2" stroke="#DC2626" strokeWidth="1.2" />
          <rect x="52" y="131" width="168" height="5" rx="2" fill="#DC2626" />
          <rect x="52" y="140" width="120" height="4" rx="2" fill="#EF4444" />
          <rect x="44" y="158" width="140" height="6" rx="2" fill="#E2E8F0" />
          <rect x="44" y="170" width="115" height="6" rx="2" fill="#E2E8F0" />
          {/* AI Scanner Lens & Callouts */}
          <circle cx="290" cy="86" r="38" fill="#FFFFFF" stroke="#2563EB" strokeWidth="3" />
          <line x1="316" y1="114" x2="338" y2="136" stroke="#123B70" strokeWidth="5" strokeLinecap="round" />
          <text x="290" y="83" textAnchor="middle" fontSize="10" fontWeight="700" fill="#123B70">NLP</text>
          <text x="290" y="96" textAnchor="middle" fontSize="8" fill="#2563EB">TF-IDF + Rules</text>
          <rect x="266" y="144" width="132" height="52" rx="8" fill="#123B70" />
          <text x="278" y="163" fontSize="8.5" fontWeight="700" fill="#DBEAFE">CLAIM CHECK</text>
          <text x="278" y="177" fontSize="8" fill="#FFFFFF">Urgency &amp; Unsourced</text>
          <text x="278" y="188" fontSize="8" fill="#93C5FD">Needs Verification</text>
        </svg>
      );

    case 'deepfakeAudio':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="Natural vs synthetic audio waveform analysis">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          {/* Natural Wave Panel */}
          <rect x="20" y="20" width="380" height="78" rx="10" fill="#FFFFFF" stroke="#BFDBFE" strokeWidth="1.5" />
          <text x="34" y="38" fontSize="9" fontWeight="700" fill="#16A34A">NATURAL SPEECH CONTOUR (ORGANIC PITCH VARIATION)</text>
          <path d="M34 68 Q55 42 76 68 T118 68 T160 66 T202 69 T244 64 T286 70 T328 65 T370 68" fill="none" stroke="#16A34A" strokeWidth="2.5" />
          <path d="M34 68 Q55 86 76 68 T118 68 T160 72 T202 66 T244 74 T286 66 T328 73 T370 68" fill="none" stroke="#2563EB" strokeWidth="1.5" opacity="0.55" />
          {/* Synthetic Wave Panel */}
          <rect x="20" y="112" width="380" height="88" rx="10" fill="#FFFFFF" stroke="#FECACA" strokeWidth="1.5" />
          <text x="34" y="130" fontSize="9" fontWeight="700" fill="#DC2626">SYNTHETIC / VOCODER INDICATORS (FLATNESS &amp; SMOOTHING)</text>
          {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17].map((i) => (
            <rect
              key={i}
              x={36 + i * 19}
              y={152 - ((i % 3) * 4 + 8)}
              width="10"
              height={((i % 3) * 8 + 16)}
              rx="3"
              fill={i % 4 === 0 ? '#DC2626' : '#2563EB'}
              opacity={0.82}
            />
          ))}
          <rect x="275" y="176" width="114" height="16" rx="4" fill="#123B70" />
          <text x="332" y="187" textAnchor="middle" fontSize="7.5" fontWeight="700" fill="#FFFFFF">MFCC • YIN PITCH • STT</text>
        </svg>
      );

    case 'phishing':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="Suspicious website inspected by security shield">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          {/* Browser Frame */}
          <rect x="22" y="24" width="250" height="172" rx="10" fill="#FFFFFF" stroke="#CBD5E1" strokeWidth="1.5" />
          <rect x="22" y="24" width="250" height="28" rx="10" fill="#123B70" />
          <circle cx="38" cy="38" r="4" fill="#EF4444" />
          <circle cx="51" cy="38" r="4" fill="#F59E0B" />
          <circle cx="64" cy="38" r="4" fill="#22C55E" />
          {/* Fake URL bar */}
          <rect x="34" y="62" width="226" height="24" rx="6" fill="#FEE2E2" stroke="#DC2626" strokeWidth="1.2" />
          <text x="44" y="77" fontSize="9" fontWeight="700" fill="#DC2626">http://sbi-kyc-verify.xyz/otp</text>
          {/* Fake Login Form */}
          <rect x="44" y="98" width="206" height="22" rx="5" fill="#F1F5F9" stroke="#CBD5E1" />
          <rect x="44" y="128" width="206" height="22" rx="5" fill="#F1F5F9" stroke="#CBD5E1" />
          <rect x="44" y="160" width="110" height="22" rx="5" fill="#DC2626" />
          <text x="99" y="174" textAnchor="middle" fontSize="8.5" fontWeight="700" fill="#FFFFFF">FAKE LOGIN TRAP</text>
          {/* Shield Inspection */}
          <path d="M342 36 L388 54 V96 C388 128 368 154 342 166 C316 154 296 128 296 96 V54 Z" fill="#123B70" stroke="#2563EB" strokeWidth="2.5" />
          <text x="342" y="90" textAnchor="middle" fontSize="9" fontWeight="700" fill="#DBEAFE">SAFE</text>
          <text x="342" y="104" textAnchor="middle" fontSize="9" fontWeight="700" fill="#FFFFFF">SCAN</text>
          <text x="342" y="122" textAnchor="middle" fontSize="7.5" fill="#93C5FD">TLS • IDN</text>
          <line x1="272" y1="74" x2="296" y2="86" stroke="#2563EB" strokeWidth="2" strokeDasharray="4 2" />
          <rect x="288" y="176" width="110" height="22" rx="6" fill="#FFFFFF" stroke="#93C5FD" />
          <text x="343" y="190" textAnchor="middle" fontSize="8" fontWeight="700" fill="#123B70">TYPOSQUAT BLOCKED</text>
        </svg>
      );

    case 'scamChat':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="Smartphone chat with highlighted scam messages">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          {/* Phone Outline */}
          <rect x="34" y="16" width="184" height="188" rx="18" fill="#123B70" />
          <rect x="44" y="28" width="164" height="164" rx="10" fill="#F8FAFC" />
          {/* Safe Bubble */}
          <rect x="54" y="40" width="110" height="26" rx="8" fill="#DCFCE7" stroke="#16A34A" strokeWidth="1" />
          <text x="62" y="56" fontSize="8" fontWeight="600" fill="#166534">Good morning, update?</text>
          {/* Red Scam Bubble 1 */}
          <rect x="54" y="76" width="144" height="44" rx="8" fill="#FEE2E2" stroke="#DC2626" strokeWidth="1.4" />
          <text x="62" y="92" fontSize="8" fontWeight="700" fill="#991B1B">Account blocked today!</text>
          <text x="62" y="106" fontSize="8" fill="#DC2626">Share 6-digit OTP now.</text>
          {/* Red Scam Bubble 2 */}
          <rect x="54" y="128" width="144" height="32" rx="8" fill="#FEF3C7" stroke="#D97706" strokeWidth="1.2" />
          <text x="62" y="147" fontSize="8" fontWeight="700" fill="#92400E">Click link within 10 min</text>
          {/* Analysis Tags */}
          {[
            { y: 42, label: 'SAFE MESSAGE', bg: '#DCFCE7', fg: '#16A34A' },
            { y: 84, label: 'OTP HARVESTING', bg: '#FEE2E2', fg: '#DC2626' },
            { y: 126, label: 'URGENCY PRESSURE', bg: '#FEF3C7', fg: '#D97706' },
            { y: 168, label: 'BANK IMPERSONATION', bg: '#DBEAFE', fg: '#123B70' },
          ].map((tag) => (
            <g key={tag.label}>
              <rect x="242" y={tag.y} width="154" height="28" rx="7" fill={tag.bg} stroke={tag.fg} strokeWidth="1.1" />
              <text x="319" y={tag.y + 17} textAnchor="middle" fontSize="8.5" fontWeight="700" fill={tag.fg}>{tag.label}</text>
            </g>
          ))}
        </svg>
      );

    case 'documentVerifier':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="Digital forensic scanner examining transaction receipt">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          <rect x="34" y="20" width="196" height="180" rx="10" fill="#FFFFFF" stroke="#CBD5E1" strokeWidth="1.5" />
          <rect x="34" y="20" width="196" height="32" rx="10" fill="#123B70" />
          <text x="132" y="40" textAnchor="middle" fontSize="9.5" fontWeight="700" fill="#FFFFFF">PAYMENT RECEIPT</text>
          <text x="52" y="74" fontSize="9" fontWeight="700" fill="#172B4D">Amount: INR 25,000</text>
          <rect x="48" y="84" width="168" height="22" rx="4" fill="#FEF3C7" stroke="#D97706" />
          <text x="56" y="98" fontSize="8.5" fontWeight="700" fill="#92400E">ELA Anomaly Zone (Digit Edit)</text>
          <text x="52" y="126" fontSize="8.5" fill="#475569">UTR: 12-Digit Check</text>
          <text x="52" y="144" fontSize="8.5" fill="#475569">EXIF Software: Scanned</text>
          <rect x="48" y="160" width="168" height="24" rx="6" fill="#DBEAFE" />
          <text x="132" y="175" textAnchor="middle" fontSize="8" fontWeight="700" fill="#123B70">VERIFY IN BANK APP</text>
          {/* Forensic Lens */}
          <circle cx="305" cy="92" r="46" fill="#FFFFFF" stroke="#2563EB" strokeWidth="3" />
          <line x1="338" y1="125" x2="372" y2="158" stroke="#123B70" strokeWidth="6" strokeLinecap="round" />
          <text x="305" y="88" textAnchor="middle" fontSize="9.5" fontWeight="700" fill="#123B70">OCR + ELA</text>
          <text x="305" y="102" textAnchor="middle" fontSize="8" fill="#2563EB">EXIF FORENSICS</text>
          <rect x="252" y="168" width="144" height="26" rx="6" fill="#123B70" />
          <text x="324" y="184" textAnchor="middle" fontSize="8" fontWeight="700" fill="#FFFFFF">PIXEL &amp; METADATA CHECK</text>
        </svg>
      );

    case 'regionalAi':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="Indian scripts connected to multilingual AI processor">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          {[
            { x: 20, y: 24, text: 'हिन्दी (Hindi)' },
            { x: 20, y: 68, text: 'తెలుగు (Telugu)' },
            { x: 20, y: 112, text: 'தமிழ் (Tamil)' },
            { x: 20, y: 156, text: 'ಕನ್ನಡ • മലയാളം • বাংলা' },
          ].map((b) => (
            <g key={b.text}>
              <rect x={b.x} y={b.y} width="148" height="34" rx="8" fill="#FFFFFF" stroke="#93C5FD" strokeWidth="1.4" />
              <text x={b.x + 74} y={b.y + 21} textAnchor="middle" fontSize="9.5" fontWeight="700" fill="#123B70">{b.text}</text>
              <line x1={b.x + 148} y1={b.y + 17} x2="212" y2="110" stroke="#2563EB" strokeWidth="1.5" strokeDasharray="3 2" />
            </g>
          ))}
          <rect x="212" y="64" width="94" height="92" rx="14" fill="#123B70" />
          <text x="259" y="102" textAnchor="middle" fontSize="10" fontWeight="700" fill="#FFFFFF">7-LANG</text>
          <text x="259" y="117" textAnchor="middle" fontSize="9" fill="#DBEAFE">NLP + VOICE</text>
          <text x="259" y="132" textAnchor="middle" fontSize="8" fill="#93C5FD">ENGINE</text>
          <line x1="306" y1="110" x2="328" y2="110" stroke="#123B70" strokeWidth="2" />
          <rect x="328" y="68" width="76" height="84" rx="10" fill="#FFFFFF" stroke="#16A34A" strokeWidth="1.5" />
          <text x="366" y="96" textAnchor="middle" fontSize="8.5" fontWeight="700" fill="#123B70">NATIVE</text>
          <text x="366" y="110" textAnchor="middle" fontSize="8.5" fontWeight="700" fill="#16A34A">WARNING</text>
          <text x="366" y="126" textAnchor="middle" fontSize="7.5" fill="#475569">+ Audio Guide</text>
        </svg>
      );

    case 'evidence':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="Explainable AI system highlighting suspicious evidence">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          <rect x="22" y="22" width="180" height="176" rx="10" fill="#FFFFFF" stroke="#CBD5E1" strokeWidth="1.5" />
          <text x="36" y="42" fontSize="9" fontWeight="700" fill="#123B70">TRIGGER EVIDENCE WEIGHTS</text>
          {[
            { y: 58, lbl: 'Brand Typosquat', w: 120, c: '#DC2626' },
            { y: 92, lbl: 'OTP Urgency Cue', w: 96, c: '#D97706' },
            { y: 126, lbl: 'TLS / Metadata', w: 72, c: '#2563EB' },
            { y: 160, lbl: 'Signal Confidence', w: 132, c: '#16A34A' },
          ].map((bar) => (
            <g key={bar.lbl}>
              <text x="36" y={bar.y} fontSize="8" fontWeight="600" fill="#172B4D">{bar.lbl}</text>
              <rect x="36" y={bar.y + 6} width="150" height="8" rx="4" fill="#E2E8F0" />
              <rect x="36" y={bar.y + 6} width={bar.w} height="8" rx="4" fill={bar.c} />
            </g>
          ))}
          <rect x="222" y="22" width="176" height="82" rx="10" fill="#123B70" />
          <text x="236" y="44" fontSize="9" fontWeight="700" fill="#DBEAFE">CONFIDENCE VS RISK</text>
          <text x="236" y="62" fontSize="8" fill="#FFFFFF">Separates signal clarity</text>
          <text x="236" y="76" fontSize="8" fill="#93C5FD">from fraud probability.</text>
          <rect x="222" y="116" width="176" height="82" rx="10" fill="#FFFFFF" stroke="#F59E0B" strokeWidth="1.5" />
          <text x="236" y="138" fontSize="9" fontWeight="700" fill="#B45309">VERIFICATION GAPS</text>
          <text x="236" y="156" fontSize="8" fill="#475569">Lists unverified facts &amp;</text>
          <text x="236" y="170" fontSize="8" fill="#475569">next protective steps.</text>
        </svg>
      );

    case 'familySafety':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="Family protected by digital security shield">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          {/* Protective Dome */}
          <path d="M55 182 C55 72, 235 72, 235 182 Z" fill="#DBEAFE" stroke="#2563EB" strokeWidth="2.5" />
          {/* Stylized Family Figures */}
          {[
            { cx: 105, cy: 118, r: 12, h: 36, c: '#123B70' },
            { cx: 145, cy: 112, r: 14, h: 42, c: '#2563EB' },
            { cx: 185, cy: 122, r: 11, h: 32, c: '#123B70' },
          ].map((p, idx) => (
            <g key={idx}>
              <circle cx={p.cx} cy={p.cy} r={p.r} fill={p.c} />
              <rect x={p.cx - p.r} y={p.cy + p.r + 4} width={p.r * 2} height={p.h} rx="8" fill={p.c} />
            </g>
          ))}
          {/* Safety Checklist Cards */}
          <rect x="256" y="34" width="144" height="44" rx="9" fill="#FFFFFF" stroke="#93C5FD" strokeWidth="1.4" />
          <text x="270" y="53" fontSize="8.5" fontWeight="700" fill="#123B70">SIMPLE LARGE MODE</text>
          <text x="270" y="67" fontSize="7.5" fill="#475569">Senior-friendly interface</text>
          <rect x="256" y="88" width="144" height="44" rx="9" fill="#FFFFFF" stroke="#93C5FD" strokeWidth="1.4" />
          <text x="270" y="107" fontSize="8.5" fontWeight="700" fill="#2563EB">VOICE GUIDANCE</text>
          <text x="270" y="121" fontSize="7.5" fill="#475569">Telugu, Hindi &amp; regional</text>
          <rect x="256" y="142" width="144" height="44" rx="9" fill="#123B70" />
          <text x="270" y="161" fontSize="8.5" fontWeight="700" fill="#FFFFFF">HELPLINE: 1930</text>
          <text x="270" y="175" fontSize="7.5" fill="#DBEAFE">Manual check only (Private)</text>
        </svg>
      );

    case 'threatMap':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="Interactive India map with cyber threat indicators">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          {/* Simplified India Silhouette */}
          <path
            d="M150 22 L175 28 L188 48 L210 62 L238 66 L252 84 L228 96 L212 118 L194 146 L166 196 L148 164 L134 128 L112 96 L118 68 L138 42 Z"
            fill="#FFFFFF"
            stroke="#123B70"
            strokeWidth="2"
          />
          {/* Threat Nodes */}
          {[
            { x: 162, y: 58, c: '#DC2626' },
            { x: 140, y: 98, c: '#2563EB' },
            { x: 170, y: 126, c: '#D97706' },
            { x: 160, y: 152, c: '#123B70' },
            { x: 204, y: 96, c: '#2563EB' },
          ].map((pt, idx) => (
            <g key={idx}>
              <circle cx={pt.x} cy={pt.y} r="9" fill={pt.c} opacity="0.22" />
              <circle cx={pt.x} cy={pt.y} r="4.5" fill={pt.c} />
            </g>
          ))}
          <rect x="274" y="34" width="128" height="44" rx="9" fill="#FFFFFF" stroke="#93C5FD" strokeWidth="1.4" />
          <text x="288" y="53" fontSize="8.5" fontWeight="700" fill="#123B70">OPENSTREETMAP</text>
          <text x="288" y="67" fontSize="7.5" fill="#475569">No API Key Required</text>
          <rect x="274" y="88" width="128" height="44" rx="9" fill="#FFFFFF" stroke="#93C5FD" strokeWidth="1.4" />
          <text x="288" y="107" fontSize="8.5" fontWeight="700" fill="#2563EB">STATE BOUNDARIES</text>
          <text x="288" y="121" fontSize="7.5" fill="#475569">Real database density</text>
          <rect x="274" y="142" width="128" height="44" rx="9" fill="#123B70" />
          <text x="288" y="161" fontSize="8.5" fontWeight="700" fill="#FFFFFF">SOURCE LABELS</text>
          <text x="288" y="175" fontSize="7.5" fill="#DBEAFE">Reference vs Unverified</text>
        </svg>
      );

    case 'deepfakeImage':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="Deepfake Image Forensics ELA and YuNet face inspection">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          <rect x="24" y="24" width="160" height="172" rx="12" fill="#FFFFFF" stroke="#93C5FD" strokeWidth="1.6" />
          <circle cx="104" cy="92" r="34" fill="#DBEAFE" stroke="#2563EB" strokeWidth="1.8" strokeDasharray="5 3" />
          <circle cx="92" cy="86" r="3.5" fill="#123B70" />
          <circle cx="116" cy="86" r="3.5" fill="#123B70" />
          <path d="M92 104 Q104 112 116 104" stroke="#123B70" strokeWidth="2" fill="none" />
          <rect x="64" y="54" width="80" height="80" rx="6" fill="none" stroke="#DC2626" strokeWidth="1.8" />
          <text x="38" y="158" fontSize="8" fontWeight="700" fill="#DC2626">FACE LANDMARKS + ELA</text>
          <text x="38" y="174" fontSize="7.5" fill="#475569">4x4 Spatial Noise Grid</text>
          <path d="M192 110 H226" stroke="#2563EB" strokeWidth="2.2" strokeDasharray="4 3" />
          {[
            { y: 28, title: '2D-FFT SPECTRUM', sub: 'Radial frequency falloff' },
            { y: 88, title: 'EXIF & C2PA TAGS', sub: 'AI generator signatures' },
            { y: 148, title: 'SHAP EXPLAINER', sub: 'RandomForest attribution' },
          ].map((b, i) => (
            <g key={i}>
              <rect x="232" y={b.y} width="164" height="46" rx="10" fill={i === 2 ? '#123B70' : '#FFFFFF'} stroke="#93C5FD" strokeWidth="1.4" />
              <text x="246" y={b.y + 19} fontSize="8.5" fontWeight="700" fill={i === 2 ? '#FFFFFF' : '#123B70'}>{b.title}</text>
              <text x="246" y={b.y + 34} fontSize="7.5" fill={i === 2 ? '#DBEAFE' : '#475569'}>{b.sub}</text>
            </g>
          ))}
        </svg>
      );

    case 'deepfakeVideo':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="Deepfake Video Keyframe Timeline and AV Sync Pipeline">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          {[0, 1, 2, 3].map((idx) => (
            <g key={idx}>
              <rect x={24 + idx * 94} y="24" width="84" height="68" rx="8" fill="#FFFFFF" stroke={idx === 2 ? '#DC2626' : '#93C5FD'} strokeWidth="2" />
              <circle cx={66 + idx * 94} cy="52" r="14" fill={idx === 2 ? '#FEE2E2' : '#DBEAFE'} stroke={idx === 2 ? '#DC2626' : '#2563EB'} strokeWidth="1.5" />
              <text x={32 + idx * 94} y="82" fontSize="7.5" fontWeight="700" fill={idx === 2 ? '#DC2626' : '#123B70'}>
                t={idx * 2}s {idx === 2 ? 'FLAG' : 'OK'}
              </text>
            </g>
          ))}
          <rect x="24" y="108" width="372" height="10" rx="5" fill="#CBD5E1" />
          <rect x="206" y="106" width="54" height="14" rx="5" fill="#DC2626" />
          <rect x="24" y="136" width="180" height="60" rx="10" fill="#FFFFFF" stroke="#93C5FD" strokeWidth="1.4" />
          <text x="38" y="158" fontSize="8.5" fontWeight="700" fill="#123B70">TEMPORAL &amp; FACIAL</text>
          <text x="38" y="174" fontSize="7.5" fill="#475569">Face jitter + inter-frame diff</text>
          <rect x="216" y="136" width="180" height="60" rx="10" fill="#123B70" />
          <text x="230" y="158" fontSize="8.5" fontWeight="700" fill="#FFFFFF">PYAV AUDIO SYNC</text>
          <text x="230" y="174" fontSize="7.5" fill="#DBEAFE">RMS speech vs motion alignment</text>
        </svg>
      );

    case 'qrUpi':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="QR Code Decoder and UPI Payment Safety Inspection">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          <rect x="24" y="26" width="150" height="168" rx="12" fill="#FFFFFF" stroke="#2563EB" strokeWidth="1.8" />
          <rect x="44" y="46" width="34" height="34" rx="4" fill="none" stroke="#123B70" strokeWidth="4" />
          <rect x="54" y="56" width="14" height="14" fill="#123B70" />
          <rect x="120" y="46" width="34" height="34" rx="4" fill="none" stroke="#123B70" strokeWidth="4" />
          <rect x="130" y="56" width="14" height="14" fill="#123B70" />
          <rect x="44" y="122" width="34" height="34" rx="4" fill="none" stroke="#123B70" strokeWidth="4" />
          <rect x="54" y="132" width="14" height="14" fill="#123B70" />
          <rect x="94" y="96" width="60" height="14" rx="3" fill="#DBEAFE" />
          <line x1="32" y1="104" x2="166" y2="104" stroke="#DC2626" strokeWidth="2" />
          <text x="44" y="178" fontSize="7.5" fontWeight="700" fill="#123B70">READ-ONLY QR DECODE</text>
          <path d="M180 110 H212" stroke="#2563EB" strokeWidth="2.2" />
          <rect x="218" y="26" width="178" height="168" rx="12" fill="#123B70" />
          <text x="234" y="52" fontSize="9" fontWeight="700" fill="#DBEAFE">UPI URI PARSER</text>
          <text x="234" y="74" fontSize="8" fill="#FFFFFF">pa: payee@handle check</text>
          <text x="234" y="92" fontSize="8" fill="#FFFFFF">am: suspicious amount check</text>
          <text x="234" y="110" fontSize="8" fill="#FFFFFF">tn: cashback / refund lure</text>
          <rect x="234" y="130" width="146" height="44" rx="8" fill="#FFFFFF" />
          <text x="244" y="149" fontSize="8" fontWeight="700" fill="#DC2626">ZERO AUTO-PAYMENT</text>
          <text x="244" y="163" fontSize="7" fill="#475569">Never launches upi:// intents</text>
        </svg>
      );

    case 'factChecker':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="Evidence-based AI Fact Verification Workflow">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          <rect x="20" y="28" width="120" height="164" rx="10" fill="#FFFFFF" stroke="#93C5FD" strokeWidth="1.6" />
          <text x="32" y="52" fontSize="8.5" fontWeight="700" fill="#123B70">EXTRACTED CLAIMS</text>
          <rect x="32" y="64" width="96" height="22" rx="5" fill="#DBEAFE" />
          <text x="38" y="79" fontSize="7.5" fill="#123B70">Entities &amp; Dates</text>
          <rect x="32" y="96" width="96" height="22" rx="5" fill="#FEE2E2" />
          <text x="38" y="111" fontSize="7.5" fill="#B91C1C">Numeric Figures</text>
          <rect x="32" y="128" width="96" height="44" rx="6" fill="#F8FAFC" stroke="#E2E8F0" />
          <text x="38" y="148" fontSize="7.5" fill="#475569">No fake URLs invented</text>
          <path d="M146 110 H174" stroke="#2563EB" strokeWidth="2.2" />
          <rect x="180" y="28" width="106" height="164" rx="10" fill="#123B70" />
          <text x="192" y="54" fontSize="8.5" fontWeight="700" fill="#FFFFFF">EVIDENCE SEARCH</text>
          <text x="192" y="76" fontSize="7.5" fill="#DBEAFE">Wikipedia OpenSearch</text>
          <text x="192" y="94" fontSize="7.5" fill="#DBEAFE">DuckDuckGo API</text>
          <text x="192" y="112" fontSize="7.5" fill="#93C5FD">Official .gov priority</text>
          <rect x="298" y="28" width="102" height="164" rx="10" fill="#FFFFFF" stroke="#16A34A" strokeWidth="1.6" />
          <text x="310" y="52" fontSize="8.5" fontWeight="700" fill="#16A34A">VERDICTS</text>
          <text x="310" y="74" fontSize="7.5" fill="#16A34A">Supported</text>
          <text x="310" y="94" fontSize="7.5" fill="#DC2626">Contradicted</text>
          <text x="310" y="114" fontSize="7.5" fill="#D97706">Partially Supported</text>
          <text x="310" y="134" fontSize="7.5" fill="#475569">Insufficient Evidence</text>
          <text x="310" y="154" fontSize="7.5" fill="#475569">Outdated Claim</text>
        </svg>
      );

    case 'studentShield':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="StudentShield AI protecting students from fake internships and scholarships">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          <path d="M90 36 L146 62 L90 88 L34 62 Z" fill="#123B70" />
          <rect x="64" y="84" width="52" height="16" rx="4" fill="#2563EB" />
          <text x="32" y="128" fontSize="9" fontWeight="700" fill="#123B70">STUDENTSHIELD AI</text>
          <text x="32" y="144" fontSize="7.5" fill="#475569">Internships &amp; Scholarships</text>
          <text x="32" y="158" fontSize="7.5" fill="#475569">Placements &amp; Govt Exams</text>
          <rect x="176" y="26" width="220" height="50" rx="10" fill="#FFFFFF" stroke="#DC2626" strokeWidth="1.5" />
          <text x="192" y="48" fontSize="8.5" fontWeight="700" fill="#DC2626">REGISTRATION FEE TRAP</text>
          <text x="192" y="63" fontSize="7.5" fill="#475569">Flags Rs 999-2500 refundable deposit demands</text>
          <rect x="176" y="86" width="220" height="50" rx="10" fill="#FFFFFF" stroke="#2563EB" strokeWidth="1.5" />
          <text x="192" y="108" fontSize="8.5" fontWeight="700" fill="#123B70">RECRUITER DOMAIN AUDIT</text>
          <text x="192" y="123" fontSize="7.5" fill="#475569">Gmail pretending to be TCS/Google HR</text>
          <rect x="176" y="146" width="220" height="50" rx="10" fill="#123B70" />
          <text x="192" y="168" fontSize="8.5" fontWeight="700" fill="#FFFFFF">OFFER LETTER OCR + URL CHECK</text>
          <text x="192" y="183" fontSize="7.5" fill="#DBEAFE">Verifies official career &amp; .gov.in portals</text>
        </svg>
      );

    case 'scamAssistant':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="TrustGuard AI Conversational Scam Triage Assistant">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          <rect x="24" y="24" width="210" height="44" rx="12" fill="#FFFFFF" stroke="#93C5FD" strokeWidth="1.5" />
          <text x="40" y="44" fontSize="8" fontWeight="700" fill="#123B70">USER QUESTION (TEXT / VOICE)</text>
          <text x="40" y="58" fontSize="7.5" fill="#475569">"I clicked an SBI KYC link. What now?"</text>
          <rect x="148" y="84" width="248" height="60" rx="12" fill="#123B70" />
          <text x="164" y="104" fontSize="8.5" fontWeight="700" fill="#DBEAFE">LIVE DETECTOR ROUTING</text>
          <text x="164" y="120" fontSize="7.5" fill="#FFFFFF">Auto-scans URL/UPI + recommends</text>
          <text x="164" y="133" fontSize="7.5" fill="#93C5FD">correct TrustGuard forensic module</text>
          <rect x="24" y="158" width="372" height="38" rx="10" fill="#FEE2E2" stroke="#DC2626" strokeWidth="1.4" />
          <text x="40" y="181" fontSize="8.5" fontWeight="700" fill="#B91C1C">EMERGENCY TRIAGE: Dial 1930 • cybercrime.gov.in • Freeze UPI/Card</text>
        </svg>
      );

    case 'communityReports':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="Community Threat Intelligence and Privacy Redaction">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          <rect x="24" y="28" width="174" height="164" rx="12" fill="#FFFFFF" stroke="#93C5FD" strokeWidth="1.5" />
          <text x="40" y="52" fontSize="8.5" fontWeight="700" fill="#123B70">CITIZEN REPORTS</text>
          <text x="40" y="72" fontSize="7.5" fill="#475569">Auto-redacts phone &amp; bank digits</text>
          <text x="40" y="88" fontSize="7.5" fill="#475569">SHA-256 duplicate prevention</text>
          <rect x="40" y="106" width="142" height="26" rx="6" fill="#FEF3C7" />
          <text x="48" y="123" fontSize="7.5" fontWeight="700" fill="#B45309">STATUS: UNVERIFIED</text>
          <rect x="40" y="140" width="142" height="26" rx="6" fill="#DCFCE7" />
          <text x="48" y="157" fontSize="7.5" fontWeight="700" fill="#16A34A">MODERATOR VERIFIED</text>
          <path d="M204 110 H232" stroke="#2563EB" strokeWidth="2.2" />
          <rect x="238" y="28" width="158" height="164" rx="12" fill="#123B70" />
          <text x="254" y="54" fontSize="8.5" fontWeight="700" fill="#DBEAFE">THREAT MAP FEED</text>
          <text x="254" y="78" fontSize="7.5" fill="#FFFFFF">Aggregated by state &amp;</text>
          <text x="254" y="94" fontSize="7.5" fill="#FFFFFF">category cleanly</text>
          <text x="254" y="122" fontSize="7.5" fill="#93C5FD">Separated from official</text>
          <text x="254" y="138" fontSize="7.5" fill="#93C5FD">reference advisories</text>
        </svg>
      );

    case 'brandGuard':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="BrandGuard AI Domain Similarity and Impersonation Checker">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          <rect x="24" y="34" width="166" height="66" rx="10" fill="#FFFFFF" stroke="#16A34A" strokeWidth="1.8" />
          <text x="38" y="58" fontSize="8" fontWeight="700" fill="#16A34A">OFFICIAL REGISTRY</text>
          <text x="38" y="76" fontSize="9" fontWeight="700" fill="#123B70">onlinesbi.sbi</text>
          <rect x="24" y="120" width="166" height="66" rx="10" fill="#FEE2E2" stroke="#DC2626" strokeWidth="1.8" />
          <text x="38" y="144" fontSize="8" fontWeight="700" fill="#DC2626">LOOKALIKE SPOOF</text>
          <text x="38" y="162" fontSize="9" fontWeight="700" fill="#991B1B">sbi-kyc-update.xyz</text>
          <rect x="218" y="34" width="178" height="152" rx="12" fill="#123B70" />
          <text x="234" y="60" fontSize="9" fontWeight="700" fill="#DBEAFE">BRANDGUARD ENGINE</text>
          <text x="234" y="84" fontSize="8" fill="#FFFFFF">Levenshtein typosquatting</text>
          <text x="234" y="102" fontSize="8" fill="#FFFFFF">Subdomain &amp; TLD audit</text>
          <text x="234" y="120" fontSize="8" fill="#FFFFFF">OCR brand login lure detection</text>
          <text x="234" y="148" fontSize="7.5" fill="#93C5FD">Never claims affiliation without verify</text>
        </svg>
      );

    case 'modelEval':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="AI Model Performance and Evaluation Metrics Center">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          <rect x="24" y="26" width="210" height="168" rx="12" fill="#FFFFFF" stroke="#93C5FD" strokeWidth="1.5" />
          <text x="38" y="48" fontSize="8.5" fontWeight="700" fill="#123B70">SKLEARN HELD-OUT SPLIT</text>
          {[
            { x: 48, h: 72, l: 'News', c: '#2563EB' },
            { x: 88, h: 92, l: 'Audio', c: '#123B70' },
            { x: 128, h: 88, l: 'Image', c: '#2563EB' },
            { x: 168, h: 95, l: 'URL', c: '#16A34A' },
          ].map((b, i) => (
            <g key={i}>
              <rect x={b.x} y={160 - b.h} width="26" height={b.h} rx="4" fill={b.c} />
              <text x={b.x - 2} y="176" fontSize="7.5" fontWeight="700" fill="#475569">{b.l}</text>
            </g>
          ))}
          <rect x="248" y="26" width="148" height="78" rx="10" fill="#123B70" />
          <text x="262" y="48" fontSize="8" fontWeight="700" fill="#DBEAFE">TRAIN / CV / TEST</text>
          <text x="262" y="66" fontSize="7.5" fill="#FFFFFF">Accuracy, Precision, Recall</text>
          <text x="262" y="82" fontSize="7.5" fill="#93C5FD">F1, ROC-AUC &amp; Confusion</text>
          <rect x="248" y="116" width="148" height="78" rx="10" fill="#FFFFFF" stroke="#16A34A" strokeWidth="1.5" />
          <text x="262" y="138" fontSize="8" fontWeight="700" fill="#16A34A">ZERO FABRICATION</text>
          <text x="262" y="156" fontSize="7.5" fill="#475569">Calculated live from</text>
          <text x="262" y="172" fontSize="7.5" fill="#475569">reproducible splits</text>
        </svg>
      );

    case 'apiHealth':
      return (
        <svg viewBox="0 0 420 220" className={className} role="img" aria-label="API and System Health Monitoring Telemetry">
          <rect width="420" height="220" rx="14" fill="#EFF6FF" />
          {[
            { x: 24, y: 26, title: 'FASTAPI + SQLITE', st: 'OPERATIONAL', c: '#16A34A' },
            { x: 218, y: 26, title: 'ML MODELS + SHAP', st: '6 PIPELINES READY', c: '#16A34A' },
            { x: 24, y: 118, title: 'OPENCV YUNET / QR', st: 'VISION ACTIVE', c: '#2563EB' },
            { x: 218, y: 118, title: 'ADMIN DIAGNOSTICS', st: 'RBAC PROTECTED', c: '#123B70' },
          ].map((c, i) => (
            <g key={i}>
              <rect x={c.x} y={c.y} width="178" height="76" rx="10" fill="#FFFFFF" stroke="#93C5FD" strokeWidth="1.5" />
              <circle cx={c.x + 18} cy={c.y + 24} r="5" fill={c.c} />
              <text x={c.x + 30} y={c.y + 27} fontSize="8.5" fontWeight="700" fill="#123B70">{c.title}</text>
              <text x={c.x + 18} y={c.y + 50} fontSize="8" fontWeight="700" fill={c.c}>{c.st}</text>
              <text x={c.x + 18} y={c.y + 64} fontSize="7" fill="#64748B">Zero secrets or keys exposed</text>
            </g>
          ))}
        </svg>
      );
  }
};
