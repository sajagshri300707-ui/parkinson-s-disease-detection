import { useState, useEffect } from 'react'
import { useAuth } from '../context/useAuth'
import { getUserProfile, saveUserProfile } from '../lib/database'

const FIELD_STYLE = {
  background: 'rgba(255,255,255,0.05)',
  border: '1px solid rgba(255,255,255,0.12)',
  borderRadius: 10,
  color: '#e2e8f0',
  padding: '10px 14px',
  width: '100%',
  fontSize: 14,
  outline: 'none',
}

const SECTION = ({ title, children }) => (
  <div style={{ marginBottom: 28 }}>
    <p style={{ fontSize: 11, letterSpacing: '0.08em', color: '#64748b', textTransform: 'uppercase', marginBottom: 12 }}>
      {title}
    </p>
    {children}
  </div>
)

const BtnGroup = ({ label, options, value, onChange }) => (
  <div>
    <p style={{ fontSize: 13, color: '#94a3b8', marginBottom: 8 }}>{label}</p>
    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
      {options.map(o => (
        <button key={o.value} onClick={() => onChange(o.value)}
          style={{
            padding: '8px 16px', borderRadius: 8, fontSize: 13, cursor: 'pointer', transition: 'all .15s',
            background: value === o.value ? 'linear-gradient(135deg,rgba(0,212,170,0.2),rgba(124,58,237,0.2))' : 'rgba(255,255,255,0.05)',
            border: value === o.value ? '1px solid rgba(0,212,170,0.5)' : '1px solid rgba(255,255,255,0.1)',
            color: value === o.value ? '#00d4aa' : '#94a3b8',
          }}>
          {o.label}
        </button>
      ))}
    </div>
  </div>
)

const Toggle = ({ label, desc, value, onChange }) => (
  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '12px 0', borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
    <div>
      <p style={{ fontSize: 14, color: '#e2e8f0' }}>{label}</p>
      {desc && <p style={{ fontSize: 12, color: '#64748b', marginTop: 2 }}>{desc}</p>}
    </div>
    <button onClick={() => onChange(!value)} style={{
      width: 44, height: 24, borderRadius: 12, border: 'none', cursor: 'pointer', transition: 'all .2s', position: 'relative',
      background: value ? '#00d4aa' : 'rgba(255,255,255,0.1)',
    }}>
      <span style={{
        position: 'absolute', top: 2, left: value ? 22 : 2, width: 20, height: 20,
        borderRadius: '50%', background: '#fff', transition: 'left .2s',
      }} />
    </button>
  </div>
)

export default function Profile() {
  const { user } = useAuth()
  const [form, setForm]       = useState({
    age: '', gender: '', height_cm: '', dominant_hand: '',
    family_history: false, on_pd_medication: false,
  })
  const [loading, setLoading] = useState(true)
  const [saving,  setSaving]  = useState(false)
  const [saved,   setSaved]   = useState(false)
  const [error,   setError]   = useState(null)

  useEffect(() => {
    getUserProfile().then(({ data }) => {
      if (data) {
        setForm({
          age:              data.age             ?? '',
          gender:           data.gender          ?? '',
          height_cm:        data.height_cm       ?? '',
          dominant_hand:    data.dominant_hand   ?? '',
          family_history:   data.family_history  ?? false,
          on_pd_medication: data.on_pd_medication ?? false,
        })
      }
      setLoading(false)
    })
  }, [])

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  const handleSave = async () => {
    setSaving(true); setError(null)
    const payload = {
      ...form,
      age:       form.age       ? parseInt(form.age)       : null,
      height_cm: form.height_cm ? parseFloat(form.height_cm) : null,
    }
    const { error: e } = await saveUserProfile(payload)
    setSaving(false)
    if (e) { setError(e.message); return }
    setSaved(true)
    setTimeout(() => setSaved(false), 3000)
  }

  const card = { background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 16, padding: 28 }

  if (loading) return (
    <div style={{ paddingTop: 100, textAlign: 'center', color: '#64748b' }}>Loading profile…</div>
  )

  return (
    <div style={{ maxWidth: 640, margin: '0 auto', paddingTop: 24, paddingBottom: 60 }}>

      {/* Header */}
      <div style={{ marginBottom: 32 }}>
        <h1 style={{ fontSize: 26, fontWeight: 700, color: '#f1f5f9', marginBottom: 8 }}>
          Your Health Profile
        </h1>
        <p style={{ fontSize: 14, color: '#64748b', lineHeight: 1.6 }}>
          These details help calibrate your results. Age and medication status
          have the biggest impact on accuracy. Your data stays private.
        </p>
      </div>

      <div style={card}>

        {/* Why this matters */}
        <div style={{ background: 'rgba(0,212,170,0.06)', border: '1px solid rgba(0,212,170,0.15)', borderRadius: 10, padding: '12px 16px', marginBottom: 28 }}>
          <p style={{ fontSize: 13, color: '#00d4aa', fontWeight: 600, marginBottom: 4 }}>Why we ask this</p>
          <p style={{ fontSize: 13, color: '#94a3b8', lineHeight: 1.5 }}>
            Age adds ~5% accuracy. Gender and height improve gait baseline comparison.
            Medication status prevents false negatives in treated PD patients.
          </p>
        </div>

        {/* Basic info */}
        <SECTION title="Basic Information">
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 16 }}>
            <div>
              <p style={{ fontSize: 13, color: '#94a3b8', marginBottom: 6 }}>Age</p>
              <input type="number" placeholder="e.g. 58" min="1" max="120"
                value={form.age} onChange={e => set('age', e.target.value)}
                style={FIELD_STYLE} />
            </div>
            <div>
              <p style={{ fontSize: 13, color: '#94a3b8', marginBottom: 6 }}>Height (cm)</p>
              <input type="number" placeholder="e.g. 170" min="100" max="250"
                value={form.height_cm} onChange={e => set('height_cm', e.target.value)}
                style={FIELD_STYLE} />
            </div>
          </div>
          <BtnGroup label="Gender" value={form.gender} onChange={v => set('gender', v)} options={[
            { value: 'male', label: 'Male' }, { value: 'female', label: 'Female' },
            { value: 'other', label: 'Other' }, { value: 'prefer_not_to_say', label: 'Prefer not to say' },
          ]} />
        </SECTION>

        {/* Motor preference */}
        <SECTION title="Motor Preference">
          <BtnGroup label="Dominant hand" value={form.dominant_hand} onChange={v => set('dominant_hand', v)} options={[
            { value: 'right', label: '✋ Right' }, { value: 'left', label: '🤚 Left' },
            { value: 'ambidextrous', label: 'Ambidextrous' },
          ]} />
        </SECTION>

        {/* Medical context */}
        <SECTION title="Medical Context">
          <Toggle
            label="Family history of Parkinson's"
            desc="First-degree relative (parent, sibling) diagnosed with PD"
            value={form.family_history}
            onChange={v => set('family_history', v)}
          />
          <Toggle
            label="Currently on PD medication"
            desc="Levodopa, dopamine agonists, or other Parkinson's treatment"
            value={form.on_pd_medication}
            onChange={v => set('on_pd_medication', v)}
          />
          {form.on_pd_medication && (
            <div style={{ background: 'rgba(245,158,11,0.08)', border: '1px solid rgba(245,158,11,0.2)', borderRadius: 8, padding: '10px 14px', marginTop: 12 }}>
              <p style={{ fontSize: 12, color: '#f59e0b', lineHeight: 1.5 }}>
                ⚠️ PD medications can normalise motor patterns. A "low risk" result may reflect
                medication effect rather than disease absence. Your reports will include this note.
              </p>
            </div>
          )}
        </SECTION>

        {/* Save button */}
        {error && (
          <div style={{ background: 'rgba(244,63,94,0.1)', border: '1px solid rgba(244,63,94,0.3)', borderRadius: 8, padding: '10px 14px', marginBottom: 16 }}>
            <p style={{ fontSize: 13, color: '#f43f5e' }}>Save failed: {error}</p>
          </div>
        )}

        <button onClick={handleSave} disabled={saving}
          style={{
            width: '100%', padding: '12px 0', borderRadius: 10, border: 'none', cursor: saving ? 'wait' : 'pointer',
            fontWeight: 600, fontSize: 15, transition: 'all .2s',
            background: saved
              ? 'linear-gradient(135deg,rgba(0,212,170,0.3),rgba(0,212,170,0.2))'
              : 'linear-gradient(135deg,rgba(0,212,170,0.15),rgba(124,58,237,0.15))',
            border: saved ? '1px solid rgba(0,212,170,0.5)' : '1px solid rgba(0,212,170,0.3)',
            color: saved ? '#00d4aa' : '#e2e8f0',
          }}>
          {saving ? 'Saving…' : saved ? '✓ Profile Saved' : 'Save Profile'}
        </button>

        <p style={{ fontSize: 12, color: '#475569', textAlign: 'center', marginTop: 12 }}>
          You can update this anytime. Saved to {user?.email}
        </p>
      </div>
    </div>
  )
}
