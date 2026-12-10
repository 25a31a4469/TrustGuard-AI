export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';

export type SupportedLanguage = 'en' | 'te' | 'hi' | 'ta' | 'kn' | 'ml' | 'bn';

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  phone_number?: string;
  role?: 'user' | 'admin' | string;
  preferred_language: SupportedLanguage;
  family_simple_mode: boolean;
  alert_threshold: RiskLevel;
  created_at?: string;
}

export interface EvidenceItem {
  source_modality?: string;
  indicator: string;
  detail: string;
  severity: string;
}

export interface HighlightedSpan {
  source: string;
  text: string;
  severity: string;
  reasons: string[];
}

export interface ShapFeatureImpact {
  feature: string;
  value: string | number;
  shap_value: number;
  abs_impact: number;
  direction: 'increases_risk' | 'decreases_risk';
  impact_pct: number;
}

export interface ShapExplanation {
  shap_supported: boolean;
  model_name: string;
  explainer_type?: string;
  base_value?: number;
  predicted_risk_probability?: number;
  top_features?: ShapFeatureImpact[];
  explanation_note?: string;
  note?: string;
}

export interface ExplainableAI {
  what_was_detected: string;
  indicators_count?: number;
  evidence_items: EvidenceItem[];
  highlighted_spans: HighlightedSpan[];
  could_not_be_verified: string[];
  model_limitations: string[];
  confidence_vs_probability_note: string;
  recommended_actions: string[];
  shap_explanations?: ShapExplanation[];
}

export interface ScanResponse {
  id: string;
  primary_module: string;
  input_types: string[];
  language: string;
  threat_category: string;
  risk_level: RiskLevel;
  risk_score: number;
  detection_confidence: number;
  summary: string;
  input_preview: string;
  created_at: string;
  result: Record<string, any>;
}

export interface ThreatAlert {
  id: string;
  scan_id: string | null;
  threat_type: string;
  severity: RiskLevel;
  risk_score: number;
  title: string;
  explanation: string;
  recommended_action: string;
  is_read: boolean;
  created_at: string;
}

export interface DashboardStats {
  total_scans: number;
  suspicious_detected: number;
  high_risk_alerts: number;
  unread_alerts: number;
  average_risk_score: number;
  category_distribution: { name: string; value: number }[];
  severity_distribution: { severity: string; count: number }[];
  module_usage: { module: string; count: number }[];
  detection_trends: { date: string; total: number; flagged: number }[];
  recent_scans: any[];
  recent_alerts: ThreatAlert[];
}

export interface ThreatReportItem {
  id: string;
  title: string;
  category: string;
  state_or_region: string;
  city: string;
  district?: string;
  latitude: number;
  longitude: number;
  description: string;
  incident_date?: string;
  supporting_evidence?: string;
  source_type: 'verified_reference' | 'user_reported' | 'verified_incident';
  verification_status?: 'reference_advisory' | 'unverified' | 'verified';
  reported_at: string;
}

export interface RegionStatItem {
  region: string;
  count: number;
  most_common_category: string;
  earliest_date: string;
  latest_date: string;
}
