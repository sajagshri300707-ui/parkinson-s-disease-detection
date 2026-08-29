export default function ResultCard({ risk, label, children }) {
  const pct      = Math.round((risk ?? 0) * 100)
  const positive = risk >= 0.5
  const borderline = risk >= 0.38 && risk < 0.58

  if (borderline && risk >= 0.38 && risk < 0.5) {
    return (
      <div className="rounded-2xl p-6 text-center relative overflow-hidden"
        style={{ background: 'rgba(245,158,11,0.06)', border: '1px solid rgba(245,158,11,0.25)' }}>
        <div className="absolute inset-0 opacity-5"
          style={{ background: 'radial-gradient(circle at 50% 0%, #f59e0b, transparent 70%)' }} />
        <div className="relative">
          <span className="text-4xl block mb-3">🟡</span>
          <p className="text-xl font-semibold text-amber-400 font-display mb-2">Uncertain</p>
          <p className="text-sm text-slate-600 mb-4">{label}</p>
          <span className="px-4 py-1.5 rounded-full text-xs font-semibold"
            style={{ background: 'rgba(245,158,11,0.15)', border: '1px solid rgba(245,158,11,0.3)', color: '#fbbf24' }}>
            Risk: {pct}%
          </span>
          {children}
        </div>
      </div>
    )
  }

  const cfg = positive
    ? { bg: 'rgba(244,63,94,0.06)', border: 'rgba(244,63,94,0.25)', radial: '#f43f5e', icon: '🔴', title: "Parkinson's Patterns", color: '#f87171', badge_bg: 'rgba(244,63,94,0.15)', badge_border: 'rgba(244,63,94,0.3)', badge_color: '#fca5a5' }
    : { bg: 'rgba(0,212,170,0.05)', border: 'rgba(0,212,170,0.2)',   radial: '#00d4aa', icon: '🟢', title: 'Low Risk / Healthy', color: '#34d399', badge_bg: 'rgba(0,212,170,0.12)', badge_border: 'rgba(0,212,170,0.3)', badge_color: '#6ee7b7' }

  return (
    <div className="rounded-2xl p-6 text-center relative overflow-hidden"
      style={{ background: cfg.bg, border: `1px solid ${cfg.border}` }}>
      <div className="absolute inset-0 opacity-5"
        style={{ background: `radial-gradient(circle at 50% 0%, ${cfg.radial}, transparent 70%)` }} />
      <div className="relative">
        <span className="text-4xl block mb-3">{cfg.icon}</span>
        <p className="text-xl font-semibold font-display mb-1" style={{ color: cfg.color }}>{cfg.title}</p>
        <p className="text-sm text-slate-600 mb-4">{label}</p>
        <span className="px-4 py-1.5 rounded-full text-xs font-semibold"
          style={{ background: cfg.badge_bg, border: `1px solid ${cfg.badge_border}`, color: cfg.badge_color }}>
          Risk: {pct}%
        </span>
        {children}
      </div>
    </div>
  )
}
