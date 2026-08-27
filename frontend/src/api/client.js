import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export const getStatus      = ()         => api.get('/status')

export const analyseVoice   = (file)     => {
  const fd = new FormData(); fd.append('file', file)
  return api.post('/analyse/voice', fd)
}

export const analyseDrawing = (file, drawType) => {
  const fd = new FormData(); fd.append('file', file)
  return api.post(`/analyse/drawing?draw_type=${drawType}`, fd)
}

export const analyseTablet  = (file)     => {
  const fd = new FormData(); fd.append('file', file)
  return api.post('/analyse/tablet', fd)
}

export const fusedReport    = (scores)   => api.post('/report/fused', scores)

export const submitFeedback = (sample_id, user_label) => {
  return api.post('/analyse/feedback', { sample_id, user_label })
}
