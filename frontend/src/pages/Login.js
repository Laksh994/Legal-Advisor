import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { login } from '../services/apiService';

function Login({ onLoginSuccess }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    setError('');

    try {
      const response = await login(email, password);
      console.log('Login response:', response.data);
      
      if (response.data.success) {
        
        localStorage.setItem('accessToken', response.data.access_token);
        const userData = {
          id: response.data.user_id,
          email: response.data.email,
          name: response.data.name,
          is_verified: response.data.is_verified,
        };
        localStorage.setItem('user', JSON.stringify(userData));
        
        console.log('Token saved:', response.data.access_token);
        console.log('User data saved:', userData);
        
        
        if (onLoginSuccess) {
          onLoginSuccess(userData);
        }
        
        
        if (!response.data.is_verified) {
          console.log('Email not verified, redirecting to verify-email-pending');
          navigate('/verify-email-pending');
        } else {
          console.log('Email verified, redirecting to dashboard');
          navigate('/dashboard');
        }
      } else {
        setError(response.data.message || 'Login failed');
      }
    } catch (err) {
      console.error('Login error:', err);
      setError(err.response?.data?.detail || err.message || 'An error occurred. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <h2>Welcome Back</h2>
      <form onSubmit={handleSubmit} className="auth-form">
        <input 
          type="email" 
          placeholder="Email address" 
          value={email} 
          onChange={(e) => setEmail(e.target.value)} 
          required 
          disabled={isLoading}
        />
        <input 
          type="password" 
          placeholder="Password" 
          value={password} 
          onChange={(e) => setPassword(e.target.value)} 
          required 
          disabled={isLoading}
        />
        {error && <p style={{ color: '#ef4444', fontSize: '14px' }}>{error}</p>}
        <button type="submit" disabled={isLoading}>
          {isLoading ? 'Signing in...' : 'Sign In'}
        </button>
      </form>
      <p style={{ textAlign: 'center', marginTop: '20px', color: '#6b7280' }}>
        Don't have an account? <span style={{ color: '#667eea', cursor: 'pointer', fontWeight: '600' }} onClick={() => navigate('/signup')}>Sign up</span>
      </p>
      <p style={{ textAlign: 'center', marginTop: '10px', color: '#6b7280' }}>
        Forgot password? <span style={{ color: '#667eea', cursor: 'pointer', fontWeight: '600' }}>Reset here</span>
      </p>
    </div>
  );
}

export default Login;