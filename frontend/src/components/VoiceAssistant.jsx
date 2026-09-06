/**
 * VoiceAssistant – floating widget for NeuroScan AI
 * Powered by ElevenLabs Conversational AI (@elevenlabs/client)
 */

import { useState, useCallback } from 'react';
import voiceAssistant from '../services/voiceAssistant';

export default function VoiceAssistant({ testType = null }) {
  const [status, setStatus]     = useState('idle');   // idle | connecting | connected | speaking | listening | error
  const [showPanel, setShowPanel] = useState(false);
  const [showChat,  setShowChat]  = useState(false);
  const [chatText,  setChatText]  = useState('');

  /* ─── status handler passed to ElevenLabs ─── */
  const handleStatus = useCallback(({ status: s, error }) => {
    if (error) { setStatus('error'); return; }
    setStatus(s); // 'connected' | 'disconnected' | 'speaking' | 'listening'
  }, []);

  /* ─── connect / disconnect ─── */
  const toggle = async () => {
    if (status === 'connected' || status === 'speaking' || status === 'listening') {
      setStatus('idle');
      await voiceAssistant.endConversation();
    } else {
      try {
        setStatus('connecting');
        await voiceAssistant.startConversation(handleStatus);
      } catch (err) {
        console.error(err);
        setStatus('error');
      }
    }
  };

  /* ─── send typed message ─── */
  const sendChat = (e) => {
    e.preventDefault();
    if (!chatText.trim()) return;
    voiceAssistant.sendTextMessage(chatText.trim());
    setChatText('');
  };

  /* ─── derived UI values ─── */
  const isActive    = ['connected', 'speaking', 'listening'].includes(status);
  const isSpeaking  = status === 'speaking';
  const isListening = status === 'listening';
  const isConnecting = status === 'connecting';

  const btnColor   = isActive  ? '#22c55e' : status === 'error' ? '#ef4444' : '#00d4aa';
  const statusLabel =
    isConnecting ? 'Connecting…'  :
    isSpeaking   ? 'Agent speaking…' :
    isListening  ? 'Listening…'   :
    isActive     ? 'Connected'    :
    status === 'error' ? 'Connection error' :
                   'Voice Assistant';

  return (
    <>
      {/* ── Floating button ── */}
      <button
        onClick={() => setShowPanel(p => !p)}
        title="Voice Assistant"
        style={{
          position: 'fixed', bottom: 28, right: 28, zIndex: 1100,
          width: 56, height: 56, borderRadius: '50%',
          background: `linear-gradient(135deg, ${btnColor}22, ${btnColor}44)`,
          border: `2px solid ${btnColor}`,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: 22, cursor: 'pointer', boxShadow: `0 4px 20px ${btnColor}55`,
          transition: 'all 0.2s',
        }}
      >
        {isSpeaking ? '🔊' : isListening ? '🎧' : isConnecting ? '⏳' : '🎙️'}
        {/* Pulse ring when active */}
        {isActive && (
          <span style={{
            position: 'absolute', inset: -6, borderRadius: '50%',
            border: `2px solid ${btnColor}`, opacity: 0.5,
            animation: 'va-pulse 1.5s infinite',
          }} />
        )}
      </button>

      {/* ── Panel ── */}
      {showPanel && (
        <div style={{
          position: 'fixed', bottom: 96, right: 28, zIndex: 1100,
          width: 320, borderRadius: 16,
          background: 'rgba(8,10,20,0.97)',
          border: `1px solid ${btnColor}44`,
          boxShadow: '0 8px 40px rgba(0,0,0,0.5)',
          backdropFilter: 'blur(16px)',
          fontFamily: 'Inter, sans-serif',
          overflow: 'hidden',
        }}>

          {/* Header */}
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                        padding: '14px 16px', borderBottom: '1px solid rgba(255,255,255,0.07)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <span style={{ fontSize: 18 }}>🧠</span>
              <span style={{ color: 'white', fontWeight: 600, fontSize: 14 }}>NeuroScan Voice AI</span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              {/* Sound wave animation when speaking */}
              {isSpeaking && (
                <div style={{ display: 'flex', gap: 2, alignItems: 'center' }}>
                  {[1,2,3].map(i => (
                    <span key={i} style={{
                      display: 'block', width: 3, borderRadius: 2,
                      background: '#22c55e',
                      height: i === 2 ? 16 : 10,
                      animation: `va-wave 0.8s ${i * 0.2}s infinite alternate`,
                    }} />
                  ))}
                </div>
              )}
              <div style={{
                width: 8, height: 8, borderRadius: '50%',
                background: isActive ? '#22c55e' : status === 'error' ? '#ef4444' : '#64748b',
                boxShadow: isActive ? '0 0 6px #22c55e' : 'none',
              }} />
              <span style={{ color: '#94a3b8', fontSize: 12 }}>{statusLabel}</span>
            </div>
          </div>

          {/* Body */}
          <div style={{ padding: '14px 16px', display: 'flex', flexDirection: 'column', gap: 10 }}>

            {/* Elevenlabs agent context note */}
            {testType && !isActive && (
              <div style={{ fontSize: 12, color: '#64748b', lineHeight: 1.5, padding: '8px 10px',
                background: 'rgba(255,255,255,0.03)', borderRadius: 8,
                border: '1px solid rgba(255,255,255,0.06)' }}>
                {voiceAssistant.getTestInstructions(testType).slice(0, 120)}…
              </div>
            )}

            {/* Connect / Disconnect */}
            <button onClick={toggle} disabled={isConnecting} style={{
              padding: '10px 16px', borderRadius: 10, cursor: isConnecting ? 'not-allowed' : 'pointer',
              background: isActive ? 'rgba(239,68,68,0.12)' : `${btnColor}18`,
              border: `1px solid ${isActive ? 'rgba(239,68,68,0.4)' : `${btnColor}55`}`,
              color: isActive ? '#ef4444' : btnColor, fontWeight: 600, fontSize: 13,
              transition: 'all 0.2s', opacity: isConnecting ? 0.6 : 1,
            }}>
              {isConnecting ? '⏳ Connecting…'
               : isActive   ? '⏹ End Conversation'
                            : '🎙️ Start Conversation'}
            </button>

            {/* Quick suggestion chips */}
            {isActive && (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                {['What is Parkinson\'s?', 'How does this work?', 'Test accuracy?', 'Next steps?'].map(q => (
                  <button key={q} onClick={() => voiceAssistant.sendTextMessage(q)} style={{
                    padding: '4px 10px', borderRadius: 20, fontSize: 11,
                    background: 'rgba(59,130,246,0.1)', border: '1px solid rgba(59,130,246,0.25)',
                    color: '#93c5fd', cursor: 'pointer',
                  }}>{q}</button>
                ))}
              </div>
            )}

            {/* Text chat (when connected) */}
            {isActive && (
              <form onSubmit={sendChat} style={{ display: 'flex', gap: 6 }}>
                <input
                  value={chatText}
                  onChange={e => setChatText(e.target.value)}
                  placeholder="Type a question…"
                  style={{
                    flex: 1, padding: '8px 10px', borderRadius: 8, fontSize: 12,
                    background: 'rgba(255,255,255,0.06)', border: '1px solid rgba(255,255,255,0.12)',
                    color: 'white', outline: 'none',
                  }}
                />
                <button type="submit" disabled={!chatText.trim()} style={{
                  padding: '8px 12px', borderRadius: 8, fontSize: 12,
                  background: `${btnColor}22`, border: `1px solid ${btnColor}55`,
                  color: btnColor, cursor: 'pointer',
                }}>Send</button>
              </form>
            )}

            {/* Error hint */}
            {status === 'error' && (
              <p style={{ fontSize: 11, color: '#f87171', margin: 0 }}>
                ⚠️ Could not connect. Check your mic permissions and try again.
              </p>
            )}
          </div>

          {/* Footer badge */}
          <div style={{ padding: '8px 16px', borderTop: '1px solid rgba(255,255,255,0.05)',
                        fontSize: 10, color: '#334155', textAlign: 'center' }}>
            Powered by ElevenLabs Conversational AI · Agent {voiceAssistant.agentId?.slice(-8)}
          </div>
        </div>
      )}

      {/* ── CSS keyframes injected inline ── */}
      <style>{`
        @keyframes va-pulse {
          0%   { transform: scale(1);   opacity: 0.5; }
          100% { transform: scale(1.5); opacity: 0; }
        }
        @keyframes va-wave {
          from { height: 6px; }
          to   { height: 16px; }
        }
      `}</style>
    </>
  );
}
