import { useState } from 'react'
import { useResults } from '../context/ResultsContext'
import { fusedReport } from '../api/client'
import Gauge from '../components/Gauge'
import Spinner from '../components/Spinner'
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  ResponsiveContainer, Tooltip,
  PieChart, Pie, Cell,
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
} from 'recharts'

const META = {
  voice:  { label:'Voice Analysis',    icon:'🎙️', weight:0.35, desc:'752 acoustic biomarkers via Praat', color:'#00d4aa' },
  spiral: { label:'Spiral Drawing',    icon:'🌀', weight:0.20, desc:'HOG tremor analysis on spiral',     color:'#7c3aed' },
  wave:   { label:'Wave Drawing',      icon:'〰️', weight:0.20, desc:'HOG tremor analysis on wave',       color:'#7c3aed' },
  tablet: { label:'Tablet Kinematics', icon:'📄', weight:0.25, desc:'Pressure & velocity kinematics',    color:'#f59e0b' },
}

const LEVEL_CFG = {
  high:     { color:'#f43f5e', bg:'rgba(244,63,94,0.06)',  border:'rgba(244,63,94,0.2)',  icon:'🔴', text:"Parkinson's Risk Detected",    rec:"Urgent referral to a neurologist is recommended. Seek comprehensive clinical evaluation including motor function tests, imaging, and DaTscan." },
  moderate: { color:'#f59e0b', bg:'rgba(245,158,11,0.06)', border:'rgba(245,158,11,0.2)', icon:'🟡', text:'Moderate Risk — Monitor Closely', rec:"Schedule a follow-up assessment in 3–6 months. Track symptom progression and document any changes in motor function, speech, or writing." },
  low:      { color:'#00d4aa', bg:'rgba(0,212,170,0.05)',  border:'rgba(0,212,170,0.18)', icon:'🟢', text:'Low Risk — Healthy Patterns',    rec:"No immediate action required. Continue regular check-ups. Maintain physical and cognitive activity as preventive measures." },
}

const AGREEMENT_TEXT = {
  full_positive:     "All modalities agree: Parkinson's indicators present.",
  full_negative:     "All modalities agree: No Parkinson's indicators detected.",
  majority_positive: "Majority of modalities indicate Parkinson's risk.",
  majority_negative: 'Majority of modalities indicate healthy patterns.',
}

export default function DiagnosticReport() {
  const { voiceResult, spiralResult, waveResult, tabletResult, fusedResult, setFusedResult } = useResults()
  const [loading, setLoading] = useState(false)
  const [error,   setError]   = useState(null)

  // Voice Assistant Integration
  const [voiceAssistantResults, setVoiceAssistantResults] = useState(null)

  const available = {
    voice:  voiceResult?.risk  ?? null,
    spiral: spiralResult?.risk ?? null,
    wave:   waveResult?.risk   ?? null,
    tablet: tabletResult?.risk ?? null,
  }
  const hasAny = Object.values(available).some(v => v !== null)
  const r = fusedResult

  // Update voice assistant when fused results are available
  if (r && !voiceAssistantResults) {
    const formattedResults = {
      voice: voiceResult ? {
        prediction: voiceResult.risk > 0.5 ? 1 : 0,
        confidence: voiceResult.confidence || 0.8,
        risk: voiceResult.risk
      } : null,
      drawing: (spiralResult || waveResult) ? {
        prediction: (spiralResult?.risk || waveResult?.risk) > 0.5 ? 1 : 0,
        confidence: (spiralResult?.confidence || waveResult?.confidence) || 0.8,
        risk: (spiralResult?.risk || waveResult?.risk) || 0
      } : null,
      tablet: tabletResult ? {
        prediction: tabletResult.risk > 0.5 ? 1 : 0,
        confidence: tabletResult.confidence || 0.8,
        risk: tabletResult.risk
      } : null,
      overallRisk: r.risk >= 0.65 ? 'High Risk' : r.risk >= 0.45 ? 'Moderate Risk' : 'Low Risk',
      confidence: r.confidence || 0.8
    };
    setVoiceAssistantResults(formattedResults);
  }

  async function handleGenerate() {
    setLoading(true); setError(null)
    try {
      const { data } = await fusedReport(available)
      setFusedResult(data)
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    } finally { setLoading(false) }
  }

  const radarData = r
    ? Object.entries(r.scores).map(([k, v]) => ({ subject: META[k]?.label ?? k, risk: Math.round(v*100), fullMark:100 }))
    : []

  // Donut data for modality weights
  const weightData = r
    ? Object.entries(r.weights_used).map(([k, w]) => ({
        name: META[k]?.label ?? k, value: Math.round(w*100), color: META[k]?.color ?? '#94a3b8'
      }))
    : []

  // Bar data for risk breakdown
  const barData = r
    ? Object.entries(r.scores).map(([k, v]) => ({
        name: META[k]?.icon + ' ' + (META[k]?.label.split(' ')[0] ?? k),
        value: Math.round(v*100),
        color: Math.round(v*100)>=65?'#f43f5e':Math.round(v*100)>=45?'#f59e0b':'#00d4aa',
      }))
    : []

  const lCfg = r ? LEVEL_CFG[r.risk_level] : null
  const fusedPct = r ? Math.round(r.fused_risk * 100) : 0

  return (
    <div className="pb-20 animate-fade-up">

      {/* ── Header ── */}
      <div className="flex items-center gap-3 mb-7">
        <div className="w-11 h-11 rounded-2xl flex items-center justify-center text-xl"
          style={{ background:'rgba(0,212,170,0.1)', border:'1px solid rgba(0,212,170,0.2)' }}>📊</div>
        <div>
          <h2 className="text-xl font-bold text-white font-display">Diagnostic Report</h2>
          <p className="text-sm text-slate-400">Weighted fusion of all analysed modalities · AUC-weighted ensemble</p>
        </div>
      </div>

      {/* ── Modality status cards ── */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-7">
        {Object.entries(META).map(([key, { label, icon, weight, desc, color }]) => {
          const val  = available[key]
          const done = val !== null
          const pct  = done ? Math.round(val * 100) : null
          const col  = done ? (pct>=65?'#f43f5e':pct>=45?'#f59e0b':'#00d4aa') : '#334155'
          return (
            <div key={key} className="rounded-2xl p-4 transition-all"
              style={{
                background: done ? `rgba(${pct>=65?'244,63,94':pct>=45?'245,158,11':'0,212,170'},0.05)` : 'rgba(255,255,255,0.15)',
                border: `1px solid ${done ? col+'40' : 'rgba(255,255,255,0.15)'}`,
                opacity: done ? 1 : 0.45,
              }}>
              <div className="flex items-center justify-between mb-2.5">
                <span className="text-xl">{icon}</span>
                {done
                  ? <span className="text-xs font-semibold px-2 py-0.5 rounded-full" style={{ background:col+'20', color:col }}>✓ Done</span>
                  : <span className="text-xs text-slate-400 px-2 py-0.5 rounded-full border border-white/5">Pending</span>
                }
              </div>
              <div className="text-sm font-semibold text-white font-display">{label}</div>
              <div className="text-[10px] text-slate-400 mt-0.5 mb-2">{desc}</div>
              {done ? (
                <>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-slate-400">Risk</span>
                    <span className="font-bold" style={{ color:col }}>{pct}%</span>
                  </div>
                  <div className="progress-bar">
                    <div className="progress-fill" style={{ width:`${pct}%`, background:`linear-gradient(90deg,${col}88,${col})` }} />
                  </div>
                </>
              ) : (
                <div className="text-xs text-slate-300 mt-1">Weight: {Math.round(weight*100)}%</div>
              )}
            </div>
          )
        })}
      </div>

      {!hasAny && (
        <div className="rounded-3xl p-16 text-center"
          style={{ background:'rgba(255,255,255,0.15)', border:'2px dashed rgba(255,255,255,0.15)' }}>
          <div className="text-5xl mb-4 animate-float inline-block">📊</div>
          <div className="text-xl font-semibold text-white font-display mb-2">No results yet</div>
          <div className="text-sm text-slate-400">Complete Voice or Drawing analysis first, then come back here.</div>
        </div>
      )}

      {hasAny && !r && (
        <div className="text-center mt-4">
          <button onClick={handleGenerate} disabled={loading}
            className="inline-flex items-center gap-3 px-10 py-4 rounded-2xl text-base font-bold transition-all disabled:opacity-40 relative overflow-hidden group"
            style={{ background:'linear-gradient(135deg,rgba(0,212,170,0.15),rgba(124,58,237,0.15))', border:'1px solid rgba(0,212,170,0.35)', color:'#00d4aa' }}>
            <span className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity"
              style={{ background:'linear-gradient(135deg,rgba(0,212,170,0.08),rgba(124,58,237,0.08))' }} />
            <span className="relative flex items-center gap-3">
              🧬 {loading ? 'Generating…' : `Generate Fused Report (${Object.values(available).filter(v=>v!==null).length} modalities)`}
            </span>
          </button>
        </div>
      )}

      {error && <div className="rounded-2xl p-4 text-sm text-rose-300 mt-4"
        style={{ background:'rgba(244,63,94,0.06)', border:'1px solid rgba(244,63,94,0.2)' }}>⚠️ {error}</div>}
      {loading && <Spinner text="Fusing modality scores with AUC-weighted ensemble…" />}

      {r && lCfg && (
        <div className="space-y-5 mt-2">

          {/* ── Main banner ── */}
          <div className="rounded-3xl p-10 text-center relative overflow-hidden"
            style={{ background:lCfg.bg, border:`1px solid ${lCfg.border}` }}>
            <div className="absolute inset-0 opacity-5"
              style={{ background:`radial-gradient(circle at 50% 0%, ${lCfg.color}, transparent 60%)` }} />
            {/* Animated scan line */}
            <div className="absolute inset-0 overflow-hidden pointer-events-none opacity-10">
              <div style={{ height:2, background:`linear-gradient(90deg,transparent,${lCfg.color},transparent)`, animation:'scan-line 3s ease-in-out infinite' }} />
            </div>
            <div className="relative">
              <div className="text-5xl mb-4">{lCfg.icon}</div>
              <h3 className="text-3xl font-bold font-display mb-2" style={{ color:lCfg.color }}>{lCfg.text}</h3>
              <p className="text-slate-400 text-sm mb-2">
                Based on {r.n_modalities} modalit{r.n_modalities===1?'y':'ies'}
              </p>
              <p className="text-slate-400 text-xs mb-8 max-w-lg mx-auto">
                {AGREEMENT_TEXT[r.agreement] ?? r.agreement.replace(/_/g,' ')}
              </p>
              <div className="flex justify-center">
                <Gauge risk={r.fused_risk} label="Fused Risk Score" size={260} />
              </div>
              {/* Fused score bar */}
              <div className="max-w-xs mx-auto mt-5">
                <div className="flex justify-between text-xs mb-1.5">
                  <span className="text-slate-400">Combined risk</span>
                  <span style={{ color:lCfg.color }}>{fusedPct}%</span>
                </div>
                <div className="progress-bar">
                  <div className="progress-fill" style={{ width:`${fusedPct}%`, background:`linear-gradient(90deg,${lCfg.color}55,${lCfg.color})` }} />
                </div>
              </div>
            </div>
          </div>

          {/* ── Row 2: Breakdown bar + Radar ── */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {/* Bar breakdown */}
            <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
              <h3 className="text-sm font-semibold text-white font-display mb-5">📊 Modality Risk Breakdown</h3>
              <ResponsiveContainer width="100%" height={210}>
                <BarChart data={barData} margin={{ top:5, right:10, bottom:30, left:-10 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.15)" vertical={false} />
                  <XAxis dataKey="name" tick={{ fill:'#64748b', fontSize:9 }} axisLine={false} tickLine={false}
                    angle={-15} textAnchor="end" interval={0} />
                  <YAxis domain={[0,100]} tick={{ fill:'#475569', fontSize:9 }} axisLine={false} tickLine={false}
                    tickFormatter={v=>`${v}%`} />
                  <Tooltip formatter={(v)=>`${v}%`}
                    contentStyle={{ background:'#0a0a14', border:'1px solid rgba(255,255,255,0.15)', borderRadius:10, fontSize:10, color:'#e2e8f0' }} />
                  <Bar dataKey="value" radius={[6,6,0,0]} maxBarSize={50}>
                    {barData.map((e,i) => <Cell key={i} fill={e.color} fillOpacity={0.85} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>

              {/* Detailed rows */}
              <div className="space-y-3 mt-5">
                {Object.entries(r.scores).map(([k,v]) => {
                  const pct = Math.round(v*100)
                  const col = pct>=65?'#f43f5e':pct>=45?'#f59e0b':'#00d4aa'
                  const w   = r.weights_used[k]
                  return (
                    <div key={k}>
                      <div className="flex justify-between text-sm mb-1.5">
                        <span className="text-slate-300 flex items-center gap-2 text-xs">
                          {META[k]?.icon} {META[k]?.label}
                          <span className="text-slate-300">· {Math.round(w*100)}% weight</span>
                        </span>
                        <span className="font-bold font-display text-sm" style={{ color:col }}>{pct}%</span>
                      </div>
                      <div className="progress-bar">
                        <div className="progress-fill" style={{ width:`${pct}%`, background:`linear-gradient(90deg,${col}55,${col})` }} />
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>

            {/* Radar */}
            {radarData.length >= 2 ? (
              <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                <h3 className="text-sm font-semibold text-white font-display mb-4">🕸️ Modality Risk Radar</h3>
                <ResponsiveContainer width="100%" height={240}>
                  <RadarChart data={radarData} margin={{ top:10, right:30, bottom:10, left:30 }}>
                    <PolarGrid stroke="rgba(255,255,255,0.15)" />
                    <PolarAngleAxis dataKey="subject" tick={{ fill:'#475569', fontSize:9, fontFamily:'Inter' }} />
                    <PolarRadiusAxis domain={[0,100]} tick={{ fill:'#334155', fontSize:8 }} axisLine={false} />
                    <Radar dataKey="risk" stroke={lCfg.color} fill={lCfg.color} fillOpacity={0.12} strokeWidth={2}
                      dot={{ fill:lCfg.color, r:4 }} />
                    <Tooltip formatter={v=>`${v}%`}
                      contentStyle={{ background:'#0a0a14', border:'1px solid rgba(255,255,255,0.15)', borderRadius:10, fontSize:10, color:'#e2e8f0' }} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="rounded-2xl p-6 flex items-center justify-center text-center"
                style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                <div>
                  <div className="text-3xl mb-3">🕸️</div>
                  <div className="text-sm text-slate-400">Radar requires 2+ modalities</div>
                </div>
              </div>
            )}
          </div>

          {/* ── Row 3: Weight donut + Clinical recommendation ── */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {/* Weight distribution donut */}
            {weightData.length > 0 && (
              <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                <h3 className="text-sm font-semibold text-white font-display mb-4">⚖️ Modality Weight Distribution</h3>
                <div className="flex items-center gap-6">
                  <PieChart width={160} height={160}>
                    <Pie data={weightData} cx={75} cy={75} innerRadius={45} outerRadius={70}
                      dataKey="value" animationBegin={0} animationDuration={900}>
                      {weightData.map((e,i) => <Cell key={i} fill={e.color} fillOpacity={0.85} />)}
                    </Pie>
                    <Tooltip formatter={v=>`${v}%`}
                      contentStyle={{ background:'#0a0a14', border:'1px solid rgba(255,255,255,0.15)', borderRadius:10, fontSize:10, color:'#e2e8f0' }} />
                  </PieChart>
                  <div className="flex flex-col gap-2">
                    {weightData.map(({ name, value, color }) => (
                      <div key={name} className="flex items-center gap-2">
                        <span className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ background:color }} />
                        <span className="text-xs text-slate-400">{name}</span>
                        <span className="text-xs font-semibold ml-auto" style={{ color }}>{value}%</span>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="mt-4 p-3 rounded-xl text-xs text-slate-400"
                  style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                  Weights are normalized from validation-set AUC scores: Voice 0.904 · Tablet ~0.95 · Wave 0.811 · Spiral 0.772
                </div>
              </div>
            )}

            {/* Clinical recommendation */}
            <div className="rounded-2xl p-6" style={{ background:lCfg.bg, border:`1px solid ${lCfg.border}` }}>
              <h3 className="text-sm font-semibold text-white font-display mb-4 flex items-center gap-2">
                🏥 Clinical Recommendation
              </h3>
              <div className="text-3xl mb-3">{lCfg.icon}</div>
              <p className="text-sm text-slate-300 leading-relaxed mb-4">{lCfg.rec}</p>
              <div className="flex flex-col gap-2">
                {r.risk_level === 'high' && (
                  <>
                    <div className="flex items-start gap-2 text-xs text-slate-400">
                      <span className="text-rose-400 mt-0.5">→</span>Neurologist referral
                    </div>
                    <div className="flex items-start gap-2 text-xs text-slate-400">
                      <span className="text-rose-400 mt-0.5">→</span>MRI and DaTscan imaging
                    </div>
                    <div className="flex items-start gap-2 text-xs text-slate-400">
                      <span className="text-rose-400 mt-0.5">→</span>UPDRS motor assessment
                    </div>
                  </>
                )}
                {r.risk_level === 'moderate' && (
                  <>
                    <div className="flex items-start gap-2 text-xs text-slate-400">
                      <span className="text-amber-400 mt-0.5">→</span>Follow-up in 3–6 months
                    </div>
                    <div className="flex items-start gap-2 text-xs text-slate-400">
                      <span className="text-amber-400 mt-0.5">→</span>Monitor tremor frequency
                    </div>
                  </>
                )}
                {r.risk_level === 'low' && (
                  <>
                    <div className="flex items-start gap-2 text-xs text-slate-400">
                      <span className="text-teal-400 mt-0.5">→</span>Annual routine screening
                    </div>
                    <div className="flex items-start gap-2 text-xs text-slate-400">
                      <span className="text-teal-400 mt-0.5">→</span>Maintain physical activity
                    </div>
                  </>
                )}
              </div>
              <div className="mt-4 pt-3 border-t text-[10px] text-slate-300"
                style={{ borderColor:'rgba(255,255,255,0.15)' }}>
                ⚠️ This AI assessment is for research use only and must not replace clinical judgment.
              </div>
            </div>
          </div>

          {/* Regenerate button */}
          <div className="text-center">
            <button onClick={() => setFusedResult(null)}
              className="px-6 py-2.5 rounded-xl text-sm text-slate-400 hover:text-slate-300 transition-all"
              style={{ border:'1px solid rgba(255,255,255,0.15)' }}>
              ↩ Regenerate Report
            </button>
          </div>

          <p className="text-xs text-slate-300 text-center py-2">
            ⚠️ For research and educational use only — not a substitute for clinical diagnosis.
          </p>
        </div>
      )}
    </div>
  )
}
