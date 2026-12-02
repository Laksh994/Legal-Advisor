import React from 'react';
import { useNavigate } from 'react-router-dom';

function Dashboard() {
  const navigate = useNavigate();

  return (
    <div className="dashboard-page">
      <div className="dashboard-header">
        <h1>Dashboard</h1>
        <p className="dashboard-subtitle">
          Welcome to your personal dashboard! From here, you can start conversations 
          with our AI legal assistant, manage your projects, and access all your legal 
          documents in one convenient location.
        </p>
      </div>

      <div className="quick-actions">
        <h2>Quick Actions</h2>
        <div className="action-buttons">
          <button onClick={() => navigate('/chat')} className="action-btn primary">
            ✨ Start Chat with AI Assistant
          </button>
          <button onClick={() => navigate('/documents')} className="action-btn secondary">
            📄 Generate Legal Document
          </button>
        </div>
      </div>
    </div>
  );
}

export default Dashboard;