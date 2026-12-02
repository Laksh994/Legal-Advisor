import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { signup } from '../services/apiService';

function Signup({ onSignupSuccess }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    setError('');

    
    if (password.length < 8) {
      setError('Password must be at least 8 characters long');
      setIsLoading(false);
      return;
    }

    try {
      const response = await signup(email, name, password);
      
      if (response.data.success) {
        
        localStorage.setItem('signupToken', response.data.token);
        localStorage.setItem('signupEmail', email);
        const userData = {
          email: email,
          name: name,
        };
        localStorage.setItem('user', JSON.stringify(userData));
        
        
        if (onSignupSuccess) {
          onSignupSuccess(userData);
        }
        
        
        navigate('/verify-email', { state: { email, token: response.data.token } });
      } else {
        setError(response.data.message || 'Signup failed');
      }
    } catch (err) {
      const errorMessage = err.response?.data?.detail || 
                          (err.response?.data?.message) ||
                          'An error occurred. Please try again.';
      setError(errorMessage);
      console.error('Signup error:', err);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <h2>Create Account</h2>
      <form onSubmit={handleSubmit} className="auth-form">
        <input 
          type="text" 
          placeholder="Full name" 
          value={name} 
          onChange={(e) => setName(e.target.value)} 
          required 
          disabled={isLoading}
        />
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
          placeholder="Password (min. 8 characters)" 
          value={password} 
          onChange={(e) => setPassword(e.target.value)} 
          required 
          minLength={8}
          disabled={isLoading}
        />
        {error && <p style={{ color: '#ef4444', fontSize: '14px' }}>{error}</p>}
        <button type="submit" disabled={isLoading}>
          {isLoading ? 'Creating Account...' : 'Create Account'}
        </button>
      </form>
      <p style={{ textAlign: 'center', marginTop: '20px', color: '#6b7280' }}>
        Already have an account? <span style={{ color: '#667eea', cursor: 'pointer', fontWeight: '600' }} onClick={() => navigate('/login')}>Sign in</span>
      </p>
    </div>
  );
}

export default Signup;