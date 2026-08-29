import { useRef, useState } from 'react'

export default function UploadZone({ accept, onFile, icon = '📁', hint = '', label = 'Click or drag file here', subLabel = '' }) {
  const ref = useRef()
  const [drag, setDrag] = useState(false)

  function handleDrop(e) {
    e.preventDefault(); setDrag(false)
    const file = e.dataTransfer.files[0]
    if (file) onFile(file)
  }

  return (
    <div
      onClick={() => ref.current.click()}
      onDragOver={e => { e.preventDefault(); setDrag(true) }}
      onDragLeave={() => setDrag(false)}
      onDrop={handleDrop}
      className="relative rounded-3xl cursor-pointer transition-all duration-300 overflow-hidden group"
      style={{
        background: drag ? 'rgba(0,212,170,0.06)' : 'rgba(255,255,255,0.15)',
        border: `2px dashed ${drag ? 'rgba(0,212,170,0.5)' : 'rgba(255,255,255,0.15)'}`,
        padding: '52px 32px',
      }}
    >
      <input ref={ref} type="file" accept={accept} className="hidden"
        onChange={e => e.target.files[0] && onFile(e.target.files[0])} />

      {/* Hover gradient */}
      <div className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-300"
        style={{ background: 'radial-gradient(circle at 50% 50%, rgba(0,212,170,0.04), transparent 70%)' }} />

      <div className="relative text-center">
        <div className="text-5xl mb-4 animate-float inline-block">{icon}</div>
        <div className="text-lg font-semibold text-slate-900 mb-1 font-display">{label}</div>
        {subLabel && <div className="text-sm text-slate-600 mb-4">{subLabel}</div>}
        {hint && (
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs text-teal-400 mt-2"
            style={{ background: 'rgba(0,212,170,0.08)', border: '1px solid rgba(0,212,170,0.15)' }}>
            💡 {hint}
          </div>
        )}
      </div>
    </div>
  )
}
