import React from 'react';
import { Link, useNavigate } from 'react-router-dom';

function Navbar({ isAuthenticated, user, onLogout }) {
  const navigate = useNavigate();

  const handleLogout = () => {
    if (onLogout) {
      onLogout();
    }
    navigate('/');
  };

  return (
    <nav className="top-nav">
      <Link to="/" className="brand">Legal Advisor</Link>
      <div className="nav-right">
        <Link to="/about">About</Link>
        <Link to="/services">Services</Link>
        <Link to="/contacts">Contacts</Link>
        
        {isAuthenticated && user ? (
          <>
            <Link to="/chat">Chat</Link>
            <Link to="/dashboard">{user.name}</Link>
            <button 
              onClick={handleLogout}
              style={{
                background: '#667eea',
                color: 'white',
                border: 'none',
                padding: '8px 16px',
                borderRadius: '4px',
                cursor: 'pointer',
                fontSize: '14px'
              }}
            >
              Logout
            </button>
          </>
        ) : (
          <>
            <Link to="/login">Login</Link>
            <Link to="/signup" className="signup-btn">Sign Up</Link>
          </>
        )}
      </div>
    </nav>
  );
}

export default Navbar;