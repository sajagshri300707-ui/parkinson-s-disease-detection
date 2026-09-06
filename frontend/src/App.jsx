import { BrowserRouter, Routes, Route, Outlet } from 'react-router-dom'
import { ResultsProvider } from './context/ResultsContext'
import { AuthProvider } from './context/AuthContext'
import { useTheme } from './context/ThemeContext'
import ProtectedRoute from './components/ProtectedRoute'
import Navbar from './components/Navbar'
import Hero from './components/Hero'
import VoiceAssistant from './components/VoiceAssistant'
import Landing from './pages/Landing'
import Login from './pages/Login'
import Signup from './pages/Signup'
import VoiceAnalysis from './pages/VoiceAnalysis'
import DrawingAnalysis from './pages/DrawingAnalysis'
import DiagnosticReport from './pages/DiagnosticReport'
import TestPage from './pages/TestPage'

// Layout component for the main dashboard
function DashboardLayout() {
  return (
    <>
      <Navbar />
      {/* Voice Assistant - Available on all dashboard pages */}
      <VoiceAssistant />
      <div className="pt-16">
        <Hero />
        {/* ── Divider ── */}
        <div className="max-w-7xl mx-auto px-8">
          <div className="h-px mb-8 theme-divider" style={{ background:'linear-gradient(90deg, transparent, rgba(255,255,255,0.15), transparent)' }} />
        </div>
        {/* ── Page content ── */}
        <div className="max-w-7xl mx-auto px-8">
          <Outlet />
        </div>
      </div>
    </>
  )
}

export default function App() {
  const { theme } = useTheme()

  return (
    <div className={`theme-${theme}`}>
      <BrowserRouter>
        <AuthProvider>
          <ResultsProvider>
            {/* ── Ambient background orbs ── */}
            <div className="fixed inset-0 pointer-events-none z-0" aria-hidden="true">
              <div style={{ position:'absolute', width:900, height:900, borderRadius:'50%', filter:'blur(140px)', background:'radial-gradient(circle, rgba(0,212,170,0.07), transparent 70%)', top:-350, left:-350 }} />
              <div style={{ position:'absolute', width:700, height:700, borderRadius:'50%', filter:'blur(140px)', background:'radial-gradient(circle, rgba(124,58,237,0.09), transparent 70%)', top:200, right:-300 }} />
              <div style={{ position:'absolute', width:600, height:600, borderRadius:'50%', filter:'blur(120px)', background:'radial-gradient(circle, rgba(244,63,94,0.06), transparent 70%)', bottom:-200, left:'35%' }} />
            </div>

            {/* ── Main layout ── */}
            <div className="relative z-10 min-h-screen flex flex-col">
              <Routes>
                <Route path="/" element={<Login />} />
                <Route path="/landing" element={<Landing />} />
                <Route path="/login" element={<Login />} />
                <Route path="/signup" element={<Signup />} />
                
                <Route path="/analyze" element={
                  <ProtectedRoute>
                    <DashboardLayout />
                  </ProtectedRoute>
                }>
                  <Route index element={<VoiceAnalysis />} />
                  <Route path="drawing" element={<DrawingAnalysis />} />
                  <Route path="report" element={<DiagnosticReport />} />
                </Route>
                
                {/* Debug test page - remove in production */}
                <Route path="/test" element={<TestPage />} />
              </Routes>

              {/* ── Footer ── */}
              <footer className="mt-8 border-t py-6 text-center theme-footer"
                style={{ borderColor:'rgba(255,255,255,0.15)' }}>
                <p className="text-xs text-slate-300 mb-1 theme-footer-text">
                  ⚠️ NeuroScan AI is intended for <strong className="text-slate-400">research and educational purposes only</strong>. 
                  It does not constitute a medical diagnosis.
                </p>
                <p className="text-xs text-slate-800">
                  NeuroScan AI &nbsp;·&nbsp; Multi-Modal Parkinson's Detection &nbsp;·&nbsp; Research Use Only
                </p>
              </footer>
            </div>
          </ResultsProvider>
        </AuthProvider>
      </BrowserRouter>
    </div>
  )
}
