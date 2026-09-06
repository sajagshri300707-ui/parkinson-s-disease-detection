import { useState } from 'react'
import { useResults } from '../context/ResultsContext'
import { useAuth } from '../context/useAuth'
import { analyseGait } from '../api/client'
import { saveTestResult, getProfileAsDemographics } from '../lib/database'
import Gauge from '../components/Gauge'
import Spinner from '../components/Spinner'
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, Tooltip, Cell,
} from 'recharts'

const riskCfg = (r) => r >= 0.65
  ? { color: '#f43f5e', bg: 'rgba(244,63,94,0.08)', border: 'rgba(244,63,94,0.3)',  label: "Parkinson's Risk Detected",    icon: '🔴', level: 'HIGH RISK'  }
  : r >= 0.45
  ? { color: '#f59e0b', bg: 'rgba(245,158,11,0.08)', border: 'rgba(245,158,11,0.3)', label: 'Borderline — Monitor Closely', icon: '🟡', level: 'MODERATE'  }
  : { color: '#00d4aa', bg: 'rgba(0,212,170,0.08)',  border: 'rgba(0,212,170,0.3)',  label: 'Healthy — Normal Gait',        icon: '🟢', level: 'LOW RISK'  }

const FeatureCard = ({ name, value, ref: refVal, normal, unit = '' }) => (
  <div style={{
    background: 'rgba(255,255,255,0.03)', border: `1px solid ${normal ? 'rgba(0,212,170,0.2)' : 'rgba(244,63,94,0.2)'}`,
    borderRadius: 10, padding: '12px 16px',
  }}>
    <p style={{ fontSize: 11, color: '#64748b', marginBottom: 4, textTransform: 'uppercase', letterSpacing: '0.05em' }}>{name}</p>
    <p style={{ fontSize: 22, fontWeight: 700, color: normal ? '#00d4aa' : '#f43f5e' }}>
      {typeof value === 'number' ? value.toFixed(typeof value === 'number' && value > 10 ? 1 : 3) : value}{unit}
    </p>
    <p style={{ fontSize: 11, color: '#475569', marginTop: 4 }}>ref: {refVal}</p>
  </div>
)

export default function GaitAnalysis() {
  const { gaitResult, setGaitResult } = useResults()
  const { user } = useAuth()
  const [file,    setFile]    = useState(null)
  const [videoUrl, setVideoUrl] = useState(null)
  const [loading, setLoading] = useState(false)
  const [saving,  setSaving]  = useState(false)
  const [error,   setError]   = useState(null)
  const [saveSuccess, setSaveSuccess] = useState(false)

  const handleFile = (f) => {
    setFile(f)
    setVideoUrl(URL.createObjectURL(f))
    setGaitResult(null)
    setError(null)
  }

  const handleAnalyse = async () => {
    if (!file) return
    setLoading(true); setError(null)
    try {
      const demo = await getProfileAsDemographics()
      const { data } = await analyseGait(file, demo)
      setGaitResult(data)
      if (user) {
        setSaving(true)
        await saveTestResult({
          test_type: 'gait', risk: data.risk, band: data.band,
          label: data.label, raw_prob: data.raw_prob,
          gait_metrics: data.features, result_data: data,
          file_size: file.size, duration: data.duration_s,
        })
        setSaving(false)
        setSaveSuccess(true)
        setTimeout(() => setSaveSuccess(false), 3000)
      }
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    } finally { setLoading(false) }
  }

  const r = gaitResult

  // Radar data
  const radarData = r ? [
    { feature: 'Cadence',     value: Math.min((r.features.cadence / 120) * 100, 100) },
    { feature: 'Symmetry',    value: Math.max(0, (1 - r.features.step_symmetry) * 100) },
    { feature: 'Arm Swing',   value: Math.min(r.features.arm_swing_mean * 200, 100) },
    { feature: 'Stability',   value: Math.max(0, (1 - r.features.trunk_sway * 10) * 100) },
    { feature: 'Regularity',  value: Math.max(0, (1 - r.features.stride_cv * 10) * 100) },
  ] : []

  const barData = r ? [
    { name: 'Cadence',    value: r.features.cadence,           normal: r.feature_refs.cadence.normal,            color: r.feature_refs.cadence.normal            ? '#00d4aa' : '#f43f5e' },
    { name: 'Stride CV',  value: +(r.features.stride_cv * 100).toFixed(1), normal: r.feature_refs.stride_cv.normal,  color: r.feature_refs.stride_cv.normal  ? '#00d4aa' : '#f43f5e' },
    { name: 'Arm Asym',   value: +(r.features.arm_swing_asymmetry * 100).toFixed(1), normal: r.feature_refs.arm_swing_asymmetry.normal, color: r.feature_refs.arm_swing_asymmetry.normal ? '#00d4aa' : '#f43f5e' },
    { name: 'Trunk Sway', value: +(r.features.trunk_sway * 100).toFixed(1), normal: r.feature_refs.trunk_sway.normal, color: r.feature_refs.trunk_sway.normal ? '#00d4aa' : '#f43f5e' },
  ] : []

  const cfg = r ? riskCfg(r.risk) : null
  const card = { background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 16, padding: 24, marginBottom: 20 }

  return (
    <div style={{ paddingTop: 24, paddingBottom: 60 }}>

      {/* Upload section */}
      <div style={card}>
        <h2 style={{ fontSize: 20, fontWeight: 700, color: '#f1f5f9', marginBottom: 6 }}>🚶 Gait Analysis</h2>
        <p style={{ fontSize: 13, color: '#64748b', marginBottom: 20, lineHeight: 1.6 }}>
          Upload a 10–30 second video of yourself walking on flat ground. Side view works best.
          No treadmill needed — just natural walking pace.
        </p>

        {/* Instructions */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 12, marginBottom: 20 }}>
          {[
            { icon: '📱', t: 'Phone at waist height', d: 'Side view, tripod or rested against wall' },
            { icon: '🚶', t: '10–30 seconds walking', d: 'Walk away, turn, walk back naturally' },
            { icon: '💡', t: 'Good lighting', d: 'Indoors or outdoors, clear background' },
          ].map(({ icon, t, d }) => (
            <div key={t} style={{ background: 'rgba(255,255,255,0.03)', borderRadius: 10, padding: '12px 14px' }}>
              <p style={{ fontSize: 18, marginBottom: 4 }}>{icon}</p>
              <p style={{ fontSize: 13, color: '#e2e8f0', fontWeight: 600, marginBottom: 2 }}>{t}</p>
              <p style={{ fontSize: 11, color: '#64748b' }}>{d}</p>
            </div>
          ))}
        </div>

        {/* Drop zone */}
        <label style={{
          display: 'block', border: '2px dashed rgba(0,212,170,0.25)', borderRadius: 12, padding: '32px 20px',
          textAlign: 'center', cursor: 'pointer', background: 'rgba(0,212,170,0.03)', transition: 'all .2s',
        }}>
          <input type="file" accept="video/mp4,video/quicktime,video/x-msvideo,video/webm"
            style={{ display: 'none' }}
            onChange={e => e.target.files?.[0] && handleFile(e.target.files[0])} />
          {file ? (
            <>
              <p style={{ fontSize: 15, color: '#00d4aa', fontWeight: 600 }}>📹 {file.name}</p>
              <p style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>{(file.size / 1024 / 1024).toFixed(1)} MB — click to change</p>
            </>
          ) : (
            <>
              <p style={{ fontSize: 32, marginBottom: 8 }}>🎬</p>
              <p style={{ fontSize: 15, color: '#94a3b8' }}>Drop video here or click to upload</p>
              <p style={{ fontSize: 12, color: '#475569', marginTop: 4 }}>MP4, MOV, AVI, WEBM — max 100MB</p>
            </>
          )}
        </label>

        {/* Video preview */}
        {videoUrl && (
          <video src={videoUrl} controls muted style={{ width: '100%', borderRadius: 10, marginTop: 16, maxHeight: 280 }} />
        )}

        {error && (
          <div style={{ background: 'rgba(244,63,94,0.1)', border: '1px solid rgba(244,63,94,0.3)', borderRadius: 8, padding: '10px 14px', marginTop: 12 }}>
            <p style={{ fontSize: 13, color: '#f43f5e' }}>⚠️ {error}</p>
          </div>
        )}

        <button onClick={handleAnalyse} disabled={!file || loading}
          style={{
            width: '100%', marginTop: 16, padding: '13px 0', borderRadius: 10, border: 'none',
            fontWeight: 600, fontSize: 15, cursor: (!file || loading) ? 'not-allowed' : 'pointer',
            background: (!file || loading) ? 'rgba(255,255,255,0.05)' : 'linear-gradient(135deg,rgba(0,212,170,0.2),rgba(124,58,237,0.2))',
            border: '1px solid rgba(0,212,170,0.3)', color: '#e2e8f0', transition: 'all .2s',
          }}>
          {loading ? <><Spinner /> Analysing gait…</> : '🧬 Analyse Gait'}
        </button>

        {saving && <p style={{ fontSize: 12, color: '#64748b', textAlign: 'center', marginTop: 8 }}>Saving result…</p>}
        {saveSuccess && <p style={{ fontSize: 12, color: '#00d4aa', textAlign: 'center', marginTop: 8 }}>✓ Saved to your history</p>}
      </div>

      {/* ── Results ── */}
      {r && cfg && (
        <>
          {/* Risk banner */}
          <div style={{ ...card, background: cfg.bg, border: `1px solid ${cfg.border}` }}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr auto', gap: 24, alignItems: 'center' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 12 }}>
                  <span style={{ fontSize: 28 }}>{cfg.icon}</span>
                  <div>
                    <p style={{ fontSize: 18, fontWeight: 700, color: cfg.color }}>{cfg.label}</p>
                    <p style={{ fontSize: 12, color: '#64748b', marginTop: 2 }}>
                      {r.n_frames} frames · {r.duration_s}s · {r.features.n_steps} steps detected
                    </p>
                  </div>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 10 }}>
                  {[
                    { l: 'Risk Score',  v: `${Math.round(r.risk * 100)}%` },
                    { l: 'Cadence',     v: `${r.features.cadence} spm` },
                    { l: 'Steps',       v: r.features.n_steps },
                  ].map(({ l, v }) => (
                    <div key={l} style={{ background: 'rgba(255,255,255,0.05)', borderRadius: 8, padding: '8px 12px', textAlign: 'center' }}>
                      <p style={{ fontSize: 11, color: '#64748b' }}>{l}</p>
                      <p style={{ fontSize: 17, fontWeight: 700, color: '#e2e8f0' }}>{v}</p>
                    </div>
                  ))}
                </div>
                {r.features.on_medication_note && (
                  <div style={{ marginTop: 12, padding: '8px 12px', borderRadius: 8, background: 'rgba(245,158,11,0.1)', border: '1px solid rgba(245,158,11,0.25)' }}>
                    <p style={{ fontSize: 12, color: '#f59e0b' }}>⚠️ Results may reflect PD medication effect.</p>
                  </div>
                )}
              </div>
              <Gauge risk={r.risk} label="Gait Risk" size={200} />
            </div>
          </div>

          {/* Feature cards */}
          <div style={{ ...card }}>
            <p style={{ fontSize: 13, fontWeight: 600, color: '#94a3b8', marginBottom: 16, textTransform: 'uppercase', letterSpacing: '0.06em' }}>Gait Biomarkers</p>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 12 }}>
              <FeatureCard name="Cadence"         value={r.features.cadence}                     ref="100–120 spm"  normal={r.feature_refs.cadence.normal}             unit=" spm" />
              <FeatureCard name="Stride CV"       value={r.features.stride_cv}                   ref="< 0.04"       normal={r.feature_refs.stride_cv.normal}           />
              <FeatureCard name="Arm Asymmetry"   value={r.features.arm_swing_asymmetry}          ref="< 0.20"       normal={r.feature_refs.arm_swing_asymmetry.normal} />
              <FeatureCard name="Trunk Sway"      value={r.features.trunk_sway}                  ref="< 0.05"       normal={r.feature_refs.trunk_sway.normal}          />
              <FeatureCard name="Step Symmetry"   value={r.features.step_symmetry}               ref="< 0.10"       normal={r.feature_refs.step_symmetry.normal}       />
              <FeatureCard name="Freeze Index"    value={r.features.freeze_index}                ref="< 2.0"        normal={r.feature_refs.freeze_index.normal}        />
            </div>
          </div>

          {/* Charts */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20 }}>
            {/* Radar */}
            <div style={card}>
              <p style={{ fontSize: 13, fontWeight: 600, color: '#94a3b8', marginBottom: 16, textTransform: 'uppercase', letterSpacing: '0.06em' }}>Gait Profile</p>
              <ResponsiveContainer width="100%" height={220}>
                <RadarChart data={radarData}>
                  <PolarGrid stroke="rgba(255,255,255,0.08)" />
                  <PolarAngleAxis dataKey="feature" tick={{ fill: '#64748b', fontSize: 11 }} />
                  <Radar dataKey="value" stroke="#00d4aa" fill="#00d4aa" fillOpacity={0.18} strokeWidth={2} />
                </RadarChart>
              </ResponsiveContainer>
            </div>

            {/* Bar chart */}
            <div style={card}>
              <p style={{ fontSize: 13, fontWeight: 600, color: '#94a3b8', marginBottom: 16, textTransform: 'uppercase', letterSpacing: '0.06em' }}>Biomarker Values</p>
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={barData} margin={{ left: -10 }}>
                  <XAxis dataKey="name" tick={{ fill: '#64748b', fontSize: 10 }} />
                  <YAxis tick={{ fill: '#64748b', fontSize: 10 }} />
                  <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8 }} labelStyle={{ color: '#94a3b8' }} itemStyle={{ color: '#e2e8f0' }} />
                  <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                    {barData.map((d, i) => <Cell key={i} fill={d.color} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Clinical note */}
          <div style={{ ...card, background: 'rgba(124,58,237,0.05)', border: '1px solid rgba(124,58,237,0.2)' }}>
            <p style={{ fontSize: 13, fontWeight: 600, color: '#7c3aed', marginBottom: 8 }}>About this analysis</p>
            <p style={{ fontSize: 13, color: '#64748b', lineHeight: 1.7 }}>
              Gait is analysed using MediaPipe Pose landmark tracking (33 body points per frame)
              fed into a 1D-CNN trained on the PhysioNet gaitpdb dataset (93 PD, 73 healthy controls).
              Key markers assessed: cadence, stride variability, arm swing asymmetry, trunk sway, and freeze index.
              Arm swing reduction is the earliest and most specific PD gait sign.
            </p>
          </div>
        </>
      )}
    </div>
  )
}
