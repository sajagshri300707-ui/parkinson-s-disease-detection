import axios from 'axios'

const api = axios.create({ 
  baseURL: 'http://localhost:8000',
})

// Auto attach token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  
  // Don't set Content-Type for FormData (let browser set it with boundary)
  if (config.data instanceof FormData) {
    delete config.headers['Content-Type']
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

export const fusedReport    = (scores)   => api.post('/report/fused', scores)

export const submitFeedback = (sample_id, user_label) => {
  return api.post('/analyse/feedback', { sample_id, user_label })
}

export const loginUser = (email, password) => 
  api.post('/auth/login', { email, password })

export const registerUser = (email, password) =>
  api.post('/auth/register', { email, password })