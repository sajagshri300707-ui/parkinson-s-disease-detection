import { useState } from 'react'
import { analyseVoice, analyseDrawing, analyseTablet, getStatus } from '../api/client'

export default function TestPage() {
  const [status, setStatus] = useState(null)
  const [voiceResult, setVoiceResult] = useState(null)
  const [drawingResult, setDrawingResult] = useState(null)
  const [tabletResult, setTabletResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [voiceFile, setVoiceFile] = useState(null)
  const [drawingFile, setDrawingFile] = useState(null)
  const [tabletFile, setTabletFile] = useState(null)

  async function testStatus() {
    setLoading(true)
    try {
      const { data } = await getStatus()
      setStatus(data)
      console.log('Status result:', data)
    } catch (e) {
      setError(`Status failed: ${e.message}`)
      console.error('Status error:', e)
    } finally {
      setLoading(false)
    }
  }

  async function testVoice() {
    if (!voiceFile) {
      setError('Please select an audio file first')
      return
    }
    
    setLoading(true)
    setError(null)
    
    try {
      console.log('Starting voice analysis for file:', voiceFile.name)
      const { data } = await analyseVoice(voiceFile)
      console.log('Voice analysis result:', data)
      setVoiceResult(data)
    } catch (e) {
      const errorMsg = e.response?.data?.detail || e.message || 'Unknown error'
      setError(`Voice analysis failed: ${errorMsg}`)
      console.error('Voice analysis error:', e)
    } finally {
      setLoading(false)
    }
  }

  async function testDrawing() {
    if (!drawingFile) {
      setError('Please select an image file first')
      return
    }
    
    setLoading(true)
    setError(null)
    
    try {
      console.log('Starting drawing analysis for file:', drawingFile.name)
      const { data } = await analyseDrawing(drawingFile, 'spiral') // Default to spiral
      console.log('Drawing analysis result:', data)
      setDrawingResult(data)
    } catch (e) {
      const errorMsg = e.response?.data?.detail || e.message || 'Unknown error'
      setError(`Drawing analysis failed: ${errorMsg}`)
      console.error('Drawing analysis error:', e)
    } finally {
      setLoading(false)
    }
  }

  async function testTablet() {
    if (!tabletFile) {
      setError('Please select a data file first')
      return
    }
    
    setLoading(true)
    setError(null)
    
    try {
      console.log('Starting tablet analysis for file:', tabletFile.name)
      const { data } = await analyseTablet(tabletFile)
      console.log('Tablet analysis result:', data)
      setTabletResult(data)
    } catch (e) {
      const errorMsg = e.response?.data?.detail || e.message || 'Unknown error'
      setError(`Tablet analysis failed: ${errorMsg}`)
      console.error('Tablet analysis error:', e)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ padding: '20px', color: 'white' }}>
      <h1>🧪 Debug Test Page</h1>
      
      <div style={{ marginBottom: '20px' }}>
        <h3>1. Test API Status</h3>
        <button 
          onClick={testStatus}
          disabled={loading}
          style={{ 
            padding: '10px 20px', 
            background: '#5433ff', 
            color: 'white', 
            border: 'none', 
            borderRadius: '6px',
            cursor: loading ? 'not-allowed' : 'pointer'
          }}
        >
          {loading ? 'Testing...' : 'Test Status'}
        </button>
        
        {status && (
          <div style={{ marginTop: '10px', padding: '10px', background: 'rgba(0,212,170,0.1)', borderRadius: '6px' }}>
            <strong>Status Result:</strong>
            <pre style={{ fontSize: '12px', overflow: 'auto' }}>
              {JSON.stringify(status, null, 2)}
            </pre>
          </div>
        )}
      </div>

      <div style={{ marginBottom: '20px' }}>
        <h3>2. Test Voice Analysis</h3>
        <input
          type="file"
          accept=".wav,.mp3,.ogg,.flac,.m4a"
          onChange={(e) => setVoiceFile(e.target.files[0])}
          style={{ 
            display: 'block',
            marginBottom: '10px',
            padding: '10px',
            background: 'rgba(255,255,255,0.1)',
            color: 'white',
            border: '1px solid rgba(255,255,255,0.2)',
            borderRadius: '6px',
            width: '100%'
          }}
        />
        
        <button 
          onClick={testVoice}
          disabled={loading || !voiceFile}
          style={{ 
            padding: '10px 20px', 
            background: '#00d4aa', 
            color: 'white', 
            border: 'none', 
            borderRadius: '6px',
            cursor: (loading || !voiceFile) ? 'not-allowed' : 'pointer',
            opacity: (loading || !voiceFile) ? 0.5 : 1
          }}
        >
          {loading ? 'Analyzing...' : 'Test Voice Analysis'}
        </button>
        
        {voiceFile && (
          <div style={{ marginTop: '10px', fontSize: '14px', color: '#94a3b8' }}>
            Selected: {voiceFile.name} ({(voiceFile.size / 1024).toFixed(1)} KB)
          </div>
        )}
      </div>

      <div style={{ marginBottom: '20px' }}>
        <h3>3. Test Drawing Analysis</h3>
        <input
          type="file"
          accept=".jpg,.jpeg,.png,.bmp"
          onChange={(e) => setDrawingFile(e.target.files[0])}
          style={{ 
            display: 'block',
            marginBottom: '10px',
            padding: '10px',
            background: 'rgba(255,255,255,0.1)',
            color: 'white',
            border: '1px solid rgba(255,255,255,0.2)',
            borderRadius: '6px',
            width: '100%'
          }}
        />
        
        <button 
          onClick={testDrawing}
          disabled={loading || !drawingFile}
          style={{ 
            padding: '10px 20px', 
            background: '#7c3aed', 
            color: 'white', 
            border: 'none', 
            borderRadius: '6px',
            cursor: (loading || !drawingFile) ? 'not-allowed' : 'pointer',
            opacity: (loading || !drawingFile) ? 0.5 : 1
          }}
        >
          {loading ? 'Analyzing...' : 'Test Drawing Analysis'}
        </button>
        
        {drawingFile && (
          <div style={{ marginTop: '10px', fontSize: '14px', color: '#94a3b8' }}>
            Selected: {drawingFile.name} ({(drawingFile.size / 1024).toFixed(1)} KB)
          </div>
        )}
      </div>

      <div style={{ marginBottom: '20px' }}>
        <h3>4. Test Tablet Analysis</h3>
        <input
          type="file"
          accept=".json,.txt,.csv"
          onChange={(e) => setTabletFile(e.target.files[0])}
          style={{ 
            display: 'block',
            marginBottom: '10px',
            padding: '10px',
            background: 'rgba(255,255,255,0.1)',
            color: 'white',
            border: '1px solid rgba(255,255,255,0.2)',
            borderRadius: '6px',
            width: '100%'
          }}
        />
        
        <button 
          onClick={testTablet}
          disabled={loading || !tabletFile}
          style={{ 
            padding: '10px 20px', 
            background: '#f59e0b', 
            color: 'white', 
            border: 'none', 
            borderRadius: '6px',
            cursor: (loading || !tabletFile) ? 'not-allowed' : 'pointer',
            opacity: (loading || !tabletFile) ? 0.5 : 1
          }}
        >
          {loading ? 'Analyzing...' : 'Test Tablet Analysis'}
        </button>
        
        {tabletFile && (
          <div style={{ marginTop: '10px', fontSize: '14px', color: '#94a3b8' }}>
            Selected: {tabletFile.name} ({(tabletFile.size / 1024).toFixed(1)} KB)
          </div>
        )}
      </div>

      {error && (
        <div style={{ 
          padding: '15px', 
          background: 'rgba(244,63,94,0.1)', 
          border: '1px solid rgba(244,63,94,0.3)', 
          borderRadius: '6px', 
          color: '#f87171',
          marginBottom: '20px'
        }}>
          <strong>Error:</strong> {error}
        </div>
      )}

      {voiceResult && (
        <div style={{ marginTop: '20px' }}>
          <h3>Voice Analysis Result</h3>
          <div style={{ 
            padding: '15px', 
            background: 'rgba(0,212,170,0.1)', 
            border: '1px solid rgba(0,212,170,0.3)', 
            borderRadius: '6px'
          }}>
            <div style={{ marginBottom: '10px' }}>
              <strong>Label:</strong> {voiceResult.label}<br/>
              <strong>Risk:</strong> {(voiceResult.risk * 100).toFixed(1)}%<br/>
              <strong>Confidence:</strong> {(voiceResult.confidence * 100).toFixed(1)}%
            </div>
            
            <details>
              <summary style={{ cursor: 'pointer', color: '#00d4aa' }}>Show Full Result</summary>
              <pre style={{ fontSize: '11px', overflow: 'auto', marginTop: '10px' }}>
                {JSON.stringify(voiceResult, null, 2)}
              </pre>
            </details>
          </div>
        </div>
      )}

      {drawingResult && (
        <div style={{ marginTop: '20px' }}>
          <h3>Drawing Analysis Result</h3>
          <div style={{ 
            padding: '15px', 
            background: 'rgba(124,58,237,0.1)', 
            border: '1px solid rgba(124,58,237,0.3)', 
            borderRadius: '6px'
          }}>
            <div style={{ marginBottom: '10px' }}>
              <strong>Label:</strong> {drawingResult.label || drawingResult.prediction}<br/>
              <strong>Risk:</strong> {drawingResult.risk ? (drawingResult.risk * 100).toFixed(1) + '%' : 'N/A'}<br/>
              <strong>Confidence:</strong> {drawingResult.confidence ? (drawingResult.confidence * 100).toFixed(1) + '%' : 'N/A'}
            </div>
            
            <details>
              <summary style={{ cursor: 'pointer', color: '#7c3aed' }}>Show Full Result</summary>
              <pre style={{ fontSize: '11px', overflow: 'auto', marginTop: '10px' }}>
                {JSON.stringify(drawingResult, null, 2)}
              </pre>
            </details>
          </div>
        </div>
      )}

      {tabletResult && (
        <div style={{ marginTop: '20px' }}>
          <h3>Tablet Analysis Result</h3>
          <div style={{ 
            padding: '15px', 
            background: 'rgba(245,158,11,0.1)', 
            border: '1px solid rgba(245,158,11,0.3)', 
            borderRadius: '6px'
          }}>
            <div style={{ marginBottom: '10px' }}>
              <strong>Label:</strong> {tabletResult.label || tabletResult.prediction}<br/>
              <strong>Risk:</strong> {tabletResult.risk ? (tabletResult.risk * 100).toFixed(1) + '%' : 'N/A'}<br/>
              <strong>Confidence:</strong> {tabletResult.confidence ? (tabletResult.confidence * 100).toFixed(1) + '%' : 'N/A'}
            </div>
            
            <details>
              <summary style={{ cursor: 'pointer', color: '#f59e0b' }}>Show Full Result</summary>
              <pre style={{ fontSize: '11px', overflow: 'auto', marginTop: '10px' }}>
                {JSON.stringify(tabletResult, null, 2)}
              </pre>
            </details>
          </div>
        </div>
      )}

      {loading && (
        <div style={{ 
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0,0,0,0.7)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1000
        }}>
          <div style={{ 
            background: 'rgba(255,255,255,0.1)',
            padding: '30px',
            borderRadius: '12px',
            textAlign: 'center'
          }}>
            <div style={{ fontSize: '24px', marginBottom: '10px' }}>🔄</div>
            <div>Processing...</div>
          </div>
        </div>
      )}
    </div>
  )
}