import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { settingsApi } from '../services/api'
import './Settings.css'

const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

export default function Settings() {
  const [lockState, setLockState] = useState({ checking: true, locked: true, unlockSupported: false })
  const [unlockInput, setUnlockInput] = useState('')
  const [unlockPassword, setUnlockPassword] = useState('')
  const [unlockError, setUnlockError] = useState('')
  const [unlocking, setUnlocking] = useState(false)

  const [form, setForm] = useState({
    gemini_api_key: '',
    groq_api_key: '',
    openrouter_api_key: '',
    search_api_key: '',
    search_engine: 'duckduckgo',
    schedule_day: 'Monday',
    schedule_time: '09:00',
    hal_newsletter_title: 'HAL AI Tools Weekly',
    admin_email: '',
    smtp_host: 'smtp.gmail.com',
    smtp_port: '587',
    smtp_user: '',
    smtp_password: '',
    base_url: 'http://localhost:8000',
    gemini_configured: false,
    groq_configured: false,
    openrouter_configured: false,
    search_api_configured: false,
  })
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [toast, setToast] = useState(null)
  const [copied, setCopied] = useState(false)
  const [showGeminiKey, setShowGeminiKey] = useState(false)
  const [showGroqKey, setShowGroqKey] = useState(false)

  useEffect(() => {
    settingsApi.lockStatus()
      .then(res => {
        setLockState({
          checking: false,
          locked: true,
          unlockSupported: Boolean(res.data?.unlock_supported),
        })
      })
      .catch(() => {
        setLockState({ checking: false, locked: true, unlockSupported: false })
      })
  }, [])

  const showToast = (msg, type = 'success') => {
    setToast({ msg, type })
    setTimeout(() => setToast(null), 3500)
  }

  const handleUnlock = async (e) => {
    e.preventDefault()
    setUnlockError('')
    setUnlocking(true)
    try {
      await settingsApi.unlock(unlockInput)
      setLoading(true)
      const res = await settingsApi.get(unlockInput)
      setForm(f => ({ ...f, ...res.data }))
      setUnlockPassword(unlockInput)
      setUnlockInput('')
      setLockState(s => ({ ...s, locked: false }))
    } catch (err) {
      setUnlockError(err.response?.data?.detail || 'Invalid administrator password.')
    } finally {
      setUnlocking(false)
      setLoading(false)
    }
  }

  const handleLockNow = () => {
    setUnlockPassword('')
    setUnlockInput('')
    setLockState(s => ({ ...s, locked: true }))
  }

  const handleSave = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      await settingsApi.update(form, unlockPassword)
      showToast('Settings saved to config/.env successfully!', 'success')
      const res = await settingsApi.get(unlockPassword)
      setForm(f => ({ ...f, ...res.data }))
    } catch (err) {
      showToast('Failed to save: ' + (err.response?.data?.detail || err.message), 'error')
    } finally {
      setSaving(false)
    }
  }

  const handleCopyCmd = () => {
    const cmd = `d:\\Hobby\\AI_NEWSLETTER\\venv\\Scripts\\python.exe d:\\Hobby\\AI_NEWSLETTER\\backend\\scheduler\\auto_generate.py --template modern`
    navigator.clipboard.writeText(cmd)
    setCopied(true)
    setTimeout(() => setCopied(false), 2500)
  }

  const set = (key) => (e) => setForm(f => ({ ...f, [key]: e.target.value }))

  if (lockState.checking || loading) {
    return (
      <div className="settings-loading-screen">
        <span className="spinner spinner-dark" />
        <span>Verifying security lock…</span>
      </div>
    )
  }

  if (lockState.locked) {
    return (
      <div className="settings-container" style={{ maxWidth: 520, marginTop: 48 }}>
        <div className="settings-card" style={{ textAlign: 'center', padding: '36px 28px' }}>
          <div style={{ fontSize: 44, marginBottom: 12 }}>🔒</div>
          <h1 className="settings-heading" style={{ fontSize: 22, marginBottom: 8 }}>
            System Settings Locked
          </h1>
          <p className="settings-subheading" style={{ marginBottom: 22 }}>
            {lockState.unlockSupported
              ? 'Administrator credentials are required to view or modify API keys and server configuration.'
              : 'Access to System Settings is locked by the system administrator. Configuration is managed privately on the server.'}
          </p>

          {lockState.unlockSupported && (
            <form onSubmit={handleUnlock} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <input
                type="password"
                className="form-input"
                placeholder="Enter administrator password…"
                value={unlockInput}
                onChange={(e) => setUnlockInput(e.target.value)}
                autoComplete="off"
                required
              />
              {unlockError && (
                <div style={{ color: '#b91c1c', fontSize: 13, fontWeight: 600 }}>
                  ⚠️ {unlockError}
                </div>
              )}
              <button type="submit" className="btn btn-navy" disabled={unlocking}>
                {unlocking ? 'Verifying…' : '🔓 Unlock Settings'}
              </button>
            </form>
          )}

          <div style={{ marginTop: 18 }}>
            <Link to="/" className="btn btn-outline btn-sm">
              ← Return to Dashboard
            </Link>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="settings-container">
      {toast && (
        <div className="toast-container">
          <div className={`toast toast-${toast.type}`}>
            <span>{toast.type === 'success' ? '✓' : '⚠️'}</span>
            <span>{toast.msg}</span>
          </div>
        </div>
      )}

      <div className="settings-header-row" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div className="dash-breadcrumb">
            <span>AEROSPACE SYSTEM</span>
            <span>/</span>
            <span className="active">CONFIGURATION</span>
          </div>
          <h1 className="settings-heading">System &amp; Pipeline Settings</h1>
          <p className="settings-subheading">
            Manage AI engine keys, Groq/OpenRouter fallback credentials, weekly scheduler, and publication defaults.
          </p>
        </div>
        <button type="button" className="btn btn-outline btn-sm" onClick={handleLockNow}>
          🔒 Lock Settings
        </button>
      </div>

      <form className="settings-form" onSubmit={handleSave}>

        {/* Section 1: AI Engines & API Keys */}
        <div className="settings-card">
          <div className="card-section-header">
            <div className="sec-icon-wrap">🔑</div>
            <div>
              <h2 className="sec-title">AI Engine &amp; Fallback API Keys</h2>
              <p className="sec-desc">Configure primary Gemini credentials plus Groq/OpenRouter region fallback keys.</p>
            </div>
          </div>

          <div className="card-fields-grid">
            <div className="form-group">
              <div className="label-row">
                <label className="form-label">Gemini API Key (Primary)</label>
                {form.gemini_configured ? (
                  <span className="badge badge-green">✓ Active &amp; Verified</span>
                ) : (
                  <span className="badge badge-orange">Key Required</span>
                )}
              </div>
              <div className="input-with-action">
                <input
                  type={showGeminiKey ? 'text' : 'password'}
                  className="form-input"
                  value={form.gemini_api_key}
                  onChange={set('gemini_api_key')}
                  placeholder="Paste your Google Gemini API key (AIzaSy…)"
                  autoComplete="off"
                />
                <button
                  type="button"
                  className="toggle-vis-btn"
                  onClick={() => setShowGeminiKey(v => !v)}
                  title={showGeminiKey ? 'Hide key' : 'Show key'}
                >
                  {showGeminiKey ? '🙈' : '👁️'}
                </button>
              </div>
            </div>

            <div className="form-group">
              <div className="label-row">
                <label className="form-label">Groq API Key (Automatic Fallback)</label>
                {form.groq_configured ? (
                  <span className="badge badge-green">✓ Active &amp; Configured</span>
                ) : (
                  <span className="badge badge-gray">Optional</span>
                )}
              </div>
              <div className="input-with-action">
                <input
                  type={showGroqKey ? 'text' : 'password'}
                  className="form-input"
                  value={form.groq_api_key}
                  onChange={set('groq_api_key')}
                  placeholder="Paste Groq API key (gsk_…)"
                  autoComplete="off"
                />
                <button
                  type="button"
                  className="toggle-vis-btn"
                  onClick={() => setShowGroqKey(v => !v)}
                  title={showGroqKey ? 'Hide key' : 'Show key'}
                >
                  {showGroqKey ? '🙈' : '👁️'}
                </button>
              </div>
            </div>

            <div className="form-group">
              <div className="label-row">
                <label className="form-label">OpenRouter API Key (Optional Fallback)</label>
                {form.openrouter_configured && (
                  <span className="badge badge-green">✓ Configured</span>
                )}
              </div>
              <input
                type="password"
                className="form-input"
                value={form.openrouter_api_key}
                onChange={set('openrouter_api_key')}
                placeholder="Optional OpenRouter key (sk-or-…)"
                autoComplete="off"
              />
            </div>

            <div className="form-group">
              <div className="label-row">
                <label className="form-label">Search API Key (SerpAPI — Optional)</label>
                {form.search_api_configured && (
                  <span className="badge badge-green">✓ Configured</span>
                )}
              </div>
              <input
                type="password"
                className="form-input"
                value={form.search_api_key}
                onChange={set('search_api_key')}
                placeholder="Leave blank to use verified MRO catalog & DuckDuckGo"
                autoComplete="off"
              />
            </div>

            <div className="form-group">
              <label className="form-label">Primary Discovery Provider</label>
              <select className="form-select" value={form.search_engine} onChange={set('search_engine')}>
                <option value="duckduckgo">AI Discovery + Verified HAL MRO Catalog (Default)</option>
                <option value="serpapi">SerpAPI (Requires SerpAPI Key)</option>
              </select>
            </div>
          </div>
        </div>

        {/* Section 2: Automated Schedule */}
        <div className="settings-card">
          <div className="card-section-header">
            <div className="sec-icon-wrap">🗓️</div>
            <div>
              <h2 className="sec-title">Weekly Automation Schedule</h2>
              <p className="sec-desc">Configure automated execution cadence via Windows Task Scheduler.</p>
            </div>
          </div>

          <div className="card-fields-grid">
            <div className="two-col-row">
              <div className="form-group">
                <label className="form-label">Publication Day of Week</label>
                <select className="form-select" value={form.schedule_day} onChange={set('schedule_day')}>
                  {DAYS.map(d => <option key={d}>{d}</option>)}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Target Execution Time</label>
                <input
                  type="time"
                  className="form-input"
                  value={form.schedule_time}
                  onChange={set('schedule_time')}
                />
              </div>
            </div>

            <div className="schedule-command-box">
              <div className="cmd-header">
                <span>⚡ Windows Task Scheduler Execution Command:</span>
                <button
                  type="button"
                  className="copy-cmd-btn"
                  onClick={handleCopyCmd}
                >
                  {copied ? '✓ Copied!' : '📋 Copy Command'}
                </button>
              </div>
              <code className="cmd-code-text">
                d:\Hobby\AI_NEWSLETTER\venv\Scripts\python.exe d:\Hobby\AI_NEWSLETTER\backend\scheduler\auto_generate.py --template modern
              </code>
            </div>
          </div>
        </div>

        {/* Section 3: Publication & Email Notifications */}
        <div className="settings-card">
          <div className="card-section-header">
            <div className="sec-icon-wrap">📰</div>
            <div>
              <h2 className="sec-title">Publication &amp; Administrator Alerts</h2>
              <p className="sec-desc">Configure newsletter metadata and SMTP server notifications.</p>
            </div>
          </div>

          <div className="card-fields-grid">
            <div className="two-col-row">
              <div className="form-group">
                <label className="form-label">Newsletter Title</label>
                <input
                  type="text"
                  className="form-input"
                  value={form.hal_newsletter_title}
                  onChange={set('hal_newsletter_title')}
                />
              </div>
              <div className="form-group">
                <label className="form-label">Administrator Email (Alert Recipient)</label>
                <input
                  type="email"
                  className="form-input"
                  value={form.admin_email}
                  onChange={set('admin_email')}
                  placeholder="admin@hal-india.co.in"
                />
              </div>
            </div>

            <div className="two-col-row">
              <div className="form-group">
                <label className="form-label">SMTP Host</label>
                <input type="text" className="form-input" value={form.smtp_host} onChange={set('smtp_host')} />
              </div>
              <div className="form-group">
                <label className="form-label">SMTP Port</label>
                <input type="number" className="form-input" value={form.smtp_port} onChange={set('smtp_port')} />
              </div>
            </div>

            <div className="two-col-row">
              <div className="form-group">
                <label className="form-label">SMTP Username</label>
                <input
                  type="text"
                  className="form-input"
                  value={form.smtp_user}
                  onChange={set('smtp_user')}
                  placeholder="notifications@domain.com"
                  autoComplete="off"
                />
              </div>
              <div className="form-group">
                <label className="form-label">SMTP Password / App Password</label>
                <input
                  type="password"
                  className="form-input"
                  value={form.smtp_password}
                  onChange={set('smtp_password')}
                  placeholder="••••••••••••"
                  autoComplete="off"
                />
              </div>
            </div>
          </div>
        </div>

        <div className="settings-action-bar">
          <button type="submit" className="btn btn-navy btn-lg" disabled={saving}>
            {saving ? <><span className="spinner" /> Saving Configuration…</> : '💾 Save All Settings to .env'}
          </button>
        </div>

      </form>
    </div>
  )
}
