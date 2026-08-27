export default function Spinner({ text = 'Analysing…' }) {
  return (
    <div className="flex flex-col items-center gap-4 py-14">
      <div className="relative">
        <div className="w-12 h-12 rounded-full animate-spin"
          style={{ border: '2px solid rgba(0,212,170,0.15)', borderTop: '2px solid #00d4aa' }} />
        <div className="absolute inset-2 rounded-full animate-spin"
          style={{ border: '2px solid rgba(124,58,237,0.15)', borderTop: '2px solid #7c3aed', animationDirection: 'reverse', animationDuration: '0.7s' }} />
      </div>
      <p className="text-sm text-slate-400">{text}</p>
    </div>
  )
}
