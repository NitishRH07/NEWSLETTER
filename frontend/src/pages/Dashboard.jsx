import { useState, useEffect, useRef, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { newsletterApi } from '../services/api'
import GenerateButton from '../components/GenerateButton'
import StatusLog from '../components/StatusLog'
import ToolCard from '../components/ToolCard'
import './Dashboard.css'

function getWeekLabel() {
  const now = new Date()
  const start = new Date(now.getFullYear(), 0, 1)
  const week = Math.ceil(((now - start) / 86400000 + start.getDay() + 1) / 7)
  return `Week ${week}, ${now.getFullYear()}`
}

export default function Dashboard() {
  const navigate = useNavigate()

  // State
  const [generating, setGenerating] = useState(false)
  const [currentStep, setCurrentStep] = useState(null)
  const [genError, setGenError] = useState(null)
  const [logs, setLogs] = useState([])
  const [newsletter, setNewsletter] = useState(null)
  const [tools, setTools] = useState([])
  const [previewHtml, setPreviewHtml] = useState(null)
  const [showPreview, setShowPreview] = useState(false)
  const [toast, setToast] = useState(null)
  const [toolCount, setToolCount] = useState(3)
  const [pagesPerTool, setPagesPerTool] = useState(1)
  const [generationMode, setGenerationMode] = useState('direct') // 'direct' | 'custom'
  const [customPrompt, setCustomPrompt] = useState('')
  const [historyCount, setHistoryCount] = useState(0)
  const pollRef = useRef(null)

  // Load latest newsletter on mount
  useEffect(() => {
    loadLatest()
  }, [])

  const loadLatest = async () => {
    try {
      const res = await newsletterApi.list()
      const list = res.data?.newsletters || (Array.isArray(res.data) ? res.data : [])
      setHistoryCount(list.length)
      if (list.length > 0) {
        const latest = list[0]
        setNewsletter(latest)
        setTools(latest.tools || [])
      }
    } catch (_) {}
  }

  const showToast = (msg, type = 'success') => {
    setToast({ msg, type })
    setTimeout(() => setToast(null), 3500)
  }

  const addLog = (message, level = 'info') => {
    const timestamp = new Date().toLocaleTimeString()
    setLogs(l => [...l, { timestamp, message, level }])
  }

  const startPolling = useCallback((id) => {
    if (pollRef.current) clearInterval(pollRef.current)
    let lastMsg = ''
    pollRef.current = setInterval(async () => {
      try {
        const res = await newsletterApi.status(id)
        const { status, step, message, tools: toolData, newsletter_id } = res.data
        if (message && message !== lastMsg) {
          lastMsg = message
          addLog(message, status === 'error' ? 'error' : 'info')
        }
        if (step) setCurrentStep(step)
        if (status === 'complete' || status === 'error') {
          clearInterval(pollRef.current)
          setGenerating(false)
          if (status === 'complete') {
            setCurrentStep(null)
            addLog('Newsletter generated successfully!', 'success')
            showToast('Newsletter compiled successfully!', 'success')
            const finalId = newsletter_id || id
            try {
              const fresh = await newsletterApi.get(finalId)
              setNewsletter(fresh.data)
              setTools(fresh.data.tools || toolData || [])
            } catch (_) {
              setNewsletter({ ...(res.data.newsletter || {}), id: finalId })
              setTools(toolData || [])
            }
          } else {
            setGenError(res.data.error || 'Generation failed')
            addLog('Generation failed: ' + (res.data.error || 'Unknown error'), 'error')
          }
        }
      } catch (_) {}
    }, 2000)
  }, [])

  useEffect(() => () => clearInterval(pollRef.current), [])

  const handleGenerate = async () => {
    setGenerating(true)
    setGenError(null)
    setLogs([])
    setTools([])
    setNewsletter(null)
    setShowPreview(false)

    const modeLabel = generationMode === 'custom' && customPrompt.trim()
      ? `Custom Focus ("${customPrompt.trim().slice(0, 32)}...")`
      : 'Direct Auto-Discovery (HAL MRO)'

    const totalPagesTarget = toolCount * pagesPerTool + 1
    addLog(`Initiating pipeline: ${toolCount} tool(s) × ${pagesPerTool} pg + AI Pulse Chart = ${totalPagesTarget}-page A4 PDF, ${modeLabel}…`, 'info')

    try {
      const res = await newsletterApi.generate({
        template: 'modern',
        tool_count: toolCount,
        pages_per_tool: pagesPerTool,
        generation_mode: generationMode,
        custom_prompt: customPrompt,
      })
      const id = res.data?.newsletter_id || res.data?.id || 'current'
      addLog('Workflow queued on backend daemon...', 'info')
      startPolling(id)
    } catch (err) {
      const msg = err.response?.data?.detail || err.message
      setGenError(msg)
      setGenerating(false)
      addLog('Failed to start: ' + msg, 'error')
    }
  }

  const handlePreview = async () => {
    if (!newsletter?.id) return
    try {
      const res = await newsletterApi.preview(newsletter.id)
      setPreviewHtml(res.data)
      setShowPreview(true)
    } catch (err) {
      showToast('Failed to load preview', 'error')
    }
  }

  const handleApprove = async () => {
    if (!newsletter?.id) return
    try {
      await newsletterApi.approve(newsletter.id)
      setNewsletter(n => ({ ...n, status: 'approved' }))
      showToast('Newsletter approved and finalized for distribution!', 'success')
      addLog('Newsletter approved and locked by administrator.', 'success')
    } catch (err) {
      showToast('Approval failed', 'error')
    }
  }

  const handleToolUpdate = (toolNum, data) => {
    setTools(ts => ts.map((t, i) => i === toolNum - 1 ? { ...t, ...data } : t))
    showToast('Tool content saved & PDF re-compiled', 'success')
  }

  const handleToolRegenerate = (toolNum) => {
    addLog(`Regenerating tool page ${toolNum}…`, 'info')
    setTimeout(() => loadLatest(), 5000)
  }

  const hasNewsletter = newsletter && tools.length > 0

  return (
    <div className="dashboard-container">
      {/* Toast */}
      {toast && (
        <div className="toast-container">
          <div className={`toast toast-${toast.type}`}>
            <span>{toast.type === 'success' ? '✓' : '⚠️'}</span>
            <span>{toast.msg}</span>
          </div>
        </div>
      )}

      {/* Header Banner */}
      <div className="dashboard-header-row">
        <div>
          <div className="dash-breadcrumb">
            <span>AEROSPACE AI DASHBOARD</span>
            <span>/</span>
            <span className="active">EDITION COMPILER</span>
          </div>
          <h1 className="dash-heading">HAL AI Tools Weekly</h1>
          <p className="dash-subheading">
            {getWeekLabel()} · Automated Discovery, Research, Verification &amp; 3-Page A4 PDF Compilation
          </p>
        </div>

        {newsletter && (
          <div className="header-status-pill">
            <span className={`badge badge-${newsletter.status === 'approved' ? 'green' : 'navy'}`}>
              {newsletter.status || 'DRAFT'}
            </span>
            <span className="issue-label">Issue #{String(newsletter.issue_number || 1).padStart(2, '0')}</span>
          </div>
        )}
      </div>

      {/* KPI Stats Ribbon */}
      <div className="stats-ribbon">
        <div className="stat-card">
          <div className="stat-label">Active Edition</div>
          <div className="stat-value">Issue #{String(newsletter?.issue_number || (historyCount + 1)).padStart(2, '0')}</div>
          <div className="stat-sub">{getWeekLabel()}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Archive Depth</div>
          <div className="stat-value">{historyCount} Issues</div>
          <div className="stat-sub">Recorded in SQLite</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Edition Focus</div>
          <div className="stat-value">HAL MRO Staff</div>
          <div className="stat-sub">14 Functional Departments · Plain English</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Security Protocol</div>
          <div className="stat-value" style={{ color: '#059669' }}>Enforced</div>
          <div className="stat-sub">HAL IT Classification Guard</div>
        </div>
      </div>

      {/* Generator Cockpit Card */}
      <section className="generator-cockpit">
        <div className="cockpit-inner">
          <div className="cockpit-badge">
            <span>🚀</span>
            <span>PIPELINE ORCHESTRATOR</span>
          </div>
          <h2 className="cockpit-title">Weekly Newsletter Generator</h2>
          <p className="cockpit-desc">
            Discover plain-English AI tools tailored for HAL&apos;s 14 Aircraft MRO departments, 
            verify live URLs, and compile an easy-to-read A4 PDF with the weekly OpenRouter usage chart.
          </p>

          {/* Tool Count & Generation Strategy Controls */}
          <div className="config-section-wrapper">
            {/* 1. Tool Count Selector */}
            <div className="count-picker-row">
              <div className="sub-picker-header">
                <span>📏</span>
                <span>Issue Page Count &amp; Tools:</span>
              </div>
              <div className="count-pill-grid">
                <button
                  type="button"
                  className={`count-pill-btn ${toolCount === 1 ? 'is-active' : ''}`}
                  onClick={() => setToolCount(1)}
                >
                  <span className="count-pill-main">1 Tool</span>
                  <span className="count-pill-sub">1-Page Spotlight</span>
                </button>
                <button
                  type="button"
                  className={`count-pill-btn ${toolCount === 2 ? 'is-active' : ''}`}
                  onClick={() => setToolCount(2)}
                >
                  <span className="count-pill-main">2 Tools</span>
                  <span className="count-pill-sub">2-Page Brief</span>
                </button>
                <button
                  type="button"
                  className={`count-pill-btn ${toolCount === 3 ? 'is-active' : ''}`}
                  onClick={() => setToolCount(3)}
                >
                  <span className="count-pill-main">3 Tools (Standard)</span>
                  <span className="count-pill-sub">Full Issue</span>
                </button>
              </div>
            </div>

            {/* 2. Editorial Depth per Tool Selector */}
            <div className="count-picker-row">
              <div className="sub-picker-header" style={{ justifyContent: 'space-between' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span>📑</span>
                  <span>Editorial Depth per Tool:</span>
                </div>
                <span style={{ fontSize: '11px', color: '#38bdf8', fontWeight: '800' }}>
                  Total: {toolCount * pagesPerTool + 1} Pages A4 PDF (incl. AI Pulse Graph)
                </span>
              </div>
              <div className="depth-pill-grid">
                <button
                  type="button"
                  className={`depth-pill-btn ${pagesPerTool === 1 ? 'is-active' : ''}`}
                  onClick={() => setPagesPerTool(1)}
                >
                  <span className="count-pill-main">📄 1 Page per Tool (Executive Spotlight)</span>
                  <span className="count-pill-sub">Dense single-page layout with 5 capabilities, workplace impact &amp; dual prompts</span>
                </button>
                <button
                  type="button"
                  className={`depth-pill-btn ${pagesPerTool === 2 ? 'is-active' : ''}`}
                  onClick={() => setPagesPerTool(2)}
                >
                  <span className="count-pill-main">📑 2 Pages per Tool (Deep-Dive Dossier)</span>
                  <span className="count-pill-sub">Includes Part 2 Onboarding Masterclass, 3 Department Prompts &amp; Benchmarks</span>
                </button>
              </div>
            </div>

            {/* 3. Generation Mode Selector */}
            <div className="gen-mode-section">
              <div className="sub-picker-header">
                <span>⚡</span>
                <span>Select Generation Strategy:</span>
              </div>
              <div className="gen-mode-tabs">
                <button
                  type="button"
                  className={`mode-tab-card ${generationMode === 'direct' ? 'is-active' : ''}`}
                  onClick={() => setGenerationMode('direct')}
                >
                  <span className="mode-tab-icon">⚡</span>
                  <div className="mode-tab-content">
                    <span className="mode-tab-title">Direct Auto-Generate</span>
                    <span className="mode-tab-desc">
                      Automated discovery of currently active, high-value enterprise AI tools.
                    </span>
                  </div>
                </button>

                <button
                  type="button"
                  className={`mode-tab-card ${generationMode === 'custom' ? 'is-active' : ''}`}
                  onClick={() => setGenerationMode('custom')}
                >
                  <span className="mode-tab-icon">✍️</span>
                  <div className="mode-tab-content">
                    <span className="mode-tab-title">Custom Topic / Focus</span>
                    <span className="mode-tab-desc">
                      Type specific requirements, department needs, or exact tool names to feature.
                    </span>
                  </div>
                </button>
              </div>

              {/* Custom Prompt Box */}
              {generationMode === 'custom' && (
                <div className="custom-prompt-container">
                  <div className="custom-prompt-label">
                    <span>Target Topic, Department, or Specific Tools:</span>
                    <span>Optional &amp; Flexible</span>
                  </div>
                  <textarea
                    className="custom-prompt-textarea"
                    placeholder="e.g., Focus on plain-English tools for Aircraft Inspection checklists, Stores & Supply Chain Excel tracking, or NDT & QA report summarization..."
                    value={customPrompt}
                    onChange={(e) => setCustomPrompt(e.target.value)}
                    rows={3}
                  />
                  <div className="prompt-suggestions-row">
                    <span className="suggestions-tag">MRO Theme Tracks:</span>
                    <button
                      type="button"
                      className="prompt-chip"
                      onClick={() => setCustomPrompt('Focus on easy AI tools for Technical Records, maintenance manuals, and SOP flowchart creation')}
                    >
                      📋 Theme A: Technical Records
                    </button>
                    <button
                      type="button"
                      className="prompt-chip"
                      onClick={() => setCustomPrompt('Focus on plain-English AI helpers for Stores & Supply Chain inventory tracking and vendor quote comparison')}
                    >
                      📦 Theme B: Stores &amp; Supply Chain
                    </button>
                    <button
                      type="button"
                      className="prompt-chip"
                      onClick={() => setCustomPrompt('Focus on AI tools for Engine, Avionics, Landing Gear, and Mechanical Maintenance shift handover notes')}
                    >
                      🔧 Theme C: Shop-Floor Handover
                    </button>
                    <button
                      type="button"
                      className="prompt-chip"
                      onClick={() => setCustomPrompt('Focus on easy AI tools for Aircraft Induction, NDT inspection checklists, and Quality Assurance reporting')}
                    >
                      ✈ Theme D: QA &amp; NDT Reporting
                    </button>
                    <button
                      type="button"
                      className="prompt-chip"
                      onClick={() => setCustomPrompt('Focus on easy AI tools for Planning & Production Control, visual SOP diagrams, and Ground/Flight Testing reports')}
                    >
                      ✅ Theme E: Planning &amp; Training
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Action Button & Stepper */}
          <GenerateButton
            loading={generating}
            currentStep={currentStep}
            error={genError}
            onClick={() => handleGenerate()}
          />
        </div>
      </section>

      {/* Telemetry Stream Log */}
      <StatusLog logs={logs} />

      {/* Generated Tools & Review Section */}
      {hasNewsletter && (
        <section className="review-section">
          <div className="section-header-bar">
            <div>
              <h2 className="section-title">
                <span>Issue #{String(newsletter.issue_number || 1).padStart(2, '0')}</span> — Documented AI Tools
              </h2>
              <p className="section-sub">
                Each tool below occupies exactly 1 page in the generated {tools.length}-page A4 PDF. Edit content or regenerate individual tools as needed.
              </p>
            </div>

            <div className="review-action-group">
              <button className="btn btn-outline" onClick={handlePreview}>
                <span>👁️</span> <span>Full Preview</span>
              </button>
              <button
                className="btn btn-navy"
                onClick={() => newsletterApi.download(newsletter.id)}
                title="Download formatted print-ready PDF"
              >
                <span>📥</span> <span>Download PDF</span>
              </button>
              <button
                className="btn btn-navy"
                style={{ backgroundColor: '#1e3a8a', color: '#fff' }}
                onClick={() => newsletterApi.downloadWord(newsletter.id)}
                title="Download editable Microsoft Word document"
              >
                <span>📄</span> <span>Download Word (.docx)</span>
              </button>
              {newsletter.status !== 'approved' && (
                <button className="btn btn-primary" onClick={handleApprove}>
                  <span>✓</span> <span>Approve Newsletter</span>
                </button>
              )}
            </div>
          </div>

          {/* 3 Tool Cards Grid */}
          <div className="tool-cards-grid">
            {tools.map((tool, idx) => (
              <ToolCard
                key={tool.name || idx}
                tool={tool}
                toolNum={idx + 1}
                newsletterId={newsletter.id}
                onRegenerate={handleToolRegenerate}
                onUpdate={handleToolUpdate}
              />
            ))}
          </div>
        </section>
      )}

      {/* Full Preview Modal */}
      {showPreview && previewHtml && (
        <div className="preview-modal-overlay" onClick={() => setShowPreview(false)}>
          <div className="preview-modal-shell" onClick={e => e.stopPropagation()}>
            <div className="preview-modal-bar">
              <div className="preview-bar-left">
                <span className="dot-green" />
                <span className="bar-title">Interactive PDF Preview — Issue #{newsletter?.issue_number}</span>
                <span className="badge badge-navy">HAL MRO EDITION</span>
              </div>
              <div className="preview-bar-right">
                <button
                  className="btn btn-navy btn-sm"
                  onClick={() => newsletterApi.download(newsletter?.id)}
                >
                  📥 Download PDF
                </button>
                <button
                  className="btn btn-navy btn-sm"
                  style={{ backgroundColor: '#1e3a8a', color: '#fff' }}
                  onClick={() => newsletterApi.downloadWord(newsletter?.id)}
                >
                  📄 Download Word (.docx)
                </button>
                <button className="modal-close" onClick={() => setShowPreview(false)}>×</button>
              </div>
            </div>
            <div className="preview-iframe-wrapper">
              <iframe
                srcDoc={previewHtml}
                title="Full A4 Newsletter Preview"
                className="preview-iframe-element"
              />
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
