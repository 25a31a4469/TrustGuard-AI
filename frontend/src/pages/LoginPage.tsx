import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { AlertCircle, Eye, EyeOff, KeyRound, Lock, Mail, Shield, ShieldCheck } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { api } from '../services/api';

export const LoginPage: React.FC = () => {
  const { t } = useTranslation();
  const { loginSuccess } = useApp();
  const navigate = useNavigate();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [forgotOpen, setForgotOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!email.trim() || !password) {
      setError(t('auth.errRequired'));
      return;
    }
    setLoading(true);
    try {
      const res = await api.login({ email: email.trim(), password, remember_me: rememberMe });
      loginSuccess(res.access_token, res.user);
      navigate('/dashboard');
    } catch (err: any) {
      setError(err.message || t('auth.errInvalidCreds'));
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
          <Link
            to="/register"
            className="font-sans text-xs font-semibold text-[#2563EB] hover:underline"
          >
            {t('auth.needAccount')}
          </Link>
        </div>

        <div className="saas-card grid grid-cols-1 overflow-hidden rounded-3xl md:grid-cols-12">
          {/* Left Royal Blue Branding Column */}
          <div className="flex flex-col justify-between bg-gradient-to-br from-[#123B70] to-[#1E40AF] p-8 text-white md:col-span-5">
            <div className="space-y-4">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 font-sans text-[11px] font-semibold text-[#DBEAFE]">
                <ShieldCheck className="h-3.5 w-3.5" />
                {t('auth.secTitle')}
              </span>
              <h1 className="font-display text-3xl font-bold leading-tight">{t('auth.welcomeBack')}</h1>
              <p className="font-serif text-sm leading-relaxed text-blue-100">{t('auth.loginSub')}</p>
            </div>

            <div className="mt-8 rounded-2xl border border-white/20 bg-white/10 p-4 font-sans text-xs text-blue-100 space-y-1.5">
              <div className="font-bold text-white">{t('auth.secTitle')}</div>
              <p className="leading-relaxed">{t('auth.secDesc')}</p>
            </div>
          </div>

          {/* Right Form Column */}
          <div className="bg-white p-8 md:col-span-7">
            <h2 className="font-display text-2xl font-bold text-[#123B70]">{t('auth.tabLogin')}</h2>
            <p className="mt-1 font-serif text-xs text-[#64748B]">{t('auth.loginFormHint')}</p>

            <form onSubmit={handleSubmit} className="mt-6 space-y-4">
              <div>
                <label className="mb-1.5 block font-sans text-xs font-semibold text-[#172B4D]">
                  {t('auth.email')}
                </label>
                <div className="relative">
                  <Mail className="absolute left-3.5 top-3 h-4 w-4 text-[#64748B]" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder={t('auth.emailPh')}
                    className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-10 pr-4 text-sm text-[#172B4D] placeholder-slate-400 focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1.5 block font-sans text-xs font-semibold text-[#172B4D]">
                  {t('auth.password')}
                </label>
                <div className="relative">
                  <Lock className="absolute left-3.5 top-3 h-4 w-4 text-[#64748B]" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder={t('auth.passwordPh')}
                    className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-10 pr-11 text-sm text-[#172B4D] placeholder-slate-400 focus:border-[#2563EB] focus:outline-none focus:ring-2 focus:ring-[#DBEAFE]"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((s) => !s)}
                    className="absolute right-3 top-2.5 rounded-lg p-1 text-[#64748B] hover:text-[#123B70]"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <div className="flex items-center justify-between pt-1 font-sans text-xs">
                <label className="inline-flex items-center gap-2 text-[#334155] cursor-pointer">
                  <input
                    type="checkbox"
                    checked={rememberMe}
                    onChange={(e) => setRememberMe(e.target.checked)}
                    className="rounded border-slate-300 text-[#2563EB] focus:ring-[#2563EB]"
                  />
                  <span>{t('auth.rememberMe')}</span>
                </label>
                <button
                  type="button"
                  onClick={() => setForgotOpen((v) => !v)}
                  className="font-semibold text-[#2563EB] hover:underline"
                >
                  {t('auth.forgotPassword')}
                </button>
              </div>

              {forgotOpen && (
                <div className="rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] p-3 font-sans text-xs text-[#123B70]">
                  {t('auth.forgotNotice')}
                </div>
              )}

              {error && (
                <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 p-3 font-sans text-xs text-[#DC2626]">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#123B70] to-[#2563EB] py-3 font-sans text-sm font-bold text-white shadow-sm transition hover:brightness-110 disabled:opacity-50"
              >
                <KeyRound className="h-4 w-4" />
                {loading ? t('auth.processing') : t('auth.submitLogin')}
              </button>
            </form>

            <div className="mt-6 border-t border-slate-200 pt-4 text-center font-sans text-xs text-[#475569]">
              {t('auth.noAccountPrompt')}{' '}
              <Link to="/register" className="font-bold text-[#2563EB] hover:underline">
                {t('auth.createAccountLink')}
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
