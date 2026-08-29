import { useState } from 'react'
import { submitFeedback } from '../api/client'

export default function FeedbackBanner({ sampleId }) {
  const [status, setStatus] = useState('idle') // idle, loading, success, error

  async function handleFeedback(userLabel) {
    if (!sampleId) return
    setStatus('loading')
    try {
      await submitFeedback(sampleId, userLabel)
      setStatus('success')
    } catch (e) {
      console.error("Failed to submit feedback", e)
      setStatus('error')
    }
  }

  if (!sampleId) return null
  if (status === 'success') {
    return (
      <div className="mt-4 p-4 rounded-xl text-sm text-center" style={{ background:'rgba(0,212,170,0.06)', border:'1px solid rgba(0,212,170,0.2)' }}>
        <p className="text-teal-400 font-medium">Thank you! Your feedback helps improve the AI.</p>
      </div>
    )
  }

  return (
    <div className="mt-4 p-5 rounded-2xl animate-fade-up" style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(124,58,237,0.3)' }}>
      <h3 className="text-sm font-bold text-slate-900 mb-2">Help Us Improve 🔬</h3>
      <p className="text-xs text-slate-600 mb-4">
        To improve the model, we collect anonymous predictions. Do you have a clinical diagnosis?
      </p>
      
      <div className="flex flex-wrap gap-2">
        <button 
          disabled={status==='loading'}
          onClick={() => handleFeedback('healthy')}
          className="flex-1 py-2 px-3 rounded-lg text-xs font-medium text-slate-900 transition-all hover:bg-white/10"
          style={{ background:'rgba(0,212,170,0.15)', border:'1px solid rgba(0,212,170,0.3)' }}
        >
          No, I'm healthy
        </button>
        <button 
          disabled={status==='loading'}
          onClick={() => handleFeedback('parkinson')}
          className="flex-1 py-2 px-3 rounded-lg text-xs font-medium text-slate-900 transition-all hover:bg-white/10"
          style={{ background:'rgba(244,63,94,0.15)', border:'1px solid rgba(244,63,94,0.3)' }}
        >
          Yes, Parkinson's
        </button>
        <button 
          disabled={status==='loading'}
          onClick={() => handleFeedback('unknown')}
          className="w-full sm:w-auto py-2 px-4 rounded-lg text-xs font-medium text-slate-700 transition-all hover:bg-white/10"
          style={{ background:'rgba(255,255,255,0.15)', border:'1px solid rgba(255,255,255,0.1)' }}
        >
          Skip / Unknown
        </button>
      </div>
      {status === 'error' && <p className="text-xs text-rose-400 mt-2 text-center">Failed to submit. Try again.</p>}
    </div>
  )
}
