import { DashboardStats, RegionStatItem, ScanResponse, ThreatAlert, ThreatReportItem, UserProfile } from '../types';

const RAW_API_URL = (import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_API_URL || '')
  .trim()
  .replace(/\/+$/, '');
const API_BASE = RAW_API_URL
  ? (RAW_API_URL.endsWith('/api') ? RAW_API_URL : `${RAW_API_URL}/api`)
  : '/api';

export function getStoredToken(): string | null {
  return localStorage.getItem('trustguard_token');
}

export function setStoredToken(token: string | null) {
  if (token) localStorage.setItem('trustguard_token', token);
  else localStorage.removeItem('trustguard_token');
}

async function requestJson<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };
  if (token) headers['Authorization'] = `Bearer ${token}`;
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), 75000);
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
      signal: options.signal ?? controller.signal,
    });
  } catch (err: any) {
    if (err?.name === 'AbortError') {
      throw new Error('Request timed out while waiting for the backend server (Render free tier may be waking up). Please try again.');
    }
    throw new Error('Network error while contacting backend server. Please verify the backend service is awake and CORS is configured.');
  } finally {
    window.clearTimeout(timer);
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errData = await res.json();
      detail = errData.detail || errData.message || detail;
    } catch {
      // keep default
    }
    throw new Error(detail);
  }
  return res.json();
}

export function uploadWithProgress<T>(
  path: string,
  formData: FormData,
  onProgress?: (pct: number) => void
): Promise<T> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', `${API_BASE}${path}`);
    xhr.timeout = 95000;
    const token = getStoredToken();
    if (token) xhr.setRequestHeader('Authorization', `Bearer ${token}`);

    xhr.upload.onprogress = (ev) => {
      if (ev.lengthComputable && onProgress) {
        onProgress(Math.round((ev.loaded / ev.total) * 100));
      }
    };

    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          resolve(JSON.parse(xhr.responseText));
        } catch {
          reject(new Error('Invalid JSON response from server.'));
        }
      } else {
        try {
          const parsed = JSON.parse(xhr.responseText);
          reject(new Error(parsed.detail || `Upload error (${xhr.status})`));
        } catch {
          reject(new Error(`Server returned status ${xhr.status}`));
        }
      }
    };
    xhr.ontimeout = () =>
      reject(new Error('Backend request timed out while processing upload (Render free tier may be waking up). Please try again.'));
    xhr.onerror = () =>
      reject(new Error('Network error while contacting backend server. Please verify the backend service is awake and CORS is configured.'));
    xhr.send(formData);
  });
}

export const api = {
  health: () => requestJson<any>('/health'),

  register: (payload: {
    email: string;
    full_name: string;
    phone_number?: string;
    password: string;
    preferred_language: string;
  }) =>
    requestJson<{ access_token: string; user: UserProfile }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  login: (payload: { email: string; password: string; remember_me?: boolean }) =>
    requestJson<{ access_token: string; user: UserProfile }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  me: () => requestJson<{ user: UserProfile }>('/auth/me'),

  updateSettings: (payload: Partial<UserProfile>) =>
    requestJson<{ user: UserProfile }>('/auth/settings', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  changePassword: (payload: { current_password: string; new_password: string }) =>
    requestJson<{ message: string }>('/auth/change-password', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  dashboardStats: () => requestJson<DashboardStats>('/dashboard/stats'),

  scanMultimodal: (fd: FormData, onProgress?: (p: number) => void) =>
    uploadWithProgress<ScanResponse>('/scan/multimodal', fd, onProgress),

  scanFakeNews: (fd: FormData, onProgress?: (p: number) => void) =>
    uploadWithProgress<ScanResponse>('/scan/fake-news', fd, onProgress),

  scanDeepfakeAudio: (fd: FormData, onProgress?: (p: number) => void) =>
    uploadWithProgress<ScanResponse>('/scan/deepfake-audio', fd, onProgress),

  scanPhishing: (url: string, checkNetwork = true, language = 'en') =>
    requestJson<ScanResponse>('/scan/phishing', {
      method: 'POST',
      body: JSON.stringify({ url, check_network: checkNetwork, language }),
    }),

  scanScamChat: (fd: FormData, onProgress?: (p: number) => void) =>
    uploadWithProgress<ScanResponse>('/scan/scam-chat', fd, onProgress),

  scanDocument: (fd: FormData, onProgress?: (p: number) => void) =>
    uploadWithProgress<ScanResponse>('/scan/document', fd, onProgress),

  scanRegional: (fd: FormData, onProgress?: (p: number) => void) =>
    uploadWithProgress<ScanResponse>('/scan/regional', fd, onProgress),

  listScans: (params: { q?: string; risk_level?: string; module?: string; sort?: string } = {}) => {
    const sp = new URLSearchParams();
    if (params.q) sp.set('q', params.q);
    if (params.risk_level) sp.set('risk_level', params.risk_level);
    if (params.module) sp.set('module', params.module);
    if (params.sort) sp.set('sort', params.sort);
    return requestJson<{ total: number; scans: any[] }>(`/scans?${sp.toString()}`);
  },

  getScan: (id: string) => requestJson<ScanResponse>(`/scans/${id}`),

  deleteScan: (id: string) => requestJson<{ deleted: boolean }>(`/scans/${id}`, { method: 'DELETE' }),

  downloadPdfUrl: (id: string, lang?: string) =>
    lang ? `${API_BASE}/scans/${id}/pdf?lang=${encodeURIComponent(lang)}` : `${API_BASE}/scans/${id}/pdf`,

  listAlerts: () => requestJson<{ unread_count: number; alerts: ThreatAlert[] }>('/alerts'),
  markAlertRead: (id: string) => requestJson<{ ok: boolean }>(`/alerts/${id}/read`, { method: 'POST' }),
  markAllAlertsRead: () => requestJson<{ ok: boolean }>('/alerts/read-all', { method: 'POST' }),

  getThreatMap: (params: { category?: string; source_type?: string; state?: string; days?: number } = {}) => {
    const sp = new URLSearchParams();
    if (params.category) sp.set('category', params.category);
    if (params.source_type) sp.set('source_type', params.source_type);
    if (params.state) sp.set('state', params.state);
    if (params.days) sp.set('days', String(params.days));
    return requestJson<{
      available_states: string[];
      available_cities: string[];
      total_reports: number;
      verified_reference_count: number;
      user_reported_count: number;
      verified_incident_count: number;
      region_stats: RegionStatItem[];
      category_stats: { category: string; count: number }[];
      reports: ThreatReportItem[];
    }>(`/threat-map?${sp.toString()}`);
  },

  submitThreatReport: (payload: {
    title?: string;
    category: string;
    state: string;
    district?: string;
    description: string;
    incident_date?: string;
    supporting_evidence?: string;
  }) =>
    requestJson<ThreatReportItem>('/threat-map/report', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  scanDeepfakeImage: (fd: FormData, onProgress?: (p: number) => void) =>
    uploadWithProgress<ScanResponse>('/scan/deepfake-image', fd, onProgress),

  scanDeepfakeVideo: (fd: FormData, onProgress?: (p: number) => void) =>
    uploadWithProgress<ScanResponse>('/scan/deepfake-video', fd, onProgress),

  scanQrUpi: (fd: FormData, onProgress?: (p: number) => void) =>
    uploadWithProgress<ScanResponse>('/scan/qr-upi', fd, onProgress),

  scanFactCheck: (payload: { text: string; headline?: string; external_lookup?: boolean; language?: string }) =>
    requestJson<ScanResponse>('/scan/fact-check', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  scanStudentShield: (fd: FormData, onProgress?: (p: number) => void) =>
    uploadWithProgress<ScanResponse>('/scan/student-shield', fd, onProgress),

  scanBrandGuard: (fd: FormData, onProgress?: (p: number) => void) =>
    uploadWithProgress<ScanResponse>('/scan/brand-guard', fd, onProgress),

  askAssistant: (payload: { message: string; language?: string; history?: { role: string; text: string }[] }) =>
    requestJson<any>('/scan/assistant', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  transcribeVoice: (fd: FormData, onProgress?: (p: number) => void) =>
    uploadWithProgress<any>('/scan/transcribe', fd, onProgress),

  listCommunityReports: (params: { category?: string; status_filter?: string; state?: string; q?: string } = {}) => {
    const sp = new URLSearchParams();
    if (params.category) sp.set('category', params.category);
    if (params.status_filter) sp.set('status_filter', params.status_filter);
    if (params.state) sp.set('state', params.state);
    if (params.q) sp.set('q', params.q);
    return requestJson<any>(`/community/reports?${sp.toString()}`);
  },

  submitCommunityReport: (payload: {
    category: string;
    state_or_region: string;
    district?: string;
    description: string;
    incident_date?: string;
    supporting_evidence?: string;
    reported_url?: string;
  }) =>
    requestJson<any>('/community/reports', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  moderateCommunityReport: (reportId: string, payload: { verification_status: string; moderator_note?: string }) =>
    requestJson<any>(`/community/reports/${reportId}/status`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  getModelEvaluations: () => requestJson<any>('/system/evaluations'),
  getSystemHealth: () => requestJson<any>('/system/health'),
  getAdminDiagnostics: () => requestJson<any>('/system/diagnostics'),
};
