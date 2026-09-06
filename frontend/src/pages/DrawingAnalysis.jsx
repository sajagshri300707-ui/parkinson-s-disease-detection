import { useState } from 'react'
import { useResults } from '../context/ResultsContext'
import { analyseDrawing, analyseTablet } from '../api/client'
import UploadZone from '../components/UploadZone'
import Spinner from '../components/Spinner'
import Gauge from '../components/Gauge'
import {
  AreaChart, Area, BarChart, Bar, Cell,
  XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  PieChart, Pie,
} from 'recharts'

const TABS = [
  { key:'spiral', icon:'🌀', label:'Spiral Drawing',    desc:'HOG feature extraction on hand-drawn spirals' },
  { key:'wave',   icon:'〰️', label:'Wave Drawing',      desc:'HOG feature extraction on hand-drawn waves'   },
  { key:'tablet', icon:'📄', label:'Tablet Kinematics', desc:'Pressure & velocity kinematic analysis'        },
]

/* ── Kinematic radar meta ──────────────────────────────────────── */
const KIN_META = {
  'Velocity Mean':     { ref:200,  max:500,   desc:'Mean pen speed' },
  'Velocity CV':       { ref:0.8,  max:3,     desc:'Speed variability' },
  'Pressure Mean':     { ref:0.5,  max:1,     desc:'Average pressure' },
  'Pressure CV':       { ref:0.3,  max:2,     desc:'Pressure variability' },
  'Jerk Mean':         { ref:5000, max:20000, desc:'Movement jerkiness' },
  'Smoothness Ratio':  { ref:3,    max:10,    desc:'Path tortuosity' },
  'Angle Change Mean': { ref:0.3,  max:1.5,   desc:'Direction variability' },
  'Duration (s)':      { ref:30,   max:120,   desc:'Total task time' },
}

/* ── Donut segment for confidence band ───────────────────────── */
function BandDonut({ risk, band }) {
  const pct = Math.round(risk * 100)
  const color = pct >= 58 ? '#f43f5e' : pct <= 38 ? '#00d4aa' : '#f59e0b'
  const bandLabel = band === 'high' ? 'High Risk' : band === 'low' ? 'Low Risk' : 'Borderline'
  const data = [{ value: pct }, { value: 100 - pct }]
  return (
    <div className="flex flex-col items-center">
      <PieChart width={180} height={180}>
        <defs>
          <linearGradient id="pieGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity={1} />
            <stop offset="100%" stopColor={color} stopOpacity={0.6} />
          </linearGradient>
        </defs>
        <Pie data={data} cx={85} cy={85} innerRadius={55} outerRadius={78}
          startAngle={90} endAngle={-270} dataKey="value"
          animationBegin={0} animationDuration={900}>
          <Cell fill="url(#pieGrad)" />
          <Cell fill="rgba(255,255,255,0.15)" />
        </Pie>
      </PieChart>
      <div className="text-center -mt-3">
        <div className="text-2xl font-bold font-display" style={{ color }}>{pct}%</div>
        <div className="text-xs text-slate-400 uppercase tracking-wider">{bandLabel}</div>
      </div>
    </div>
  )
}

/* ── Stroke path preview ─────────────────────────────────────── */
function StrokePath({ strokePath }) {
  if (!strokePath?.x?.length) return null
  const xs = strokePath.x, ys = strokePath.y
  const minX = Math.min(...xs), maxX = Math.max(...xs)
  const minY = Math.min(...ys), maxY = Math.max(...ys)
  const rngX = maxX - minX || 1, rngY = maxY - minY || 1
  const W = 200, H = 150
  const pts = xs.map((x, i) => `${((x - minX) / rngX * (W-20) + 10).toFixed(1)},${((ys[i] - minY) / rngY * (H-20) + 10).toFixed(1)}`).join(' ')
  return (
    <div className="rounded-xl overflow-hidden" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
      <p className="text-[10px] text-slate-400 px-3 pt-2 uppercase tracking-widest">Stroke Path</p>
      <svg viewBox={`0 0 ${W} ${H}`} width="100%" style={{ display:'block' }}>
        <polyline points={pts} fill="none" stroke="#7c3aed" strokeWidth="1.5"
          strokeOpacity="0.8" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </div>
  )
}

export default function DrawingAnalysis() {
  const { spiralResult, setSpiralResult, waveResult, setWaveResult, tabletResult, setTabletResult } = useResults()
  const [activeTab, setActiveTab] = useState('spiral')
  const [loading,   setLoading]   = useState(false)
  const [error,     setError]     = useState(null)
  const [files,     setFiles]     = useState({ spiral:null, wave:null, tablet:null })
  const [previews,  setPreviews]  = useState({ spiral:null, wave:null })

  // Voice Assistant Integration
  const [voiceAssistantResults, setVoiceAssistantResults] = useState(null)

  const getR = t => t==='spiral' ? spiralResult : t==='wave' ? waveResult : tabletResult
  const setR = (t, v) => t==='spiral' ? setSpiralResult(v) : t==='wave' ? setWaveResult(v) : setTabletResult(v)

  // Update voice assistant when results change
  const currentResult = getR(activeTab)
  if (currentResult && !voiceAssistantResults) {
    const formattedResults = {
      drawing: {
        prediction: currentResult.risk > 0.5 ? 1 : 0,
        confidence: currentResult.confidence || 0.8,
        risk: currentResult.risk
      },
      overallRisk: currentResult.risk >= 0.65 ? 'High Risk' : currentResult.risk >= 0.45 ? 'Moderate Risk' : 'Low Risk',
      confidence: currentResult.confidence || 0.8
    };
    setVoiceAssistantResults(formattedResults);
  }

  async function handleFile(f, tab) {
    setFiles(p => ({ ...p, [tab]:f }))
    setR(tab, null); setError(null)
    if (tab !== 'tablet') setPreviews(p => ({ ...p, [tab]:URL.createObjectURL(f) }))
  }

  async function handleAnalyse(tab) {
    const f = files[tab]; if (!f) return
    setLoading(true); setError(null)
    
    // Add timeout protection like VoiceAnalysis
    const timeoutPromise = new Promise((_, reject) =>
      setTimeout(() => reject(new Error('Request timeout - please try with a smaller file')), 60000)
    )
    
    try {
      const analysisPromise = tab === 'tablet' ? analyseTablet(f) : analyseDrawing(f, tab)
      const { data } = await Promise.race([analysisPromise, timeoutPromise])
      
      console.log(`${tab} analysis result:`, data) // Debug log
      setR(tab, data)
    } catch (e) {
      console.error(`${tab} analysis error:`, e) // Debug log
      setError(e.response?.data?.detail || e.message || 'Analysis failed - please try again')
    } finally { setLoading(false) }
  }

  const r    = getR(activeTab)
  const file = files[activeTab]
  const t    = TABS.find(x => x.key === activeTab)

  return (
    <div className="pb-20 animate-fade-up">

      {/* ── Header ── */}
      <div className="flex items-center gap-3 mb-7">
        <div className="w-11 h-11 rounded-2xl flex items-center justify-center text-xl"
          style={{ background:'rgba(124,58,237,0.1)', border:'1px solid rgba(124,58,237,0.25)' }}>✍️</div>
        <div>
          <h2 className="text-xl font-bold text-white font-display">Drawing Tremor Analysis</h2>
          <p className="text-sm text-slate-400">HOG features detect micro-tremors · Kinematic analysis via digitized tablet</p>
        </div>
      </div>

      {/* ── Tabs ── */}
      <div className="flex gap-2 mb-7 p-1 rounded-2xl w-fit flex-wrap"
        style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
        {TABS.map(({ key, icon, label }) => (
          <button key={key} onClick={() => { setActiveTab(key); setError(null) }}
            className="flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-medium transition-all duration-200"
            style={activeTab===key ? {
              background:'linear-gradient(135deg, rgba(0,212,170,0.12), rgba(124,58,237,0.12))',
              border:'1px solid rgba(0,212,170,0.3)', color:'#ffffff',
            } : { color:'#64748b', border:'1px solid transparent' }}>
            <span>{icon}</span><span>{label}</span>
            {getR(key) && <span className="w-1.5 h-1.5 rounded-full bg-teal-400 ml-1" />}
          </button>
        ))}
      </div>

      {/* ── Tablet panel ── */}
      {activeTab === 'tablet' ? (
        <TabletPanel
          file={files.tablet} result={tabletResult} loading={loading} error={error}
          onFile={f => handleFile(f,'tablet')}
          onAnalyse={() => handleAnalyse('tablet')}
          onClear={() => { setFiles(p => ({ ...p, tablet:null })); setTabletResult(null) }}
        />
      ) : !file ? (
        <div className="space-y-3">
          <div className="flex items-start gap-3 rounded-xl px-4 py-3 text-sm"
            style={{ background:'rgba(124,58,237,0.05)', border:'1px solid rgba(124,58,237,0.15)' }}>
            <span>ℹ️</span>
            <span className="text-slate-400 text-xs">{t.desc}{activeTab==='spiral'
              ? ' — Draw an Archimedean spiral from centre outward on white paper. Photograph flat under good lighting.'
              : ' — Draw a continuous wave (repeating sine-curve) across a blank page. Keep spacing even.'}</span>
          </div>
          <UploadZone accept=".png,.jpg,.jpeg,.webp" onFile={f=>handleFile(f,activeTab)}
            icon={t.icon} label={`Upload your ${t.label.toLowerCase()}`}
            subLabel="PNG · JPG · WEBP" hint="White background · any pen colour" />
        </div>
      ) : (
        <div className="space-y-5">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {/* Image preview */}
            <div className="rounded-2xl p-5" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
              <p className="text-xs font-medium uppercase tracking-widest text-slate-400 mb-3">Preview</p>
              <div className="rounded-xl overflow-hidden bg-white/5 mb-4 flex items-center justify-center" style={{ minHeight:200 }}>
                <img src={previews[activeTab]} alt="Drawing preview" className="max-h-64 w-full object-contain" />
              </div>
              <div className="flex gap-3">
                <button onClick={() => handleAnalyse(activeTab)} disabled={loading}
                  className="flex-1 py-3.5 rounded-xl text-sm font-semibold transition-all disabled:opacity-40"
                  style={{ background:'linear-gradient(135deg,rgba(0,212,170,0.15),rgba(124,58,237,0.15))', border:'1px solid rgba(0,212,170,0.3)', color:'#00d4aa' }}>
                  {loading ? 'Analysing…' : '🔬 Analyse Drawing'}
                </button>
                <button onClick={() => { setFiles(p=>({...p,[activeTab]:null})); setR(activeTab,null) }}
                  className="px-6 py-3.5 rounded-xl text-sm text-slate-400 transition-all hover:text-slate-300"
                  style={{ border:'1px solid rgba(255,255,255,0.15)' }}>Clear</button>
              </div>
            </div>

            {/* Result column */}
            <div className="flex flex-col gap-4">
              {error && <div className="rounded-2xl p-4 text-sm text-rose-300"
                style={{ background:'rgba(244,63,94,0.06)', border:'1px solid rgba(244,63,94,0.2)' }}>⚠️ {error}</div>}
              {loading && <Spinner text="Extracting HOG features…" />}
              {r && (
                <>
                  {/* Band donut */}
                  <div className="rounded-2xl p-5 flex flex-col items-center"
                    style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                    <h3 className="text-sm font-bold text-white font-display mb-3 self-start">📊 Risk Assessment</h3>
                    <BandDonut risk={r.risk} band={r.band} />
                    <div className="mt-3 text-center">
                      <div className="text-sm font-semibold text-white">
                        {r.label === 'parkinson' ? "Parkinson's Detected" : 'Healthy Pattern'}
                      </div>
                      <div className="text-xs text-slate-400 mt-0.5">{t.label} HOG classification</div>
                    </div>
                  </div>

                  {/* Stats */}
                  <div className="rounded-2xl p-5 grid grid-cols-2 gap-3"
                    style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                    {[
                      ['Raw Prob',   `${(r.raw_prob*100).toFixed(1)}%`,  '#94a3b8'],
                      ['Cal Risk',   `${(r.risk*100).toFixed(1)}%`,      r.risk>=0.5?'#f43f5e':'#00d4aa'],
                      ['Ink Density',`${r.dark_pct}%`,                   '#94a3b8'],
                      ['Confidence', r.band,                             r.band==='high'?'#f43f5e':r.band==='low'?'#00d4aa':'#f59e0b'],
                    ].map(([lbl,val,col]) => (
                      <div key={lbl} className="text-center">
                        <div className="text-xl font-bold font-display" style={{ color:col }}>{val}</div>
                        <div className="text-[10px] text-slate-400 uppercase tracking-wider">{lbl}</div>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          </div>

          {r && (
            <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
              <h3 className="text-sm font-bold text-white font-display mb-3">🎯 Full Risk Gauge</h3>
              <div className="flex justify-center">
                <Gauge risk={r.risk} label={`${t.label} Risk`} size={250} />
              </div>
              <div className="mt-4 p-4 rounded-xl text-xs text-slate-400"
                style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                <p className="font-semibold text-slate-400 mb-1">How HOG analysis works</p>
                <p>Histogram of Oriented Gradients (HOG) captures the micro-tremor signature in the pen strokes. Parkinson's patients exhibit irregular spacing and frequency variation. The model was trained on {activeTab==='spiral'?72:72} real patient {activeTab} drawings.</p>
              </div>
            </div>
          )}

          <p className="text-xs text-slate-300 text-center py-2">
            ⚠️ For research and educational use only — not a substitute for clinical diagnosis.
          </p>
        </div>
      )}
    </div>
  )
}

/* ── Tablet sub-panel ──────────────────────────────────────────── */
function TabletPanel({ file, result:r, loading, error, onFile, onAnalyse, onClear }) {
  const velData = r?.velocity_series
    ? r.velocity_series.times.map((t,i) => ({ t:+t.toFixed(2), v:+(r.velocity_series.values[i]).toFixed(3) }))
    : []
  const prData  = r?.pressure_series
    ? r.pressure_series.times.map((t,i) => ({ t:+t.toFixed(2), v:+(r.pressure_series.values[i]).toFixed(4) }))
    : []

  const radarData = r ? Object.entries(r.metrics).map(([k, v]) => {
    const max = KIN_META[k]?.max ?? 1
    return { subject: k.replace(' (s)',''), value: Math.min(100, Math.round((v/max)*100)) }
  }) : []

  const riskPct  = r ? Math.round(r.risk * 100) : 0
  const riskCol  = riskPct >= 65 ? '#f43f5e' : riskPct >= 45 ? '#f59e0b' : '#00d4aa'

  return !file ? (
    <div className="space-y-3">
      <div className="flex items-start gap-3 rounded-xl px-4 py-3 text-sm"
        style={{ background:'rgba(124,58,237,0.05)', border:'1px solid rgba(124,58,237,0.15)' }}>
        <span>ℹ️</span>
        <span className="text-slate-400 text-xs">Upload the raw .txt file from a digitized graphics tablet (x;y;button;pressure;tilt;timestamp). Extracts 30 kinematic features with 95% LOO accuracy.</span>
      </div>
      <UploadZone accept=".txt" onFile={onFile} icon="📄"
        label="Upload tablet .txt data file" subLabel=".txt format"
        hint="Format: x;y;button;pressure;tilt;timestamp per line" />
    </div>
  ) : (
    <div className="space-y-5">
      {/* File info + button */}
      <div className="rounded-2xl p-5" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
        <div className="flex items-center justify-between">
          <div>
            <p className="text-xs font-medium uppercase tracking-widest text-slate-400">File loaded</p>
            <p className="text-white font-semibold font-display mt-0.5">{file.name}</p>
            <p className="text-sm text-slate-400">{(file.size/1024).toFixed(1)} KB</p>
          </div>
          <span className="text-3xl">📄</span>
        </div>
        <div className="flex gap-3 mt-4">
          <button onClick={onAnalyse} disabled={loading}
            className="flex-1 py-3.5 rounded-xl text-sm font-semibold transition-all disabled:opacity-40"
            style={{ background:'linear-gradient(135deg,rgba(0,212,170,0.15),rgba(124,58,237,0.15))', border:'1px solid rgba(0,212,170,0.3)', color:'#00d4aa' }}>
            {loading ? 'Analysing…' : '🔬 Analyse Kinematics'}
          </button>
          <button onClick={onClear} className="px-6 py-3.5 rounded-xl text-sm text-slate-400 hover:text-slate-300 transition-all"
            style={{ border:'1px solid rgba(255,255,255,0.15)' }}>Clear</button>
        </div>
      </div>

      {error && <div className="rounded-2xl p-4 text-sm text-rose-300" style={{ background:'rgba(244,63,94,0.06)', border:'1px solid rgba(244,63,94,0.2)' }}>⚠️ {error}</div>}
      {loading && <Spinner text="Extracting 30 kinematic features…" />}

      {r && (
        <>
          {/* Row 1: Result + Gauge */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div className="rounded-2xl p-7 relative overflow-hidden"
              style={{
                background:`linear-gradient(135deg, rgba(${riskPct>=50?'244,63,94':'0,212,170'},0.07), transparent)`,
                border:`1px solid ${riskPct>=50?'rgba(244,63,94,0.25)':'rgba(0,212,170,0.25)'}`,
              }}>
              <div className="text-4xl mb-3">{riskPct>=65?'🔴':riskPct>=45?'🟡':'🟢'}</div>
              <h3 className="text-xl font-bold font-display mb-1" style={{ color:riskCol }}>
                {r.label==='parkinson'?"Parkinson's Detected":"Healthy Pattern"}
              </h3>
              <p className="text-slate-400 text-sm mb-5">Kinematic analysis · {r.n_points} data points</p>
              <div className="flex gap-6 flex-wrap">
                <div>
                  <div className="text-2xl font-bold font-display" style={{ color:riskCol }}>{riskPct}%</div>
                  <div className="text-[10px] text-slate-400 uppercase tracking-wider">Risk</div>
                </div>
                <div>
                  <div className="text-2xl font-bold font-display text-white">{(r.confidence*100).toFixed(1)}%</div>
                  <div className="text-[10px] text-slate-400 uppercase tracking-wider">Confidence</div>
                </div>
                <div>
                  <div className="text-2xl font-bold font-display text-white">{r.n_points}</div>
                  <div className="text-[10px] text-slate-400 uppercase tracking-wider">Points</div>
                </div>
              </div>
              <div className="mt-4 progress-bar">
                <div className="progress-fill" style={{ width:`${riskPct}%`, background:`linear-gradient(90deg, ${riskCol}88, ${riskCol})` }} />
              </div>
            </div>
            <div className="rounded-2xl flex items-center justify-center py-4"
              style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
              <Gauge risk={r.risk} label="Kinematic Risk" size={240} />
            </div>
          </div>

          {/* Row 2: Velocity + Pressure charts */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {velData.length > 0 && (
              <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                <h3 className="text-sm font-bold text-white font-display mb-1">🏃 Velocity Profile</h3>
                <p className="text-[11px] text-slate-400 mb-4">Pen tip speed over time (px/ms)</p>
                <ResponsiveContainer width="100%" height={160}>
                  <AreaChart data={velData} margin={{ top:5, right:5, bottom:5, left:-15 }}>
                    <defs>
                      <linearGradient id="velGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%"   stopColor="#7c3aed" stopOpacity={0.4} />
                        <stop offset="100%" stopColor="#7c3aed" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.15)" />
                    <XAxis dataKey="t" tick={{ fill:'#475569', fontSize:9 }} axisLine={false} tickLine={false}
                      label={{ value:'Time', position:'insideBottomRight', fill:'#475569', fontSize:9 }} />
                    <YAxis tick={{ fill:'#475569', fontSize:9 }} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={{ background:'#0a0a14', border:'1px solid rgba(255,255,255,0.15)', borderRadius:10, fontSize:10, color:'#e2e8f0' }} />
                    <Area type="monotone" dataKey="v" stroke="#7c3aed" strokeWidth={1.5} fill="url(#velGrad)" dot={false} animationDuration={900} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
            {prData.length > 0 && (
              <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                <h3 className="text-sm font-bold text-white font-display mb-1">✏️ Pressure Profile</h3>
                <p className="text-[11px] text-slate-400 mb-4">Pen tip pressure over time</p>
                <ResponsiveContainer width="100%" height={160}>
                  <AreaChart data={prData} margin={{ top:5, right:5, bottom:5, left:-15 }}>
                    <defs>
                      <linearGradient id="prGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%"   stopColor="#f59e0b" stopOpacity={0.4} />
                        <stop offset="100%" stopColor="#f59e0b" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.15)" />
                    <XAxis dataKey="t" tick={{ fill:'#475569', fontSize:9 }} axisLine={false} tickLine={false} />
                    <YAxis tick={{ fill:'#475569', fontSize:9 }} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={{ background:'#0a0a14', border:'1px solid rgba(255,255,255,0.15)', borderRadius:10, fontSize:10, color:'#e2e8f0' }} />
                    <Area type="monotone" dataKey="v" stroke="#f59e0b" strokeWidth={1.5} fill="url(#prGrad)" dot={false} animationDuration={900} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          {/* Row 3: Kinematic metrics radar + bar */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {radarData.length >= 3 && (
              <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                <h3 className="text-sm font-bold text-white font-display mb-4">🕸️ Kinematic Radar</h3>
                <ResponsiveContainer width="100%" height={230}>
                  <RadarChart data={radarData} margin={{ top:10, right:30, bottom:10, left:30 }}>
                    <PolarGrid stroke="rgba(255,255,255,0.15)" />
                    <PolarAngleAxis dataKey="subject" tick={{ fill:'#475569', fontSize:9, fontFamily:'Inter' }} />
                    <PolarRadiusAxis domain={[0,100]} tick={false} axisLine={false} />
                    <Radar dataKey="value" stroke={riskCol} fill={riskCol} fillOpacity={0.12} strokeWidth={2}
                      dot={{ fill:riskCol, r:3 }} />
                    <Tooltip contentStyle={{ background:'#0a0a14', border:'1px solid rgba(255,255,255,0.15)', borderRadius:10, fontSize:10, color:'#e2e8f0' }} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            )}

            {/* Kinematic metric cards */}
            <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
              <h3 className="text-sm font-bold text-white font-display mb-4">📐 Kinematic Metrics</h3>
              <div className="grid grid-cols-2 gap-2.5">
                {Object.entries(r.metrics).map(([k, v]) => (
                  <div key={k} className="rounded-xl p-3 text-center"
                    style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                    <div className="text-lg font-bold text-white font-display">{v}</div>
                    <div className="text-[10px] text-slate-400 mt-0.5">{k}</div>
                    <div className="text-[9px] text-slate-300">{KIN_META[k]?.desc}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Stroke path */}
          {r.stroke_path && (
            <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
              <h3 className="text-sm font-bold text-white font-display mb-4">🖊️ Reconstructed Stroke Path</h3>
              <StrokePath strokePath={r.stroke_path} />
            </div>
          )}
        </>
      )}
    </div>
  )
}
