import { useState, useRef, useCallback, useEffect } from 'react'
import { useResults } from '../context/ResultsContext'
import { useAuth } from '../context/useAuth'
import { analyseTapping } from '../api/client'
import { saveTestResult, getProfileAsDemographics } from '../lib/database'
import Gauge from '../components/Gauge'
import Spinner from '../components/Spinner'
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer,
  BarChart, Bar, Cell,
} from 'recharts'

const TEST_DURATION = 20  // seconds
const riskCfg = (r) => r >= 0.65
  ? { color: '#f43f5e', bg: 'rgba(244,63,94,0.08)', border: 'rgba(244,63,94,0.3)',  label: "Parkinson's Risk Detected",    icon: '🔴' }
  : r >= 0.45
  ? { color: '#f59e0b', bg: 'rgba(245,158,11,0.08)', border: 'rgba(245,158,11,0.3)', label: 'Borderline — Monitor Closely', icon: '🟡' }
  : { color: '#00d4aa', bg: 'rgba(0,212,170,0.08)',  border: 'rgba(0,212,170,0.3)',  label: 'Healthy — Normal Tapping',     icon: '🟢' }

export default function TappingTest() {
  const { tappingResult, setTappingResult } = useResults()
  const { user } = useAuth()

  // Test state
  const [phase, setPhase]         = useState('idle')   // idle | countdown | recording | done
  const [countdown, setCountdown] = useState(3)
  const [elapsed, setElapsed]     = useState(0)
  const [taps, setTaps]           = useState([])
  const [lastHand, setLastHand]   = useState(null)

  // Analysis state
  const [loading,  setLoading]  = useState(false)
  const [saving,   setSaving]   = useState(false)
  const [error,    setError]    = useState(null)
  const [saveSuccess, setSaveSuccess] = useState(false)

  const startTimeRef    = useRef(null)
  const timerRef        = useRef(null)
  const countdownRef    = useRef(null)
  const tapFlashRef     = useRef({ left: false, right: false })

  // Flash state for button feedback
  const [flashLeft,  setFlashLeft]  = useState(false)
  const [flashRight, setFlashRight] = useState(false)

  const startCountdown = () => {
    setPhase('countdown')
    setCountdown(3)
    setTaps([])
    setTappingResult(null)
    setError(null)
    let c = 3
    countdownRef.current = setInterval(() => {
      c -= 1
      setCountdown(c)
      if (c <= 0) {
        clearInterval(countdownRef.current)
        startRecording()
      }
    }, 1000)
  }

  const startRecording = () => {
    startTimeRef.current = performance.now()
    setPhase('recording')
    setElapsed(0)
    timerRef.current = setInterval(() => {
      const el = (performance.now() - startTimeRef.current) / 1000
      setElapsed(el)
      if (el >= TEST_DURATION) {
        clearInterval(timerRef.current)
        setPhase('done')
      }
    }, 50)
  }

  const handleTap = useCallback((hand) => {
    if (phase !== 'recording') return
    const ts = performance.now() - startTimeRef.current
    setTaps(prev => [...prev, { timestamp: ts, x: hand === 'left' ? 80 : 220, y: 100, hand }])
    setLastHand(hand)
    if (hand === 'left') { setFlashLeft(true); setTimeout(() => setFlashLeft(false), 120) }
    else                 { setFlashRight(true); setTimeout(() => setFlashRight(false), 120) }
  }, [phase])

  // Keyboard support (Z = left, M = right)
  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'z' || e.key === 'Z') handleTap('left')
      if (e.key === 'm' || e.key === 'M') handleTap('right')
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [handleTap])

  useEffect(() => {
    return () => { clearInterval(timerRef.current); clearInterval(countdownRef.current) }
  }, [])

  const handleAnalyse = async () => {
    if (taps.length < 4) { setError('Too few taps — please retry the test.'); return }
    setLoading(true); setError(null)
    try {
      const demo = await getProfileAsDemographics()
      const body = { taps, duration_s: TEST_DURATION, demographics: demo }
      const { data } = await analyseTapping(body)
      setTappingResult(data)
      if (user) {
        setSaving(true)
        await saveTestResult({
          test_type: 'tapping', risk: data.risk, band: data.band,
          label: data.label, raw_prob: data.raw_prob,
          tapping_metrics: data.features, result_data: data,
          duration: data.duration_s,
        })
        setSaving(false); setSaveSuccess(true)
        setTimeout(() => setSaveSuccess(false), 3000)
      }
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    } finally { setLoading(false) }
  }

  const reset = () => {
    clearInterval(timerRef.current); clearInterval(countdownRef.current)
    setPhase('idle'); setTaps([]); setElapsed(0); setTappingResult(null); setError(null)
  }

  const r   = tappingResult
  const cfg = r ? riskCfg(r.risk) : null
  const pct = Math.round((elapsed / TEST_DURATION) * 100)

  // ITI series for chart
  const itiSeries = taps.length > 1
    ? taps.slice(1).map((t, i) => ({ tap: i + 1, iti: +(t.timestamp - taps[i].timestamp).toFixed(0) }))
    : []

  const barData = r ? [
    { name: 'Tap Rate',   value: r.features.mean_tap_rate,        normal: r.feature_refs.mean_tap_rate?.normal          ?? true  },
    { name: 'Mean ITI',   value: +(r.features.mean_iti / 10).toFixed(1),  normal: r.feature_refs.mean_iti?.normal               ?? true  },
    { name: 'ITI CV',     value: +(r.features.cv_iti * 100).toFixed(1),   normal: r.feature_refs.cv_iti?.normal                 ?? true  },
    { name: 'Regularity', value: +(r.features.rhythm_regularity * 100).toFixed(1), normal: r.feature_refs.rhythm_regularity?.normal ?? true  },
  ] : []

  const card = { background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 16, padding: 24, marginBottom: 20 }

  return (
    <div style={{ paddingTop: 24, paddingBottom: 60 }}>

      {/* Instructions / Test UI */}
      <div style={card}>
        <h2 style={{ fontSize: 20, fontWeight: 700, color: '#f1f5f9', marginBottom: 6 }}>👆 Finger Tapping Test</h2>
        <p style={{ fontSize: 13, color: '#64748b', marginBottom: 20, lineHeight: 1.6 }}>
          Tap the two buttons alternately as fast as possible for {TEST_DURATION} seconds.
          Use index finger and thumb, or Z and M keys on keyboard.
        </p>

        {/* Countdown overlay */}
        {phase === 'countdown' && (
          <div style={{ textAlign: 'center', padding: '40px 0' }}>
            <p style={{ fontSize: 72, fontWeight: 900, color: '#00d4aa', lineHeight: 1 }}>{countdown}</p>
            <p style={{ fontSize: 16, color: '#64748b', marginTop: 12 }}>Get ready…</p>
          </div>
        )}

        {/* Tap interface */}
        {(phase === 'recording' || phase === 'done') && (
          <div>
            {/* Progress bar */}
            <div style={{ background: 'rgba(255,255,255,0.06)', borderRadius: 4, height: 6, marginBottom: 12, overflow: 'hidden' }}>
              <div style={{ height: '100%', width: `${Math.min(pct, 100)}%`, background: 'linear-gradient(90deg,#00d4aa,#7c3aed)', borderRadius: 4, transition: 'width .1s' }} />
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, color: '#64748b', marginBottom: 20 }}>
              <span>{Math.round(elapsed)}s / {TEST_DURATION}s</span>
              <span>{taps.length} taps · {taps.length > 0 ? (taps.length / Math.max(elapsed, 1)).toFixed(1) : '0'} t/s</span>
            </div>

            {/* Tap buttons */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 20 }}>
              {[
                { hand: 'left',  label: 'LEFT', key: 'Z', flash: flashLeft,  count: taps.filter(t => t.hand === 'left').length  },
                { hand: 'right', label: 'RIGHT', key: 'M', flash: flashRight, count: taps.filter(t => t.hand === 'right').length },
              ].map(({ hand, label, key, flash, count }) => (
                <button key={hand}
                  onPointerDown={() => handleTap(hand)}
                  disabled={phase === 'done'}
                  style={{
                    padding: '40px 0', borderRadius: 14, fontSize: 22, fontWeight: 800, cursor: phase === 'recording' ? 'pointer' : 'default',
                    border: `2px solid ${flash ? 'rgba(0,212,170,0.8)' : 'rgba(255,255,255,0.12)'}`,
                    background: flash
                      ? 'linear-gradient(135deg,rgba(0,212,170,0.25),rgba(124,58,237,0.15))'
                      : 'rgba(255,255,255,0.04)',
                    color: flash ? '#00d4aa' : '#64748b',
                    transform: flash ? 'scale(0.97)' : 'scale(1)',
                    transition: 'all .08s', userSelect: 'none', WebkitUserSelect: 'none',
                  }}>
                  <div>{label}</div>
                  <div style={{ fontSize: 13, fontWeight: 400, marginTop: 6, color: '#475569' }}>[{key}] · {count}</div>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Idle state */}
        {phase === 'idle' && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 12, marginBottom: 20 }}>
            {[
              { icon: '⏱️', t: '20 seconds', d: 'Tap as fast as you can for the full duration' },
              { icon: '🖐️', t: 'Alternate hands', d: 'Tap LEFT then RIGHT, alternating throughout' },
              { icon: '📱', t: 'One finger per button', d: 'Use index finger on each side' },
            ].map(({ icon, t, d }) => (
              <div key={t} style={{ background: 'rgba(255,255,255,0.03)', borderRadius: 10, padding: '12px 14px' }}>
                <p style={{ fontSize: 20, marginBottom: 4 }}>{icon}</p>
                <p style={{ fontSize: 13, color: '#e2e8f0', fontWeight: 600, marginBottom: 2 }}>{t}</p>
                <p style={{ fontSize: 11, color: '#64748b' }}>{d}</p>
              </div>
            ))}
          </div>
        )}

        {error && (
          <div style={{ background: 'rgba(244,63,94,0.1)', border: '1px solid rgba(244,63,94,0.3)', borderRadius: 8, padding: '10px 14px', marginBottom: 12 }}>
            <p style={{ fontSize: 13, color: '#f43f5e' }}>⚠️ {error}</p>
          </div>
        )}

        {/* Action buttons */}
        <div style={{ display: 'flex', gap: 12 }}>
          {phase === 'idle' && (
            <button onClick={startCountdown} style={{
              flex: 1, padding: '13px 0', borderRadius: 10, border: '1px solid rgba(0,212,170,0.3)',
              background: 'linear-gradient(135deg,rgba(0,212,170,0.15),rgba(124,58,237,0.15))',
              fontWeight: 600, fontSize: 15, color: '#e2e8f0', cursor: 'pointer',
            }}>Start Test</button>
          )}
          {phase === 'done' && !r && (
            <>
              <button onClick={handleAnalyse} disabled={loading} style={{
                flex: 1, padding: '13px 0', borderRadius: 10, border: '1px solid rgba(0,212,170,0.3)',
                background: 'linear-gradient(135deg,rgba(0,212,170,0.15),rgba(124,58,237,0.15))',
                fontWeight: 600, fontSize: 15, color: '#e2e8f0', cursor: loading ? 'wait' : 'pointer',
              }}>
                {loading ? <><Spinner /> Analysing…</> : `🧬 Analyse (${taps.length} taps)`}
              </button>
              <button onClick={reset} style={{
                padding: '13px 20px', borderRadius: 10, border: '1px solid rgba(255,255,255,0.1)',
                background: 'rgba(255,255,255,0.04)', color: '#94a3b8', cursor: 'pointer', fontSize: 14,
              }}>Retry</button>
            </>
          )}
          {r && (
            <button onClick={reset} style={{
              flex: 1, padding: '13px 0', borderRadius: 10, border: '1px solid rgba(255,255,255,0.1)',
              background: 'rgba(255,255,255,0.04)', color: '#94a3b8', cursor: 'pointer', fontSize: 14, fontWeight: 600,
            }}>Retake Test</button>
          )}
        </div>

        {saving && <p style={{ fontSize: 12, color: '#64748b', textAlign: 'center', marginTop: 8 }}>Saving…</p>}
        {saveSuccess && <p style={{ fontSize: 12, color: '#00d4aa', textAlign: 'center', marginTop: 8 }}>✓ Saved to history</p>}
      </div>

      {/* ── Results ── */}
      {r && cfg && (
        <>
          {/* Risk banner */}
          <div style={{ ...card, background: cfg.bg, border: `1px solid ${cfg.border}` }}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr auto', gap: 24, alignItems: 'center' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
                  <span style={{ fontSize: 28 }}>{cfg.icon}</span>
                  <div>
                    <p style={{ fontSize: 18, fontWeight: 700, color: cfg.color }}>{cfg.label}</p>
                    <p style={{ fontSize: 12, color: '#64748b', marginTop: 2 }}>
                      {r.n_taps} taps · {r.tap_rate_display} · {r.duration_s}s
                    </p>
                  </div>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 8 }}>
                  {[
                    { l: 'Tap Rate',    v: r.tap_rate_display },
                    { l: 'Mean ITI',    v: `${Math.round(r.features.mean_iti)}ms` },
                    { l: 'ITI CV',      v: (r.features.cv_iti * 100).toFixed(0) + '%' },
                    { l: 'Freeze %',    v: `${r.features.freeze_pct.toFixed(1)}%` },
                  ].map(({ l, v }) => (
                    <div key={l} style={{ background: 'rgba(255,255,255,0.05)', borderRadius: 8, padding: '8px 10px', textAlign: 'center' }}>
                      <p style={{ fontSize: 10, color: '#64748b' }}>{l}</p>
                      <p style={{ fontSize: 16, fontWeight: 700, color: '#e2e8f0' }}>{v}</p>
                    </div>
                  ))}
                </div>
              </div>
              <Gauge risk={r.risk} label="Tapping Risk" size={190} />
            </div>
          </div>

          {/* ITI over time chart */}
          {itiSeries.length > 2 && (
            <div style={card}>
              <p style={{ fontSize: 13, fontWeight: 600, color: '#94a3b8', marginBottom: 16, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
                Inter-Tap Interval Over Time
                <span style={{ fontSize: 11, color: '#475569', marginLeft: 8, textTransform: 'none' }}>
                  (increasing = slowing down = sequence effect)
                </span>
              </p>
              <ResponsiveContainer width="100%" height={160}>
                <LineChart data={itiSeries} margin={{ left: -10 }}>
                  <XAxis dataKey="tap" tick={{ fill: '#64748b', fontSize: 10 }} label={{ value: 'Tap #', position: 'insideBottomRight', fill: '#475569', fontSize: 11 }} />
                  <YAxis tick={{ fill: '#64748b', fontSize: 10 }} unit="ms" />
                  <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8 }} itemStyle={{ color: '#e2e8f0' }} formatter={v => [`${v}ms`, 'ITI']} />
                  <Line type="monotone" dataKey="iti" stroke="#7c3aed" strokeWidth={1.5} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Feature bar chart */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20 }}>
            <div style={card}>
              <p style={{ fontSize: 13, fontWeight: 600, color: '#94a3b8', marginBottom: 16, textTransform: 'uppercase', letterSpacing: '0.06em' }}>Key Metrics</p>
              <ResponsiveContainer width="100%" height={180}>
                <BarChart data={barData} margin={{ left: -15 }}>
                  <XAxis dataKey="name" tick={{ fill: '#64748b', fontSize: 10 }} />
                  <YAxis tick={{ fill: '#64748b', fontSize: 10 }} />
                  <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8 }} itemStyle={{ color: '#e2e8f0' }} />
                  <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                    {barData.map((d, i) => <Cell key={i} fill={d.normal ? '#00d4aa' : '#f43f5e'} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            {/* Feature detail cards */}
            <div style={card}>
              <p style={{ fontSize: 13, fontWeight: 600, color: '#94a3b8', marginBottom: 14, textTransform: 'uppercase', letterSpacing: '0.06em' }}>Clinical Markers</p>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {Object.entries(r.feature_refs).map(([key, { ref, normal }]) => (
                  <div key={key} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '6px 10px', borderRadius: 8, background: 'rgba(255,255,255,0.03)' }}>
                    <span style={{ fontSize: 12, color: '#94a3b8', textTransform: 'capitalize' }}>{key.replace(/_/g, ' ')}</span>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <span style={{ fontSize: 11, color: '#475569' }}>{ref}</span>
                      <span style={{ fontSize: 10, fontWeight: 700, color: normal ? '#00d4aa' : '#f43f5e', background: normal ? 'rgba(0,212,170,0.1)' : 'rgba(244,63,94,0.1)', padding: '2px 7px', borderRadius: 20 }}>
                        {normal ? 'NORMAL' : 'ABNORMAL'}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Clinical note */}
          <div style={{ ...card, background: 'rgba(124,58,237,0.05)', border: '1px solid rgba(124,58,237,0.2)' }}>
            <p style={{ fontSize: 13, fontWeight: 600, color: '#7c3aed', marginBottom: 8 }}>About this analysis</p>
            <p style={{ fontSize: 13, color: '#64748b', lineHeight: 1.7 }}>
              The finger tapping test (MDS-UPDRS item 3.4) assesses bradykinesia — the core motor
              sign of Parkinson's disease. Key markers are tapping speed, inter-tap interval variability (rhythm),
              sequence effect (progressive slowing), and hesitation pauses above 500ms.
              Model trained on clinical feature distributions from the mPower study (8,320 participants).
            </p>
          </div>
        </>
      )}
    </div>
  )
}
