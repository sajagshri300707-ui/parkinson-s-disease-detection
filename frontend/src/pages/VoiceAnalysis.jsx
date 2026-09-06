import { useState, useRef, useEffect } from 'react'
import { useResults } from '../context/ResultsContext'
import { useAuth } from '../context/AuthContext'
import { analyseVoice } from '../api/client'
import { saveTestResult } from '../lib/database'
import UploadZone from '../components/UploadZone'
import Spinner from '../components/Spinner'
import Gauge from '../components/Gauge'
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer,
  BarChart, Bar, Cell, CartesianGrid,
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
} from 'recharts'

/* ── Clinical reference data ──────────────────────────────────── */
const BIOMARKER_META = {
  'Jitter (%)': { ref: '< 1.04',   good: v => v < 1.04,           unit: '%',  max: 3,    desc: 'Cycle-to-cycle frequency variation' },
  'Shimmer':    { ref: '< 0.167',  good: v => v < 0.167,          unit: '',   max: 0.5,  desc: 'Amplitude perturbation ratio' },
  'HNR (dB)':  { ref: '> 20',     good: v => v > 20,             unit: 'dB', max: 35,   desc: 'Harmonic-to-noise ratio' },
  'PPE':        { ref: '< 0.18',   good: v => v < 0.18,           unit: '',   max: 0.5,  desc: 'Pitch period entropy' },
  'DFA':        { ref: '~0.72',    good: v => v > 0.6 && v < 0.85, unit: '',  max: 1,    desc: 'Detrended fluctuation analysis' },
  'RPDE':       { ref: '< 0.5',    good: v => v < 0.5,            unit: '',   max: 1,    desc: 'Recurrence period density entropy' },
  'NHR':        { ref: '< 0.03',   good: v => v < 0.03,           unit: '',   max: 0.1,  desc: 'Noise-to-harmonics ratio' },
  'Intensity':  { ref: '70–80 dB', good: v => v >= 65 && v <= 85, unit: 'dB', max: 100,  desc: 'Mean vocal intensity level' },
}

/* ── Spectrogram canvas ───────────────────────────────────────── */
function SpectrogramCanvas({ data }) {
  const canvasRef = useRef()
  useEffect(() => {
    if (!data || !canvasRef.current) return
    const canvas = canvasRef.current
    const ctx    = canvas.getContext('2d')
    const nMels  = data.length
    const nTime  = data[0]?.length ?? 0
    canvas.width  = nTime
    canvas.height = nMels
    const imgData = ctx.createImageData(nTime, nMels)
    for (let mel = 0; mel < nMels; mel++) {
      for (let t = 0; t < nTime; t++) {
        const val  = (data[nMels - 1 - mel][t] + 80) / 80  // -80..0 → 0..1
        const clamped = Math.max(0, Math.min(1, val))
        const idx  = (mel * nTime + t) * 4
        // Viridis-ish colormap
        imgData.data[idx]     = Math.round(clamped < 0.5 ? clamped * 2 * 68 : 68 + (clamped - 0.5) * 2 * 187)
        imgData.data[idx + 1] = Math.round(clamped < 0.5 ? clamped * 2 * 175 : 175 + (clamped - 0.5) * 2 * 25)
        imgData.data[idx + 2] = Math.round(clamped < 0.5 ? 115 + clamped * 2 * (-115 + 60) : 60 - (clamped - 0.5) * 2 * 60)
        imgData.data[idx + 3] = 255
      }
    }
    ctx.putImageData(imgData, 0, 0)
  }, [data])
  return <canvas ref={canvasRef} className="spectrogram-canvas" style={{ display:'block' }} />
}

/* ── Animated count-up number ─────────────────────────────────── */
function AnimatedNumber({ value, suffix = '', decimals = 0 }) {
  const [display, setDisplay] = useState(0)
  useEffect(() => {
    let start = 0; const end = parseFloat(value)
    const duration = 1200; const step = 16
    const inc = (end / duration) * step
    const timer = setInterval(() => {
      start += inc
      if (start >= end) { setDisplay(end); clearInterval(timer) }
      else setDisplay(start)
    }, step)
    return () => clearInterval(timer)
  }, [value])
  return <span>{display.toFixed(decimals)}{suffix}</span>
}

/* ── Risk label ───────────────────────────────────────────────── */
const riskConfig = (pct) => pct >= 65
  ? { color:'#f43f5e', label:"Parkinson's Risk Detected",     icon:'🔴', level:'high'     }
  : pct >= 45
  ? { color:'#f59e0b', label:"Borderline — Monitor Closely",  icon:'🟡', level:'moderate' }
  : { color:'#00d4aa', label:"Healthy — Low Risk Patterns",   icon:'🟢', level:'low'      }

/* ── Custom radar tick ─────────────────────────────────────────── */
const RadarTick = ({ payload, x, y, textAnchor }) => (
  <text x={x} y={y} textAnchor={textAnchor} fill="#64748b" fontSize={9} fontFamily="Inter">
    {payload.value}
  </text>
)

export default function VoiceAnalysis() {
  const { voiceResult, setVoiceResult } = useResults()
  const { user } = useAuth()
  const [loading,  setLoading]  = useState(false)
  const [saving, setSaving] = useState(false)
  const [error,    setError]    = useState(null)
  const [saveSuccess, setSaveSuccess] = useState(false)
  const [audioUrl, setAudioUrl] = useState(null)
  const [file,     setFile]     = useState(null)

  // Voice Assistant Integration
  const [voiceAssistantResults, setVoiceAssistantResults] = useState(null)

  // Update voice assistant when results change
  useEffect(() => {
    if (voiceResult) {
      const formattedResults = {
        voice: {
          prediction: voiceResult.risk > 0.5 ? 1 : 0,
          confidence: voiceResult.confidence || 0.8,
          risk: voiceResult.risk
        },
        overallRisk: voiceResult.risk >= 0.65 ? 'High Risk' : voiceResult.risk >= 0.45 ? 'Moderate Risk' : 'Low Risk',
        confidence: voiceResult.confidence || 0.8
      };
      setVoiceAssistantResults(formattedResults);
    }
  }, [voiceResult]);

  async function handleFile(f) {
    setFile(f); setAudioUrl(URL.createObjectURL(f))
    setVoiceResult(null); setError(null)
  }

  async function handleAnalyse() {
    if (!file) return
    setLoading(true); setError(null); setSaveSuccess(false)
    
    // Add timeout protection
    const timeoutPromise = new Promise((_, reject) =>
      setTimeout(() => reject(new Error('Request timeout - please try with a smaller file')), 60000)
    )
    
    try {
      const analysisPromise = analyseVoice(file)
      const { data } = await Promise.race([analysisPromise, timeoutPromise])
      
      console.log('Voice analysis result:', data) // Debug log
      setVoiceResult(data)

      // Save to database if user is authenticated
      if (user) {
        setSaving(true)
        const { error: saveError } = await saveTestResult({
          test_type: 'voice',
          risk: data.risk,
          band: data.risk >= 0.65 ? 'high' : data.risk >= 0.45 ? 'borderline' : 'low',
          label: data.risk >= 0.5 ? 'parkinson' : 'healthy',
          raw_prob: data.raw_prob || data.risk,
          features: data.biomarkers,
          result_data: data,
          test_duration_seconds: data.duration || null,
          file_size_bytes: file.size
        })

        if (saveError) {
          console.error('Error saving to database:', saveError)
        } else {
          setSaveSuccess(true)
          setTimeout(() => setSaveSuccess(false), 3000) // Hide success message after 3s
        }
        setSaving(false)
      }
    } catch (e) {
      console.error('Voice analysis error:', e) // Debug log
      setError(e.response?.data?.detail || e.message || 'Analysis failed - please try again')
    } finally { setLoading(false) }
  }

  const r    = voiceResult
  const risk = r?.risk ?? 0
  const pct  = Math.round(risk * 100)
  const cfg  = riskConfig(pct)

  const waveData = r?.waveform
    ? r.waveform.times.map((t, i) => ({ t: +t.toFixed(2), v: +r.waveform.values[i].toFixed(4) }))
    : []

  const bioBarData = r ? Object.entries(r.biomarkers).map(([k, v]) => ({
    name: k, value: v,
    good: BIOMARKER_META[k]?.good(v) ?? true,
    max:  BIOMARKER_META[k]?.max ?? 1,
  })) : []

  // Normalize biomarkers to 0–100 for radar
  const radarData = r ? Object.entries(r.biomarkers).map(([k, v]) => {
    const meta = BIOMARKER_META[k]
    const norm = meta ? Math.min(100, Math.round((v / meta.max) * 100)) : 50
    const goodNorm = meta?.good(v) ? norm : norm  // keep raw
    return { subject: k, value: goodNorm, good: meta?.good(v) ?? true }
  }) : []

  return (
    <div className="pb-20 animate-fade-up space-y-6">

      {/* ── Page header ── */}
      <div className="flex items-center gap-4 py-2">
        <div className="w-11 h-11 rounded-2xl flex items-center justify-center text-xl flex-shrink-0"
          style={{ background:'rgba(0,212,170,0.1)', border:'1px solid rgba(0,212,170,0.2)' }}>🎙️</div>
        <div>
          <h2 className="text-xl font-bold text-white font-display">Voice Biomarker Analysis</h2>
          <p className="text-sm text-slate-400 mt-0.5">752 acoustic biomarkers · Praat + Librosa extraction · Clinical grade</p>
        </div>
      </div>

      {/* ── Upload / Player ── */}
      {!file ? (
        <UploadZone
          accept=".wav,.mp3,.ogg,.flac,.m4a" onFile={handleFile} icon="🎙️"
          label="Upload a voice recording to begin"
          subLabel="WAV · MP3 · OGG · FLAC · M4A"
          hint='Say "Ahhh" steadily for 3–5 seconds in a quiet room'
        />
      ) : (
        <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
          <p className="text-xs font-semibold uppercase tracking-widest text-slate-400 mb-3">🎵 {file.name}</p>
          <audio controls src={audioUrl} className="w-full mb-4" />
          <div className="flex gap-3">
            <button onClick={handleAnalyse} disabled={loading || saving}
              className="flex-1 py-3.5 rounded-xl text-sm font-bold tracking-wide transition-all disabled:opacity-40 relative overflow-hidden group"
              style={{ border:'1px solid rgba(0,212,170,0.4)', color:'#00d4aa' }}>
              <span className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity"
                style={{ background:'rgba(0,212,170,0.08)' }} />
              <span className="relative">
                {loading ? '⏳ Extracting biomarkers…' : saving ? '💾 Saving to database…' : '🔬 Analyse Voice Biomarkers'}
              </span>
            </button>
            <button onClick={() => { setFile(null); setAudioUrl(null); setVoiceResult(null); setSaveSuccess(false) }}
              className="px-5 py-3.5 rounded-xl text-sm text-slate-400 hover:text-white transition-all"
              style={{ border:'1px solid rgba(255,255,255,0.15)' }}>Clear</button>
          </div>

          {/* Save Success Message */}
          {saveSuccess && (
            <div className="mt-3 p-3 rounded-lg bg-teal-500/10 border border-teal-500/20 text-teal-400 text-sm text-center animate-fade-in">
              ✅ Test result saved to your profile successfully!
            </div>
          )}

          {user && voiceResult && (
            <div className="mt-2 text-xs text-slate-500 text-center">
              💾 Results are automatically saved to your account
            </div>
          )}
        </div>
      )}

      {error && (
        <div className="rounded-2xl p-4 text-sm text-rose-300 flex gap-3 items-start"
          style={{ background:'rgba(244,63,94,0.06)', border:'1px solid rgba(244,63,94,0.2)' }}>
          <span>⚠️</span><span>{error}</span>
        </div>
      )}

      {loading && <Spinner text="Extracting 752 biomarkers via Praat algorithms…" />}

      {r && (
        <>
          {/* ── Row 1: Result banner + Gauge ── */}
          <div className="grid grid-cols-1 md:grid-cols-5 gap-5">
            {/* Result card */}
            <div className="md:col-span-3 rounded-2xl p-8 relative overflow-hidden"
              style={{
                background: `linear-gradient(135deg, rgba(${pct>=50?'244,63,94':'0,212,170'},0.08), rgba(${pct>=50?'244,63,94':'0,212,170'},0.02))`,
                border: `1px solid ${pct>=50?'rgba(244,63,94,0.25)':'rgba(0,212,170,0.25)'}`,
              }}>
              <div className="absolute top-0 right-0 w-64 h-64 rounded-full opacity-10"
                style={{ background:`radial-gradient(circle, ${cfg.color}, transparent)`, transform:'translate(40%,-30%)' }} />
              <div className="relative">
                <div className="text-5xl mb-4">{cfg.icon}</div>
                <h3 className="text-2xl font-bold font-display mb-2" style={{ color:cfg.color }}>{cfg.label}</h3>
                <p className="text-slate-400 text-sm mb-6">Voice biomarker classification · {r.duration_s}s recording · {r.sr / 1000}kHz</p>
                <div className="flex items-center gap-6 flex-wrap">
                  {[
                    ['Risk Score',  `${pct}%`,                              cfg.color],
                    ['Confidence',  `${(r.confidence*100).toFixed(1)}%`,   '#94a3b8'],
                    ['Duration',    `${r.duration_s}s`,                    '#94a3b8'],
                    ['Sample Rate', `${(r.sr/1000).toFixed(1)} kHz`,       '#94a3b8'],
                  ].map(([lbl, val, col]) => (
                    <div key={lbl}>
                      <div className="text-2xl font-bold font-display" style={{ color:col }}>{val}</div>
                      <div className="text-xs text-slate-400 uppercase tracking-wider mt-0.5">{lbl}</div>
                    </div>
                  ))}
                </div>
                {/* Risk bar */}
                <div className="mt-5">
                  <div className="flex justify-between text-xs mb-1.5">
                    <span className="text-slate-400">Risk probability</span>
                    <span style={{ color:cfg.color }}>{pct}%</span>
                  </div>
                  <div className="progress-bar">
                    <div className="progress-fill" style={{ width:`${pct}%`, background:`linear-gradient(90deg, ${cfg.color}99, ${cfg.color})` }} />
                  </div>
                  <div className="flex justify-between text-[10px] mt-1 text-slate-300">
                    <span>Healthy</span><span>Borderline</span><span>Parkinson's</span>
                  </div>
                </div>
              </div>
            </div>

            {/* Gauge */}
            <div className="md:col-span-2 rounded-2xl flex items-center justify-center py-6"
              style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
              <Gauge risk={risk} label="Parkinson's Risk" size={260} />
            </div>
          </div>

          {/* ── Row 2: Biomarker cards ── */}
          <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
            <h3 className="text-base font-bold text-white font-display mb-1 flex items-center gap-2">
              🔑 Key Biomarkers
              <span className="text-xs font-normal text-slate-400 ml-1">clinical reference ranges</span>
            </h3>
            <p className="text-xs text-slate-400 mb-5">Green = within normal range · Red = abnormal (PD indicator)</p>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {Object.entries(r.biomarkers).map(([key, val]) => {
                const meta = BIOMARKER_META[key]
                const good = meta?.good(val) ?? true
                const normPct = meta ? Math.min(100, (val / meta.max) * 100) : 50
                return (
                  <div key={key} className="metric-chip relative overflow-hidden"
                    style={{
                      background: good ? 'rgba(0,212,170,0.04)' : 'rgba(244,63,94,0.05)',
                      border: `1px solid ${good ? 'rgba(0,212,170,0.18)' : 'rgba(244,63,94,0.18)'}`,
                    }}>
                    <div className="absolute top-2 right-2 text-xs font-bold"
                      style={{ color: good?'#00d4aa':'#f43f5e' }}>{good?'✓':'⚠'}</div>
                    <div className="text-xl font-bold font-display text-white mb-0.5">{val}</div>
                    <div className="text-xs font-semibold mb-0.5" style={{ color:good?'#00d4aa':'#f43f5e' }}>{key}</div>
                    <div className="text-[10px] text-slate-400 mb-2">{meta?.ref}</div>
                    {/* Mini progress bar */}
                    <div className="progress-bar mt-auto" style={{ height:3 }}>
                      <div className="progress-fill"
                        style={{ width:`${normPct}%`, background:good?'#00d4aa':'#f43f5e', opacity:0.7 }} />
                    </div>
                    <div className="text-[9px] text-slate-300 mt-1 text-center px-1">{meta?.desc}</div>
                  </div>
                )
              })}
            </div>
          </div>

          {/* ── Row 3: Waveform + Spectrogram ── */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {/* Waveform */}
            {waveData.length > 0 && (
              <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                <h3 className="text-sm font-bold text-white font-display mb-1">📈 Voice Waveform</h3>
                <p className="text-[11px] text-slate-400 mb-4">Raw amplitude over time</p>
                <ResponsiveContainer width="100%" height={160}>
                  <AreaChart data={waveData} margin={{ top:5, right:5, bottom:5, left:-20 }}>
                    <defs>
                      <linearGradient id="waveGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%"   stopColor="#00d4aa" stopOpacity={0.35} />
                        <stop offset="100%" stopColor="#00d4aa" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.15)" />
                    <XAxis dataKey="t" tick={{ fill:'#475569', fontSize:9 }} axisLine={false} tickLine={false}
                      label={{ value:'Time (s)', position:'insideBottomRight', fill:'#475569', fontSize:9 }} />
                    <YAxis tick={{ fill:'#475569', fontSize:9 }} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={{ background:'#0a0a14', border:'1px solid rgba(255,255,255,0.15)', borderRadius:10, fontSize:10, color:'#e2e8f0' }} />
                    <Area type="monotone" dataKey="v" stroke="#00d4aa" strokeWidth={1.5} fill="url(#waveGrad)" dot={false} animationDuration={800} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}

            {/* Mel Spectrogram */}
            {r.spectrogram && (
              <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                <h3 className="text-sm font-bold text-white font-display mb-1">🎨 Mel Spectrogram</h3>
                <p className="text-[11px] text-slate-400 mb-4">64-band log mel power (dB) — viridis colormap</p>
                <SpectrogramCanvas data={r.spectrogram} />
                <div className="flex justify-between mt-2 text-[9px] text-slate-300">
                  <span>Low freq</span><span>← Mel bands →</span><span>High freq</span>
                </div>
              </div>
            )}
          </div>

          {/* ── Row 4: Biomarker bar + Radar ── */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {/* Biomarker bar chart */}
            {bioBarData.length > 0 && (
              <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                <h3 className="text-sm font-bold text-white font-display mb-1">📊 Biomarker Values</h3>
                <p className="text-[11px] text-slate-400 mb-4">Green = within normal range · Red = elevated</p>
                <ResponsiveContainer width="100%" height={200}>
                  <BarChart data={bioBarData} margin={{ top:5, right:10, bottom:34, left:-10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.15)" vertical={false} />
                    <XAxis dataKey="name" tick={{ fill:'#64748b', fontSize:9 }} axisLine={false} tickLine={false}
                      angle={-25} textAnchor="end" interval={0} />
                    <YAxis tick={{ fill:'#475569', fontSize:9 }} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={{ background:'#0a0a14', border:'1px solid rgba(255,255,255,0.15)', borderRadius:10, fontSize:10, color:'#e2e8f0' }} />
                    <Bar dataKey="value" radius={[6,6,0,0]} maxBarSize={40}>
                      {bioBarData.map((entry, i) => (
                        <Cell key={i} fill={entry.good ? '#00d4aa' : '#f43f5e'} fillOpacity={0.85} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}

            {/* Biomarker Radar */}
            {radarData.length > 0 && (
              <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
                <h3 className="text-sm font-bold text-white font-display mb-1">🕸️ Biomarker Radar</h3>
                <p className="text-[11px] text-slate-400 mb-2">Normalised biomarker profile (0–100)</p>
                <ResponsiveContainer width="100%" height={220}>
                  <RadarChart data={radarData} margin={{ top:10, right:30, bottom:10, left:30 }}>
                    <PolarGrid stroke="rgba(255,255,255,0.15)" />
                    <PolarAngleAxis dataKey="subject" tick={<RadarTick />} />
                    <PolarRadiusAxis angle={30} domain={[0,100]} tick={{ fill:'#334155', fontSize:8 }} axisLine={false} />
                    <Radar dataKey="value" stroke={cfg.color} fill={cfg.color} fillOpacity={0.12} strokeWidth={2}
                      dot={{ fill:cfg.color, r:3 }} />
                    <Tooltip contentStyle={{ background:'#0a0a14', border:'1px solid rgba(255,255,255,0.15)', borderRadius:10, fontSize:10, color:'#e2e8f0' }} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          {/* ── Row 5: Clinical Interpretation ── */}
          <div className="rounded-2xl p-6" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
            <h3 className="text-sm font-bold text-white font-display mb-4">🧬 Clinical Interpretation</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
              {Object.entries(r.biomarkers).map(([key, val]) => {
                const meta = BIOMARKER_META[key]
                const good = meta?.good(val) ?? true
                return (
                  <div key={key} className="rounded-xl p-3"
                    style={{ background: good?'rgba(0,212,170,0.03)':'rgba(244,63,94,0.03)', border:`1px solid ${good?'rgba(0,212,170,0.1)':'rgba(244,63,94,0.1)'}` }}>
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-[11px] font-semibold" style={{ color:good?'#00d4aa':'#f43f5e' }}>{key}</span>
                      <span className="text-[10px]" style={{ color:good?'#00d4aa':'#f43f5e' }}>{good?'Normal':'Abnormal'}</span>
                    </div>
                    <div className="text-xs text-slate-300 font-mono">{val} {meta?.unit}</div>
                    <div className="text-[10px] text-slate-400 mt-0.5">Ref: {meta?.ref}</div>
                    <div className="text-[10px] text-slate-300 mt-1">{meta?.desc}</div>
                  </div>
                )
              })}
            </div>
          </div>

          {/* Disclaimer */}
          <div className="rounded-xl py-3 px-4 text-center text-xs text-slate-300"
            style={{ border:'1px solid rgba(255,255,255,0.15)' }}>
            ⚠️ For research and educational use only — not a substitute for clinical diagnosis.
          </div>
        </>
      )}
    </div>
  )
}
