import React, { useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  AlertCircle,
  CheckCircle2,
  Eye,
  EyeOff,
  Lock,
  Mail,
  Phone,
  Shield,
  ShieldCheck,
  User as UserIcon,
  UserPlus,
} from 'lucide-react';
import { LANGUAGE_META, useApp } from '../context/AppContext';
import { api } from '../services/api';
import { SupportedLanguage } from '../types';

function evaluatePasswordStrength(pw: string): { score: number; labelKey: string; color: string } {
  let pts = 0;
  if (pw.length >= 6) pts += 1;
  if (pw.length >= 10) pts += 1;
  if (/[A-Z]/.test(pw) && /[a-z]/.test(pw)) pts += 1;
  if (/[0-9]/.test(pw) && /[^A-Za-z0-9]/.test(pw)) pts += 1;
  if (pts <= 1) return { score: 25, labelKey: 'auth.strengthWeak', color: 'bg-[#DC2626]' };
  if (pts === 2) return { score: 50, labelKey: 'auth.strengthFair', color: 'bg-[#D97706]' };
  if (pts === 3) return { score: 75, labelKey: 'auth.strengthGood', color: 'bg-[#2563EB]' };
  return { score: 100, labelKey: 'auth.strengthStrong', color: 'bg-[#16A34A]' };
}

export const RegisterPage: React.FC = () => {
  const { t } = useTranslation();
  const { loginSuccess, language } = useApp();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPw, setShowPw] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [preferredLang, setPreferredLang] = useState<SupportedLanguage>(language);
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const strength = useMemo(() => evaluatePasswordStrength(password), [password]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccessMsg(null);

    if (fullName.trim().length < 2) {
      setError(t('auth.errName'));
      return;
    }
    if (password.length < 6) {
      setError(t('auth.errPwLength'));
      return;
    }
    if (password !== confirmPassword) {
      setError(t('auth.errPwMatch'));
      return;
    }
    if (!acceptedTerms) {
      setError(t('auth.errTerms'));
      return;
    }

    setLoading(true);
    try {
      const res = await api.register({
        email: email.trim(),
        full_name: fullName.trim(),
        phone_number: phone.trim(),
        password,
        preferred_language: preferredLang,
      });
      setSuccessMsg(t('auth.registerSuccess'));
      loginSuccess(res.access_token, res.user);
      setTimeout(() => navigate('/dashboard'), 700);
    } catch (err: any) {
      setError(err.message || 'Registration failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen royal-subtle-bg flex flex-col justify-center py-10 px-4">
      <div className="mx-auto w-full max-w-4xl">
        <div className="mb-6 flex items-center justify-between">
          <Link to="/" className="inline-flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-[#123B70] to-[#2563EB] shadow-sm">
              <Shield className="h-5 w-5 text-white" />
            </div>
            <div>
              <div className="font-display text-base font-extrabold text-[#123B70]">{t('common.appName')}</div>
              <div className="font-sans text-[11px] text-[#475569]">{t('common.tagline')}</div>
            </div>
          </Link>
          <Link to="/login" className="font-sans text-xs font-semibold text-[#2563EB] hover:underline">
            {t('auth.haveAccount')}
          </Link>
        </div>

        <div className="saas-card grid grid-cols-1 overflow-hidden rounded-3xl md:grid-cols-12">
          <div className="flex flex-col justify-between bg-gradient-to-br from-[#123B70] to-[#1E40AF] p-8 text-white md:col-span-5">
            <div className="space-y-4">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 font-sans text-[11px] font-semibold text-[#DBEAFE]">
                <ShieldCheck className="h-3.5 w-3.5" />
                {t('common.appName')}
              </span>
              <h1 className="font-display text-3xl font-bold leading-tight">{t('auth.createYourAccount')}</h1>
              <p className="font-serif text-sm leading-relaxed text-blue-100">{t('auth.desc')}</p>
            </div>

            <div className="mt-8 rounded-2xl border border-white/20 bg-white/10 p-4 font-sans text-xs text-blue-100 space-y-1.5">
              <div className="font-bold text-white">{t('auth.secTitle')}</div>
              <p className="leading-relaxed">{t('auth.secDesc')}</p>
            </div>
          </div>

          <div className="bg-white p-8 md:col-span-7">
            <h2 className="font-display text-2xl font-bold text-[#123B70]">{t('auth.createYourAccount')}</h2>
            <p className="mt-1 font-serif text-xs text-[#64748B]">{t('auth.registerFormHint')}</p>

            <form onSubmit={handleSubmit} className="mt-5 space-y-3.5">
              <div>
                <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">
                  {t('auth.fullName')} *
                </label>
                <div className="relative">
                  <UserIcon className="absolute left-3.5 top-3 h-4 w-4 text-[#64748B]" />
                  <input
                    type="text"
                    required
                    minLength={2}
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder={t('auth.fullNamePh')}
                    className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-10 pr-4 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">
                    {t('auth.email')} *
                  </label>
                  <div className="relative">
                    <Mail className="absolute left-3.5 top-3 h-4 w-4 text-[#64748B]" />
                    <input
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder={t('auth.emailPh')}
                      className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-10 pr-3 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
                    />
                  </div>
                </div>

                <div>
                  <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">
                    {t('auth.phoneLabel')}
                  </label>
                  <div className="relative">
                    <Phone className="absolute left-3.5 top-3 h-4 w-4 text-[#64748B]" />
                    <input
                      type="tel"
                      value={phone}
                      onChange={(e) => setPhone(e.target.value)}
                      placeholder={t('auth.phonePh')}
                      className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-10 pr-3 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
                    />
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">
                    {t('auth.password')} *
                  </label>
                  <div className="relative">
                    <Lock className="absolute left-3.5 top-3 h-4 w-4 text-[#64748B]" />
                    <input
                      type={showPw ? 'text' : 'password'}
                      required
                      minLength={6}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder={t('auth.passwordPh')}
                      className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-10 pr-10 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPw((s) => !s)}
                      className="absolute right-2.5 top-2.5 rounded-lg p-1 text-[#64748B] hover:text-[#123B70]"
                      aria-label="Toggle password"
                    >
                      {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                </div>

                <div>
                  <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">
                    {t('auth.confirmPassword')} *
                  </label>
                  <div className="relative">
                    <Lock className="absolute left-3.5 top-3 h-4 w-4 text-[#64748B]" />
                    <input
                      type={showConfirm ? 'text' : 'password'}
                      required
                      minLength={6}
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      placeholder={t('auth.confirmPasswordPh')}
                      className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-10 pr-10 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
                    />
                    <button
                      type="button"
                      onClick={() => setShowConfirm((s) => !s)}
                      className="absolute right-2.5 top-2.5 rounded-lg p-1 text-[#64748B] hover:text-[#123B70]"
                      aria-label="Toggle confirm password"
                    >
                      {showConfirm ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                </div>
              </div>

              {password && (
                <div className="space-y-1">
                  <div className="flex items-center justify-between font-sans text-[11px]">
                    <span className="text-[#475569]">{t('auth.passwordStrength')}</span>
                    <span className="font-semibold text-[#123B70]">{t(strength.labelKey)}</span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
                    <div className={`h-full transition-all ${strength.color}`} style={{ width: `${strength.score}%` }} />
                  </div>
                </div>
              )}

              <div>
                <label className="mb-1 block font-sans text-xs font-semibold text-[#172B4D]">
                  {t('auth.prefLang')}
                </label>
                <select
                  value={preferredLang}
                  onChange={(e) => setPreferredLang(e.target.value as SupportedLanguage)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none"
                >
                  {Object.entries(LANGUAGE_META).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v.native} ({v.name})
                    </option>
                  ))}
                </select>
              </div>

              <label className="flex items-start gap-2.5 pt-1 font-sans text-xs text-[#334155] cursor-pointer">
                <input
                  type="checkbox"
                  checked={acceptedTerms}
                  onChange={(e) => setAcceptedTerms(e.target.checked)}
                  className="mt-0.5 rounded border-slate-300 text-[#2563EB] focus:ring-[#2563EB]"
                />
                <span>{t('auth.termsLabel')}</span>
              </label>

              {error && (
                <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 p-3 font-sans text-xs text-[#DC2626]">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              {successMsg && (
                <div className="flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-3 font-sans text-xs text-[#16A34A]">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{successMsg}</span>
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#123B70] to-[#2563EB] py-3 font-sans text-sm font-bold text-white shadow-sm transition hover:brightness-110 disabled:opacity-50"
              >
                <UserPlus className="h-4 w-4" />
                {loading ? t('auth.processing') : t('auth.createAccountBtn')}
              </button>
            </form>

            <div className="mt-5 border-t border-slate-200 pt-4 text-center font-sans text-xs text-[#475569]">
              {t('auth.haveAccountPrompt')}{' '}
              <Link to="/login" className="font-bold text-[#2563EB] hover:underline">
                {t('auth.tabLogin')}
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
