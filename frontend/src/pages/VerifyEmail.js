import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { verifyEmail, resendVerification } from '../services/apiService';

function VerifyEmail() {
  const [token, setToken] = useState('');
  const [email, setEmail] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [resendCooldown, setResendCooldown] = useState(0);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    
    const stateEmail = location.state?.email;
    const storedEmail = localStorage.getItem('signupEmail');
    const stateToken = location.state?.token;
    
    if (stateEmail) {
      setEmail(stateEmail);
    } else if (storedEmail) {
      setEmail(storedEmail);
    }
    
    if (stateToken) {
      setToken(stateToken);
    }
  }, [location.state]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!token.trim()) {
      setError('Please enter the verification token');
      return;
    }

    setIsLoading(true);
    setError('');
    setSuccess('');

    try {
      const response = await verifyEmail(token);
      
      if (response.data.success) {
        setSuccess('Email verified successfully! Redirecting to login...');
        
        localStorage.removeItem('signupToken');
        localStorage.removeItem('signupEmail');
        
        
        setTimeout(() => {
          navigate('/login');
        }, 2000);
      } else {
        setError(response.data.message || 'Verification failed');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'An error occurred. Please try again.');
      console.error('Verification error:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleResendVerification = async () => {
    if (!email.trim()) {
      setError('Email address is required');
      return;
    }

    setIsLoading(true);
    setError('');
    setSuccess('');

    try {
      const response = await resendVerification(email);
      
      if (response.data.success) {
        setSuccess('Verification email resent! Check your inbox.');
        setResendCooldown(60); 
        
        
        const timer = setInterval(() => {
          setResendCooldown(prev => {
            if (prev <= 1) {
              clearInterval(timer);
              return 0;
            }
            return prev - 1;
          });
        }, 1000);
      } else {
        setError(response.data.message || 'Failed to resend verification email');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'An error occurred. Please try again.');
      console.error('Resend verification error:', err);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <h2>Verify Your Email</h2>
      <p style={{ color: '#6b7280', marginBottom: '20px' }}>
        We've sent a verification link to <strong>{email || 'your email'}</strong>
      </p>
      
      <form onSubmit={handleSubmit} className="auth-form">
        <input 
          type="text" 
          placeholder="Enter verification token" 
          value={token} 
          onChange={(e) => setToken(e.target.value)} 
          required 
          disabled={isLoading}
        />
        {error && <p style={{ color: '#ef4444', fontSize: '14px' }}>{error}</p>}
        {success && <p style={{ color: '#10b981', fontSize: '14px' }}>{success}</p>}
        <button type="submit" disabled={isLoading}>
          {isLoading ? 'Verifying...' : 'Verify Email'}
        </button>
      </form>

      <div style={{ marginTop: '20px', textAlign: 'center' }}>
        <p style={{ color: '#6b7280', marginBottom: '10px' }}>
          Didn't receive the email?
        </p>
        <button 
          onClick={handleResendVerification}
          disabled={isLoading || resendCooldown > 0}
          style={{
            background: 'none',
            border: 'none',
            color: resendCooldown > 0 ? '#9ca3af' : '#667eea',
            cursor: resendCooldown > 0 ? 'not-allowed' : 'pointer',
            fontSize: '14px',
            fontWeight: '600',
            textDecoration: 'underline'
          }}
        >
          {resendCooldown > 0 ? `Resend in ${resendCooldown}s` : 'Resend verification email'}
        </button>
      </div>

      <p style={{ textAlign: 'center', marginTop: '20px', color: '#6b7280' }}>
        Back to <span style={{ color: '#667eea', cursor: 'pointer', fontWeight: '600' }} onClick={() => navigate('/login')}>login</span>
      </p>
    </div>
  );
}

export default VerifyEmail;
