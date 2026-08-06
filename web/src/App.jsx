import { useState, useEffect, useRef } from 'react'
import './index.css'

const API = 'http://localhost:8000'

// ─────────────────────────────────────────────────────
// Utils & Helpers
// ─────────────────────────────────────────────────────
function scoreClass(s) {
  if (s == null) return ''
  if (s >= 70) return 'high'
  if (s >= 45) return 'mid'
  return 'low'
}
function tierLabel(t) {
  return { strong_match: 'Strong Match', needs_confirmation: 'Needs Review', rejected: 'Rejected' }[t] || t
}
function thinkingIcon(type) {
  return { stage: '⚙', listing: '🏠', complete: '✓', error: '⚠', done: '✓' }[type] || '·'
}

function ArrowIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
      <path d="M3 8h10M9 4l4 4-4 4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
  )
}

// ─────────────────────────────────────────────────────
// The floating input card with Center Mode Tabs (No Icons)
// ─────────────────────────────────────────────────────
function InputCard({
  mode,
  setMode,
  onSubmit,
  loading,
  compact = false,
}) {
  const [text, setText] = useState('')
  const textareaRef = useRef(null)

  const autoResize = () => {
    const ta = textareaRef.current
    if (!ta) return
    ta.style.height = 'auto'
    ta.style.height = Math.min(ta.scrollHeight, 160) + 'px'
  }

  const submit = () => {
    if (text.trim() && !loading) {
      onSubmit(text.trim(), mode)
      setText('')
      if (textareaRef.current) textareaRef.current.style.height = 'auto'
    }
  }

  const onKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit() }
  }

  const isLaw = mode === 'law'

  return (
    <div className="input-card">
      {!compact && (
        <div className="input-tabs-row">
          <button
            type="button"
            className={`input-tab-btn ${!isLaw ? 'active' : ''}`}
            onClick={() => { setMode('search'); setText('') }}
          >
            Vancouver Rental Search
          </button>
          <button
            type="button"
            className={`input-tab-btn ${isLaw ? 'active' : ''}`}
            onClick={() => { setMode('law'); setText('') }}
          >
            BC Tenancy Law Q&amp;A
          </button>
        </div>
      )}

      <textarea
        ref={textareaRef}
        id="requirement-input"
        className="input-textarea"
        placeholder={
          isLaw
            ? "Ask any question about BC Tenancy Law (e.g. Can a landlord enter without notice?)..."
            : "e.g. 2-bed near Broadway SkyTrain, max $2800, no basement..."
        }
        value={text}
        onChange={(e) => { setText(e.target.value); autoResize() }}
        onKeyDown={onKey}
        disabled={loading}
        rows={compact ? 1 : 2}
      />

      <div className="input-footer">
        <div className="input-icons">
          <button
            className="icon-btn"
            title="Sample question"
            type="button"
            onClick={() => {
              if (isLaw) {
                setText('Can a landlord enter without notice in BC?')
              } else {
                setText('2-bed near Broadway SkyTrain, max $2800, no basement')
              }
            }}
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <circle cx="8" cy="8" r="6.5" stroke="currentColor" strokeWidth="1.5"/>
              <path d="M8 7v4M8 5.5v.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
            </svg>
          </button>
          <button className="icon-btn" title="Clear" type="button" onClick={() => setText('')}>
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M4 4l8 8M12 4l-8 8" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
            </svg>
          </button>
        </div>

        <button
          id="send-btn"
          className="send-btn"
          onClick={submit}
          disabled={loading || !text.trim()}
          type="button"
        >
          {loading ? <span className="spinner" /> : <ArrowIcon />}
        </button>
      </div>
    </div>
  )
}

// ─────────────────────────────────────────────────────
// Hero Screen
// ─────────────────────────────────────────────────────
function HeroScreen({ mode, setMode, onSubmit, loading }) {
  const isLaw = mode === 'law'

  const lawChips = [
    'How much can a landlord charge for a security deposit?',
    'Can a landlord enter without notice in BC?',
    'How much notice is required to end a tenancy?',
    'What are my rights if my landlord increases rent?',
  ]

  return (
    <section className="hero-section">
      <h1 className="hero-title">
        Rental complexity<br />
        turned into <em>Clarity</em>
      </h1>

      <InputCard
        mode={mode}
        setMode={setMode}
        onSubmit={onSubmit}
        loading={loading}
      />

      <div className="hero-footer-area">
        {isLaw ? (
          <div className="law-chips" style={{ justifyContent: 'center', marginBottom: 0 }}>
            {lawChips.map((c, i) => (
              <button
                key={i}
                type="button"
                className="law-chip"
                onClick={() => onSubmit(c, 'law')}
              >
                {c}
              </button>
            ))}
          </div>
        ) : (
          <p className="hero-sub">
            Describe what you're looking for in plain English.<br />
            Watch the AI research, screen, and rank Vancouver listings for you.
          </p>
        )}
      </div>
    </section>
  )
}

// ─────────────────────────────────────────────────────
// Score bars
// ─────────────────────────────────────────────────────
function ScoreBars({ dims }) {
  if (!dims?.length) return null
  return (
    <div className="score-bars-mini">
      {dims.map((d, i) => {
        const c = scoreClass(d.raw_score)
        return (
          <div key={i} className="score-bar-row">
            <span className="score-bar-name">{d.name.split(' ')[0]}</span>
            <div className="score-bar-track">
              <div className={`score-bar-fill ${c}`} style={{ width: `${d.raw_score}%` }} />
            </div>
            <span className="score-bar-val">{Math.round(d.raw_score)}</span>
          </div>
        )
      })}
    </div>
  )
}

// ─────────────────────────────────────────────────────
// Single Result Card
// ─────────────────────────────────────────────────────
function ResultCard({ item, rank }) {
  const [open, setOpen] = useState(false)
  const { listing, screening, report } = item
  const score = screening?.composite_score
  const sc = scoreClass(score)

  return (
    <div className="result-card" id={`result-card-${rank}`}>
      <div className="result-card-top">
        <div className="result-rank-score">
          <span className="result-rank">#{rank}</span>
          <div className={`result-score-circle ${sc}`}>
            {score != null ? Math.round(score) : '—'}
          </div>
        </div>

        <div className="result-main">
          <div className={`result-tier ${screening?.tier}`}>
            {tierLabel(screening?.tier)}
          </div>
          <h3 className="result-title">{listing.title}</h3>
          <div className="result-meta">
            {listing.neighbourhood && <span>📍 {listing.neighbourhood}</span>}
            {listing.bedrooms != null && <span>🛏 {listing.bedrooms} bed</span>}
            <span>🔗 {listing.source}</span>
          </div>
          <div className="result-price">
            ${listing.price?.toLocaleString()}<span>/mo</span>
          </div>
          <ScoreBars dims={screening?.dimension_scores} />

          {screening?.rejection_reasons?.map((r, i) => (
            <div key={i} style={{ fontSize:'0.82rem', color:'var(--red)', marginTop:6 }}>✕ {r}</div>
          ))}
          {screening?.confirmation_items?.map((c, i) => (
            <div key={i} style={{ fontSize:'0.82rem', color:'var(--amber)', marginTop:6 }}>⚠ {c}</div>
          ))}

          {listing.url && (
            <a href={listing.url} target="_blank" rel="noopener noreferrer" className="result-link">
              View on Craigslist ↗
            </a>
          )}
        </div>
      </div>

      {report && (
        <>
          <div className="report-toggle-row" onClick={() => setOpen(!open)} id={`report-toggle-${rank}`}>
            <span>🔬 Research report</span>
            <span>{open ? '▲' : '▼'}</span>
          </div>
          {open && <div className="report-body">{report}</div>}
        </>
      )}
    </div>
  )
}

// ─────────────────────────────────────────────────────
// Chat Area (Thinking Stream + Results / Law Answer)
// ─────────────────────────────────────────────────────
function ChatArea({ query, queryType, events, results, lawAnswer, runStatus }) {
  const [thoughtsOpen, setThoughtsOpen] = useState(true)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [events, results, lawAnswer])

  const isLive = runStatus === 'running'

  return (
    <div className="chat-layout">
      {/* User Query Bubble */}
      <div className="query-bubble">
        <div className="query-bubble-text">{query}</div>
      </div>

      {/* Thinking Stream */}
      {events.length > 0 && (
        <div className="thinking-block">
          <div
            className={`thinking-header ${thoughtsOpen ? '' : 'collapsed'}`}
            onClick={() => setThoughtsOpen(!thoughtsOpen)}
          >
            <span className={`thinking-dot ${isLive ? 'live' : ''}`} />
            {isLive ? 'Thinking...' : 'Thought process'}
            <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style={{marginLeft:'auto'}}>
              <path d="M2 4l4 4 4-4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
          </div>
          {thoughtsOpen && (
            <div className="thinking-lines">
              {events.map((ev, i) => (
                <div key={i} className="thinking-line">
                  <span className="icon">{thinkingIcon(ev.event)}</span>
                  {ev.message || ev.status || ev.event}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Law Answer Card (when queryType === 'law') */}
      {queryType === 'law' && lawAnswer && (
        <div className="law-answer-card" id="law-answer">
          <p className="law-answer-q">&ldquo;{query}&rdquo;</p>
          <div className="law-answer-text">{lawAnswer}</div>
        </div>
      )}

      {/* Rental Results (when queryType === 'search') */}
      {queryType === 'search' && results.length > 0 && (
        <>
          <p className="results-label">
            {results.length} listing{results.length !== 1 ? 's' : ''} ranked by AI score
          </p>
          {results.map((item, i) => (
            <ResultCard key={i} item={item} rank={i + 1} />
          ))}
        </>
      )}

      {/* Error */}
      {runStatus === 'failed' && (
        <div className="error-block">
          ⚠ The agent encountered an error. Check that all API keys are set and try again.
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  )
}

// ─────────────────────────────────────────────────────
// Root Application
// ─────────────────────────────────────────────────────
export default function App() {
  const [activeTab, setActiveTab] = useState('search') // 'search' | 'law'
  const [chatActive, setChatActive] = useState(false)
  const [query, setQuery] = useState('')
  const [queryType, setQueryType] = useState('search')
  const [events, setEvents] = useState([])
  const [results, setResults] = useState([])
  const [lawAnswer, setLawAnswer] = useState(null)
  const [runStatus, setRunStatus] = useState('idle')
  const [loading, setLoading] = useState(false)
  const esRef = useRef(null)

  useEffect(() => () => esRef.current?.close(), [])

  const handleSubmit = async (text, mode) => {
    setLoading(true)
    setQuery(text)
    setQueryType(mode)
    setEvents([])
    setResults([])
    setLawAnswer(null)
    setRunStatus('running')
    setChatActive(true)
    esRef.current?.close()

    if (mode === 'law') {
      // Direct RAG Law query
      setEvents([
        { event: 'stage', message: 'Searching BC Residential Tenancy Act with ChromaDB vector embeddings...' },
        { event: 'stage', message: 'Synthesizing legal citation and summary with Gemini 2.0 Flash...' }
      ])
      try {
        const res = await fetch(`${API}/law-query`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ question: text }),
        })
        const data = await res.json()
        setLawAnswer(data.answer || data.error || 'No answer found.')
        setRunStatus('complete')
        setEvents((prev) => [...prev, { event: 'complete', message: 'Legal analysis complete with RTA citations.' }])
      } catch (err) {
        setRunStatus('failed')
        setEvents((prev) => [...prev, { event: 'error', message: `Law query failed: ${err.message}` }])
      } finally {
        setLoading(false)
      }
      return
    }

    // Rental Search Pipeline with SSE Stream
    try {
      const res = await fetch(`${API}/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ requirement: text }),
      })
      const data = await res.json()
      const id = data.run_id

      const es = new EventSource(`${API}/stream/${id}`)
      esRef.current = es

      es.onmessage = (e) => {
        const payload = JSON.parse(e.data)

        if (payload.event === 'done' || payload.event === 'complete') {
          setRunStatus(payload.status === 'failed' ? 'failed' : 'complete')
          setEvents((prev) => [...prev, payload])
          es.close()
          fetch(`${API}/results/${id}`)
            .then((r) => r.json())
            .then((d) => setResults(d.results || []))
          return
        }
        if (payload.event === 'error') {
          setRunStatus('failed')
          setEvents((prev) => [...prev, payload])
          es.close()
          return
        }
        setEvents((prev) => [...prev, payload])
      }

      es.onerror = () => { setRunStatus('failed'); es.close() }

    } catch (err) {
      setRunStatus('failed')
      setEvents([{ event: 'error', message: `Failed to reach API: ${err.message}` }])
    } finally {
      setLoading(false)
    }
  }

  const resetToHero = () => {
    setChatActive(false)
    setEvents([])
    setResults([])
    setLawAnswer(null)
    setRunStatus('idle')
    esRef.current?.close()
  }

  return (
    <>
      <div className="page-bg" aria-hidden="true" />
      <div className="app-wrapper">
        {/* Navbar — Clean & uncluttered */}
        <nav className="navbar">
          <button
            className="navbar-logo btn-ghost"
            style={{ background:'none', border:'none', cursor:'pointer', fontFamily:'Inter,sans-serif', fontWeight:600, fontSize:'0.92rem' }}
            onClick={resetToHero}
          >
            BC RENTAL <em style={{color:'var(--text-muted)',fontStyle:'normal'}}>AGENT</em>
          </button>
          <div className="navbar-right">
            <a href="http://localhost:8000/docs" target="_blank" rel="noopener noreferrer" className="btn">
              API Docs ↗
            </a>
          </div>
        </nav>

        {/* Main Content */}
        {!chatActive ? (
          <HeroScreen
            mode={activeTab}
            setMode={setActiveTab}
            onSubmit={handleSubmit}
            loading={loading}
          />
        ) : (
          <>
            <ChatArea
              query={query}
              queryType={queryType}
              events={events}
              results={results}
              lawAnswer={lawAnswer}
              runStatus={runStatus}
            />
            {/* Sticky input bar at bottom for follow-up prompts */}
            <div className="chat-input-bar">
              <InputCard
                mode={queryType}
                setMode={setActiveTab}
                onSubmit={handleSubmit}
                loading={loading}
                compact
              />
            </div>
          </>
        )}
      </div>
    </>
  )
}
