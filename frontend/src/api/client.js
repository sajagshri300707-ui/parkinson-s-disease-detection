import axios from 'axios'

const api = axios.create({ 
  baseURL: '/api',
})

// Auto attach token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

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

export const analyseGait    = (file, demographics = null) => {
  const fd = new FormData(); fd.append('file', file)
  const params = new URLSearchParams()
  if (demographics?.age)        params.append('age',           demographics.age)
  if (demographics?.gender)     params.append('gender',        demographics.gender)
  if (demographics?.height_cm)  params.append('height_cm',     demographics.height_cm)
  if (demographics?.on_medication != null) params.append('on_medication', demographics.on_medication)
  const qs = params.toString()
  return api.post(`/analyse/gait${qs ? '?' + qs : ''}`, fd)
}

export const analyseTapping = (body)     => api.post('/analyse/tapping', body)

export const fusedReport    = (scores)   => api.post('/report/fused', scores)

export const submitFeedback = (sample_id, user_label) => {
  return api.post('/analyse/feedback', { sample_id, user_label })
}

export const loginUser = (email, password) => 
  api.post('/auth/login', { email, password })

export const registerUser = (email, password) =>
  api.post('/auth/register', { email, password })