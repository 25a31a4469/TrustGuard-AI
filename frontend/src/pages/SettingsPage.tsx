import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { CheckCircle2, Cpu, KeyRound, Save, Settings, Shield } from 'lucide-react';
import { LANGUAGE_META, useApp } from '../context/AppContext';
import { api } from '../services/api';
import { RiskLevel, SupportedLanguage } from '../types';

export const SettingsPage: React.FC = () => {
  const { t } = useTranslation();
  const { user, language, updateUserLocal, setLanguage, setFamilySimpleMode } = useApp();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [phoneNumber, setPhoneNumber] = useState(user?.phone_number || '');
  const [prefLang, setPrefLang] = useState<SupportedLanguage>(user?.preferred_language || language);
  const [simpleMode, setSimpleMode] = useState(user?.family_simple_mode || false);
  const [threshold, setThreshold] = useState<RiskLevel>(user?.alert_threshold || 'MEDIUM');
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const [currPw, setCurrPw] = useState('');
  const [newPw, setNewPw] = useState('');
  const [pwMsg, setPwMsg] = useState<string | null>(null);

  const [health, setHealth] = useState<any>(null);

  useEffect(() => {
    if (user) {
      setFullName(user.full_name);
      setPhoneNumber(user.phone_number || '');
      setPrefLang(user.preferred_language);
      setSimpleMode(user.family_simple_mode);
      setThreshold(user.alert_threshold);
    } else {
      setPrefLang(language);
    }
    api.health().then(setHealth).catch(() => {});
  }, [user, language]);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMsg(null);
    try {
      const res = await api.updateSettings({
        full_name: fullName,
        phone_number: phoneNumber,
        preferred_language: prefLang,
        family_simple_mode: simpleMode,
        alert_threshold: threshold,
      });
      updateUserLocal(res.user);
      setMsg(t('settings.savedMsg'));
    } catch (err: any) {
      setMsg(err.message || 'Failed to update settings.');
    } finally {
      setSaving(false);
    }
  };

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwMsg(null);
    try {
      const res = await api.changePassword({ current_password: currPw, new_password: newPw });
      setPwMsg(res.message);
      setCurrPw('');
      setNewPw('');
    } catch (err: any) {
      setPwMsg(err.message || 'Password update failed.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="saas-card rounded-2xl p-6">
        <div className="inline-flex items-center gap-2 font-sans text-xs font-bold uppercase tracking-wider text-[#2563EB]">
          <Settings className="h-4 w-4" />
          {t('settings.badge')}
        </div>
        <h1 className="mt-1 font-display text-2xl font-bold text-[#123B70]">{t('settings.title')}</h1>
        <p className="font-serif text-xs text-[#475569]">{t('settings.subtitle')}</p>
      </div>

      {!user ? (
        <div className="saas-card rounded-2xl p-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div>
            <h3 className="font-serif text-base font-bold text-[#123B70]">{t('settings.guestTitle')}</h3>
            <p className="font-serif text-xs text-[#475569]">{t('settings.guestDesc')}</p>
          </div>
          <div className="flex gap-2">
            <Link
              to="/login"
              className="rounded-xl border border-slate-300 bg-white px-4 py-2.5 font-sans text-xs font-bold text-[#123B70]"
            >
              {t('common.signIn')}
            </Link>
            <Link
              to="/register"
              className="rounded-xl bg-[#123B70] px-5 py-2.5 font-sans text-xs font-bold text-white"
            >
              {t('auth.tabRegister')}
            </Link>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <form onSubmit={handleSaveProfile} className="saas-card rounded-2xl p-6 space-y-4">
            <h3 className="flex items-center gap-2 font-serif text-sm font-bold text-[#123B70]">
              <Shield className="h-4 w-4 text-[#2563EB]" />
              {t('settings.profileTitle')}
            </h3>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block font-sans text-xs font-semibold text-[#475569]">{t('auth.fullName')}</label>
                <input
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-[#172B4D]"
                />
              </div>
              <div>
                <label className="mb-1 block font-sans text-xs font-semibold text-[#475569]">{t('auth.phoneLabel')}</label>
                <input
                  type="tel"
                  value={phoneNumber}
                  onChange={(e) => setPhoneNumber(e.target.value)}
                  placeholder={t('auth.phonePh')}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-[#172B4D]"
                />
              </div>
            </div>
            <div>
              <label className="mb-1 block font-sans text-xs font-semibold text-[#475569]">{t('auth.prefLang')}</label>
              <select
                value={prefLang}
                onChange={(e) => {
                  const l = e.target.value as SupportedLanguage;
                  setPrefLang(l);
                  setLanguage(l);
                }}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm text-[#172B4D]"
              >
                {Object.entries(LANGUAGE_META).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.native} ({v.name})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block font-sans text-xs font-semibold text-[#475569]">{t('settings.thresholdLabel')}</label>
              <select
                value={threshold}
                onChange={(e) => setThreshold(e.target.value as RiskLevel)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm text-[#172B4D]"
              >
                <option value="LOW">{t('settings.thLow')}</option>
                <option value="MEDIUM">{t('settings.thMedium')}</option>
                <option value="HIGH">{t('settings.thHigh')}</option>
                <option value="CRITICAL">{t('settings.thCritical')}</option>
              </select>
            </div>
            <label className="flex items-center gap-2.5 font-sans text-xs text-[#334155]">
              <input
                type="checkbox"
                checked={simpleMode}
                onChange={(e) => {
                  setSimpleMode(e.target.checked);
                  setFamilySimpleMode(e.target.checked);
                }}
                className="rounded border-slate-300 text-[#2563EB]"
              />
              {t('settings.simpleCheck')}
            </label>
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 rounded-xl bg-[#123B70] px-5 py-2.5 font-sans text-xs font-bold text-white hover:bg-[#1E40AF]"
            >
              <Save className="h-4 w-4" />
              {saving ? t('settings.saving') : t('settings.saveSettings')}
            </button>
            {msg && <p className="font-sans text-xs font-semibold text-[#16A34A]">{msg}</p>}
          </form>

          <form onSubmit={handlePasswordChange} className="saas-card rounded-2xl p-6 space-y-4">
            <h3 className="flex items-center gap-2 font-serif text-sm font-bold text-[#123B70]">
              <KeyRound className="h-4 w-4 text-[#2563EB]" />
              {t('settings.pwTitle')}
            </h3>
            <div>
              <label className="mb-1 block font-sans text-xs font-semibold text-[#475569]">{t('settings.currPw')}</label>
              <input
                type="password"
                required
                value={currPw}
                onChange={(e) => setCurrPw(e.target.value)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-[#172B4D]"
              />
            </div>
            <div>
              <label className="mb-1 block font-sans text-xs font-semibold text-[#475569]">{t('settings.newPw')}</label>
              <input
                type="password"
                required
                minLength={6}
                value={newPw}
                onChange={(e) => setNewPw(e.target.value)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-[#172B4D]"
              />
            </div>
            <button
              type="submit"
              className="inline-flex items-center gap-2 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] px-5 py-2.5 font-sans text-xs font-bold text-[#123B70] hover:bg-[#DBEAFE]"
            >
              {t('settings.changePw')}
            </button>
            {pwMsg && <p className="font-sans text-xs font-semibold text-[#2563EB]">{pwMsg}</p>}
          </form>
        </div>
      )}

      <div className="saas-card rounded-2xl p-6 space-y-4">
        <h3 className="flex items-center gap-2 font-serif text-sm font-bold text-[#123B70]">
          <Cpu className="h-4 w-4 text-[#2563EB]" />
          {t('settings.diagTitle')}
        </h3>
        {health ? (
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
            {Object.entries(health.detectors || {}).map(([k, v]: [string, any]) => (
              <div key={k} className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3.5">
                <div className="flex items-center justify-between font-sans text-xs font-bold text-[#123B70] uppercase">
                  <span>{k.replace('_', ' ')}</span>
                  <CheckCircle2 className="h-4 w-4 text-[#16A34A]" />
                </div>
                <p className="mt-1 font-serif text-xs text-[#475569]">{String(v)}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="font-sans text-xs text-[#64748B]">{t('common.loading')}</p>
        )}
      </div>
    </div>
  );
};
