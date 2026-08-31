import { useState, useEffect } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function Signup() {
  const navigate = useNavigate()
  const { signUp, signInWithOAuth, user } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)

  // Redirect if already logged in
  useEffect(() => {
    if (user) {
      navigate('/analyze')
    }
  }, [user, navigate])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setIsLoading(true)
    setError('')
    setSuccess(false)

    // Validate passwords match
    if (password !== confirmPassword) {
      setError('Passwords do not match')
      setIsLoading(false)
      return
    }

    // Validate password length
    if (password.length < 6) {
      setError('Password must be at least 6 characters')
      setIsLoading(false)
      return
    }
    
    const { data, error } = await signUp(email, password)
    
    if (error) {
      setError(error.message)
      setIsLoading(false)
    } else {
      setSuccess(true)
      setIsLoading(false)
      // Show success message, user needs to verify email
      setTimeout(() => {
        navigate('/login')
      }, 3000)
    }
  }

  const handleOAuthSignup = async (provider) => {
    setError('')
    const { error } = await signInWithOAuth(provider)
    if (error) {
      setError(error.message)
    }
  }

  return (
    <div className="login-container">
      {/* Background */}
      <div 
        className="login-bg"
        style={{
          backgroundImage: 'url(https://images.unsplash.com/photo-1462331940025-496dfbfc7564)',
        }}
      />
      <div className="login-overlay" />

      {/* Signup Card */}
      <div className="login-card">
        {/* Logo & Badge */}
        <div className="login-header">
          <div className="login-logo">
            <span className="login-logo-icon">🧬</span>
            <span className="login-logo-text">NeuroScan AI</span>
          </div>
          
          <div className="login-badge">
            PARKINSON'S SCREENING · RESEARCH GRADE
          </div>
        </div>

        {/* Success Message */}
        {success && (
          <div className="text-teal-400 text-xs text-center bg-teal-500/10 border border-teal-500/20 rounded-lg px-3 py-3 mb-4">
            ✓ Account created! Check your email to verify, then sign in.
          </div>
        )}

        {/* Form */}
        <form onSubmit={handleSubmit} className="login-form">
          {/* Email Field */}
          <div className="login-field">
            <label className="login-label">EMAIL ADDRESS</label>
            <input
              type="email"
              className="login-input"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="your.email@example.com"
              required
              disabled={success}
            />
          </div>

          {/* Password Field */}
          <div className="login-field">
            <label className="login-label">PASSWORD</label>
            <input
              type="password"
              className="login-input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="At least 6 characters"
              required
              disabled={success}
            />
          </div>

          {/* Confirm Password Field */}
          <div className="login-field">
            <label className="login-label">CONFIRM PASSWORD</label>
            <input
              type="password"
              className="login-input"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Re-enter your password"
              required
              disabled={success}
            />
          </div>

          {/* Sign Up Button */}
          <button 
            type="submit" 
            className="login-btn"
            disabled={isLoading || success}
          >
            {isLoading ? 'Creating account...' : 'Create Account'}
          </button>

          {/* Error Message */}
          {error && (
            <div className="text-rose-400 text-xs text-center bg-rose-500/10 border border-rose-500/20 rounded-lg px-3 py-2">
              {error}
            </div>
          )}
        </form>

        {/* OAuth Divider */}
        <div className="login-oauth-divider">
          <div className="login-divider" />
          <span className="login-oauth-text">OR CONTINUE WITH</span>
          <div className="login-divider" />
        </div>

        {/* OAuth Buttons */}
        <div className="login-oauth-buttons">
          <button 
            type="button"
            onClick={() => handleOAuthSignup('google')}
            className="login-oauth-btn"
            disabled={success}
          >
            <svg className="w-5 h-5" viewBox="0 0 24 24">
              <path fill="currentColor" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
              <path fill="currentColor" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
              <path fill="currentColor" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
              <path fill="currentColor" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
            </svg>
            Google
          </button>
          
          <button 
            type="button"
            onClick={() => handleOAuthSignup('github')}
            className="login-oauth-btn"
            disabled={success}
          >
            <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24">
              <path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"/>
            </svg>
            GitHub
          </button>
        </div>

        {/* Stats Row */}
        <div className="login-stats">
          <div className="login-divider" />
          <div className="login-stats-row">
            <span>752 BIOMARKERS</span>
            <span>·</span>
            <span>4 MODALITIES</span>
            <span>·</span>
            <span>95% ACC.</span>
          </div>
        </div>

        {/* Bottom Text */}
        <div className="login-footer">
          Already have an account? <Link to="/login">Sign in</Link>
        </div>
      </div>
    </div>
  )
}
