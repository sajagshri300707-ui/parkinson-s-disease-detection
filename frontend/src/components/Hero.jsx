import { useEffect, useState } from 'react'
import { getStatus } from '../api/client'

export default function Hero() {
  const [acc,    setAcc]    = useState(null)
  const [counts, setCounts] = useState({})

  useEffect(() => {
    getStatus().then(r => {
      setAcc(r.data.accuracies)
      // Animate count-up
      const a = r.data.accuracies
      const targets = {
        voice: a.voice, spiral: a.spiral, wave: a.wave, tablet: a.tablet
      }
      Object.entries(targets).forEach(([k, target]) => {
        if (!target) return
        let cur = 0
        const step = target / 40
        const timer = setInterval(() => {
          cur = Math.min(cur + step, target)
          setCounts(p => ({ ...p, [k]: Math.round(cur) }))
          if (cur >= target) clearInterval(timer)
        }, 30)
      })
    }).catch(() => {})
  }, [])

  const stats = [
    { key:'voice',  label:'Voice Acc.',   color:'#00d4aa' },
    { key:'spiral', label:'Spiral HOG',   color:'#7c3aed' },
    { key:'wave',   label:'Wave HOG',     color:'#7c3aed' },
    { key:'tablet', label:'Tablet LOO',   color:'#f59e0b' },
  ]

  return (
    <div className="max-w-7xl mx-auto px-8 pt-12 pb-10">
      {/* Eyebrow */}
      <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full mb-6 text-xs font-semibold tracking-widest uppercase"
        style={{ background:'rgba(0,212,170,0.08)', border:'1px solid rgba(0,212,170,0.25)', color:'#00d4aa' }}>
        <span className="w-1.5 h-1.5 rounded-full bg-teal-400 animate-blink" />
        Multi-Modal AI Diagnostics · Research Grade
      </div>

      {/* Title */}
      <h1 className="font-display font-bold leading-tight tracking-tight mb-5"
        style={{ fontSize:'clamp(2rem,5vw,3.6rem)' }}>
        <span className="gradient-text-slate-900">Parkinson's Disease</span>
        <br />
        <span className="text-slate-900">Detection System</span>
      </h1>

      <p className="text-slate-600 max-w-2xl leading-relaxed mb-10" style={{ fontSize:'1rem' }}>
        Upload a voice recording, hand-drawn spiral, wave, or tablet data.
        Clinical biomarkers are extracted by trained ML models and fused into a comprehensive diagnostic report.
      </p>

      {/* Stats row */}
      <div className="flex flex-wrap gap-3">
        {stats.map(({ key, label, color }) => (
          <div key={key}
            className="glass glass-hover rounded-2xl px-6 py-4 text-center cursor-default"
            style={{ minWidth:90 }}>
            <div className="font-display text-2xl font-bold text-slate-900">
              {acc ? (acc[key] != null ? `${counts[key] ?? acc[key]}%` : 'N/A') : '—'}
            </div>
            <div className="text-[10px] uppercase tracking-widest font-semibold mt-1"
              style={{ color }}>
              {label}
            </div>
          </div>
        ))}

        {/* Modality count badge */}
        <div className="rounded-2xl px-6 py-4 text-center"
          style={{ background:'rgba(0,212,170,0.07)', border:'1px solid rgba(0,212,170,0.2)', minWidth:90 }}>
          <div className="font-display text-2xl font-bold" style={{ color:'#00d4aa' }}>4</div>
          <div className="text-[10px] uppercase tracking-widest font-semibold mt-1" style={{ color:'#00d4aa' }}>Modalities</div>
        </div>

        {/* Biomarkers count badge */}
        <div className="glass rounded-2xl px-6 py-4 text-center" style={{ minWidth:90 }}>
          <div className="font-display text-2xl font-bold text-slate-900">752</div>
          <div className="text-[10px] uppercase tracking-widest font-semibold mt-1 text-slate-600">Biomarkers</div>
        </div>
      </div>
    </div>
  )
}
