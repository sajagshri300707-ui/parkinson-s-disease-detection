import { NavLink, useNavigate } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { getStatus } from '../api/client'

const TABS = [
  { to:'/analyze',         icon:'🎙️', label:'Voice'   },
  { to:'/analyze/drawing', icon:'✍️',  label:'Drawing' },
  { to:'/analyze/report',  icon:'📊',  label:'Report'  },
]

export default function Navbar() {
  const navigate = useNavigate()
  const { user, signOut } = useAuth()
  const { theme, toggleTheme } = useTheme()
  const [status, setStatus] = useState(null)
  const [ready,  setReady]  = useState(false)

  useEffect(() => {
    getStatus()
      .then(r => { setStatus(r.data); setReady(true) })
      .catch(() => setReady(false))
  }, [])

  const handleSignOut = async () => {
    await signOut()
    navigate('/login')
  }

  const modelCount = status
    ? [status.speech_ready, status.hog_ready, status.drawing_ready].filter(Boolean).length
    : 0

  return (
    <nav className="fixed top-0 left-0 right-0 z-50 h-16 theme-navbar"
      style={{ background:'rgba(2,2,7,0.85)', backdropFilter:'blur(28px)', borderBottom:'1px solid rgba(255,255,255,0.15)' }}>
      <div className="max-w-7xl mx-auto h-full px-6 flex items-center justify-between">

        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-xl flex items-center justify-center text-sm"
            style={{ background:'linear-gradient(135deg,rgba(0,212,170,0.2),rgba(124,58,237,0.2))', border:'1px solid rgba(0,212,170,0.3)' }}>
            🧬
          </div>
          <div>
            <span className="font-display font-bold text-white text-[15px] tracking-tight theme-navbar-brand">NeuroScan <span style={{ color:'#00d4aa' }}>AI</span></span>
          </div>
        </div>

        {/* Nav tabs */}
        <div className="flex items-center gap-1 p-1 rounded-2xl"
          style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.15)' }}>
          {TABS.map(({ to, icon, label }) => (
            <NavLink key={to} to={to} end={to==='/analyze'}
              className={({ isActive }) =>
                `flex items-center gap-2 px-5 py-2 rounded-xl text-sm font-medium transition-all duration-200 ${
                  isActive ? 'text-white' : 'text-slate-400 hover:text-slate-300'
                }`
              }
              style={({ isActive }) => isActive ? {
                background:'linear-gradient(135deg,rgba(0,212,170,0.12),rgba(124,58,237,0.12))',
                border:'1px solid rgba(0,212,170,0.3)',
              } : {}}>
              <span>{icon}</span><span>{label}</span>
            </NavLink>
          ))}
        </div>

        {/* Right side: status + theme toggle + user */}
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2 text-xs">
            <span className="relative flex h-2 w-2">
              <span className={`absolute inline-flex h-full w-full rounded-full opacity-50 ${ready?'animate-ping bg-emerald-400':'bg-slate-600'}`} />
              <span className={`relative inline-flex rounded-full h-2 w-2 ${ready?'bg-emerald-400':'bg-slate-600'}`} />
            </span>
            {ready ? (
              <span className="text-slate-400 theme-navbar-text">
                {modelCount}/3 models <span className="text-teal-600">online</span>
              </span>
            ) : (
              <span className="text-slate-400 theme-navbar-text">Connecting…</span>
            )}
          </div>

          {/* ── Theme toggle ── */}
          <button
            onClick={toggleTheme}
            title={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            className="theme-toggle-btn"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 6,
              padding: '5px 12px',
              borderRadius: 999,
              fontSize: 13,
              cursor: 'pointer',
              transition: 'all 0.2s ease',
              background: 'rgba(255,255,255,0.07)',
              border: '1px solid rgba(255,255,255,0.12)',
              color: 'inherit',
            }}
          >
            <span style={{ fontSize: 15 }}>{theme === 'dark' ? '☀️' : '🌙'}</span>
            <span style={{ fontSize: 11, fontWeight: 500, letterSpacing: '0.03em' }}>
              {theme === 'dark' ? 'Light' : 'Dark'}
            </span>
          </button>

          {/* User Menu */}
          {user && (
            <div className="flex items-center gap-3 pl-3 border-l" style={{ borderColor: 'rgba(255,255,255,0.15)' }}>
              <span className="text-xs text-slate-400 theme-navbar-text">{user.email}</span>
              <button
                onClick={handleSignOut}
                className="text-xs text-slate-400 hover:text-white transition-colors px-3 py-1.5 rounded-lg"
                style={{ background: 'rgba(255,255,255,0.05)' }}
              >
                Sign Out
              </button>
            </div>
          )}
        </div>
      </div>
    </nav>
  )
}
