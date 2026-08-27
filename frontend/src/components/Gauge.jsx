import { useEffect, useRef } from 'react'

export default function Gauge({ risk = 0, label = 'Risk Score', size = 200 }) {
  const pct    = Math.round(risk * 100)
  const R      = size * 0.29
  const cx     = size / 2
  const cy     = size / 2 + 12
  const stroke = size * 0.048
  const angle  = pct * 1.8   // 0–180 degrees across semicircle

  function polarToXY(deg, r) {
    const rad = ((deg - 180) * Math.PI) / 180
    return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) }
  }

  const trackStart = polarToXY(0,   R)
  const trackEnd   = polarToXY(180, R)
  const fillEnd    = polarToXY(Math.min(angle, 179.9), R)
  const large      = angle > 180 ? 1 : 0

  const color = pct >= 65 ? '#f43f5e' : pct >= 45 ? '#f59e0b' : '#00d4aa'
  const endColor = pct >= 65 ? '#ff6b8a' : pct >= 45 ? '#fbbf24' : '#00ffcc'

  const gradId = `gaugeGrad-${label.replace(/\s/g,'')}-${pct}`

  return (
    <div className="flex flex-col items-center select-none">
      <svg
        width={size}
        height={size * 0.66}
        viewBox={`0 0 ${size} ${size * 0.66}`}
        style={{ overflow:'visible' }}
      >
        <defs>
          <linearGradient id={gradId} x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%"   stopColor={color}    stopOpacity="1" />
            <stop offset="100%" stopColor={endColor} stopOpacity="1" />
          </linearGradient>
          <filter id={`glow-${pct}`} x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="4" result="blur" />
            <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
          </filter>
          {/* Outer glow ring */}
          <filter id={`outerGlow-${pct}`}>
            <feGaussianBlur stdDeviation="6" result="coloredBlur"/>
            <feMerge><feMergeNode in="coloredBlur"/><feMergeNode in="SourceGraphic"/></feMerge>
          </filter>
        </defs>

        {/* ── Background track ── */}
        <path
          d={`M ${trackStart.x} ${trackStart.y} A ${R} ${R} 0 0 1 ${trackEnd.x} ${trackEnd.y}`}
          fill="none" stroke="rgba(255,255,255,0.05)" strokeWidth={stroke} strokeLinecap="round"
        />

        {/* ── Zone tinting: green / amber / red ── */}
        {[[0,60,'rgba(0,212,170,0.08)'],[60,120,'rgba(245,158,11,0.08)'],[120,180,'rgba(244,63,94,0.08)']].map(([s,e,c]) => {
          const ps = polarToXY(s, R), pe = polarToXY(e, R)
          return (
            <path key={s}
              d={`M ${ps.x} ${ps.y} A ${R} ${R} 0 0 1 ${pe.x} ${pe.y}`}
              fill="none" stroke={c} strokeWidth={stroke} strokeLinecap="butt" />
          )
        })}

        {/* ── Filled arc ── */}
        {pct > 0 && (
          <path
            d={`M ${trackStart.x} ${trackStart.y} A ${R} ${R} 0 ${large} 1 ${fillEnd.x} ${fillEnd.y}`}
            fill="none"
            stroke={`url(#${gradId})`}
            strokeWidth={stroke}
            strokeLinecap="round"
            filter={`url(#glow-${pct})`}
            style={{ transition:'all 1s cubic-bezier(0.16,1,0.3,1)' }}
          />
        )}

        {/* ── Tip glow dot ── */}
        {pct > 0 && (
          <>
            {/* outer glow */}
            <circle cx={fillEnd.x} cy={fillEnd.y} r={stroke * 0.9} fill={color} opacity={0.25}
              filter={`url(#outerGlow-${pct})`} />
            {/* core dot */}
            <circle cx={fillEnd.x} cy={fillEnd.y} r={stroke * 0.45} fill={color}
              style={{ filter:`drop-shadow(0 0 6px ${color})` }} />
          </>
        )}

        {/* ── Zone labels ── */}
        {[
          { deg:10, label:'Low',  c:'#00d4aa' },
          { deg:90, label:'Mid',  c:'#f59e0b' },
          { deg:170,label:'High', c:'#f43f5e' },
        ].map(({ deg, label:l, c }) => {
          const pos = polarToXY(deg, R - stroke * 2.2)
          return <text key={l} x={pos.x} y={pos.y} textAnchor="middle" dominantBaseline="middle"
            style={{ fontSize:size*0.046, fontWeight:600, fill:c, fontFamily:"'Inter',sans-serif", opacity:0.55 }}>{l}</text>
        })}

        {/* ── Percentage value ── */}
        <text x={cx} y={cy - stroke * 0.5} textAnchor="middle"
          style={{ fontSize:size*0.135, fontWeight:700, fill:'#ffffff', fontFamily:"'Space Grotesk',sans-serif" }}>
          {pct}%
        </text>

        {/* ── Label ── */}
        <text x={cx} y={cy + stroke * 1.2} textAnchor="middle"
          style={{ fontSize:size*0.046, fill:'#64748b', letterSpacing:'0.08em', textTransform:'uppercase', fontFamily:"'Inter',sans-serif" }}>
          {label}
        </text>

        {/* ── Risk word ── */}
        <text x={cx} y={cy + stroke * 2.6} textAnchor="middle"
          style={{ fontSize:size*0.054, fontWeight:600, fill:color, fontFamily:"'Inter',sans-serif" }}>
          {pct >= 65 ? 'HIGH RISK' : pct >= 45 ? 'MODERATE' : 'LOW RISK'}
        </text>
      </svg>
    </div>
  )
}
