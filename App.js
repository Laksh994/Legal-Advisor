import React, { useState, useEffect } from 'react';
import './App.css';
import { Routes, Route, useNavigate } from 'react-router-dom';
import Navbar from './components/Navbar';
import ChatWindow from './components/ChatWindow';
import MessageInput from './components/MessageInput';
import { sendMessage, sendMultilingualMessage, getChatHistory, clearChatHistory } from './services/apiService';
import Dashboard from './pages/Dashboard';
import Login from './pages/Login';
import Signup from './pages/Signup';
import VerifyEmail from './pages/VerifyEmail';
import About from './pages/About';
import Services from './pages/Services';
import Contacts from './pages/Contacts';
import DocumentGenerator from './pages/DocumentGenerator';


function Home() {
  const navigate = useNavigate();
  return (
    <div className="home-hero">
      <h2>
        <span className="welcome-text">Welcome to</span>
        <span className="title-text">AI Legal Advisor</span>
      </h2>
      <p>Simplified and instant legal information and document assistance powered by AI</p>
      <div className="hero-actions">
        <button onClick={() => navigate('/login')}>Login</button>
        <button onClick={() => navigate('/signup')}>Sign Up</button>
        <button onClick={() => navigate('/about')}>Learn More</button>
      </div>
    </div>
  );
}


function ProtectedRoute({ children, isAuthenticated }) {
  const navigate = useNavigate();

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login');
    }
  }, [isAuthenticated, navigate]);

  return isAuthenticated ? children : null;
}

function App() {
  const [messages, setMessages] = useState([]);
  const [currentDocumentId, setCurrentDocumentId] = useState(null);
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState(null);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState(null);

  
  useEffect(() => {
    // Set background image on body element
    document.body.style.backgroundImage = `url(${process.env.PUBLIC_URL}/2.png)`;
    document.body.style.backgroundSize = 'cover';
    document.body.style.backgroundPosition = 'center 20%';
    document.body.style.backgroundAttachment = 'fixed';
    
    const token = localStorage.getItem('accessToken');
    const userData = localStorage.getItem('user');
    
    if (token && userData) {
      setIsAuthenticated(true);
      setUser(JSON.parse(userData));
      
      loadChatHistory();
    }
    
    // Cleanup function to remove background on unmount
    return () => {
      document.body.style.backgroundImage = '';
      document.body.style.backgroundSize = '';
      document.body.style.backgroundPosition = '';
      document.body.style.backgroundAttachment = '';
    };
  }, []);

  
  useEffect(() => {
    if (isAuthenticated && user) {
      
      const timer = setTimeout(() => {
        loadChatHistory();
      }, 100);
      return () => clearTimeout(timer);
    }
    
  }, [isAuthenticated, user]);

  const loadChatHistory = async () => {
    try {
      
      const token = localStorage.getItem('accessToken');
      if (!token) {
        console.log('No token found, skipping chat history load');
        return;
      }

      console.log('Loading chat history with token:', token.substring(0, 20) + '...');
      const response = await getChatHistory(null, 20);
      if (response.data && response.data.messages) {
        
        const formattedMessages = response.data.messages.map((msg, idx) => ({
          id: msg.id || `msg-${idx}`,
          role: msg.role,
          content: msg.content,
          sources: msg.sources || [],
          isStreaming: false,
          isAnalyzing: false
        }));
        setMessages(formattedMessages);
        console.log('Chat history loaded successfully:', formattedMessages.length, 'messages');
      }
    } catch (err) {
      console.error('Error loading chat history:', err);
      if (err.response?.status === 401) {
        console.error('Unauthorized - token may be invalid or expired');
        
        localStorage.removeItem('accessToken');
        localStorage.removeItem('user');
        setIsAuthenticated(false);
        setUser(null);
      }
    }
  };

  useEffect(() => {
    const chatWindow = document.querySelector('.message-list');
    if (chatWindow) {
      
      chatWindow.scrollTo({
        top: chatWindow.scrollHeight,
        behavior: 'smooth'
      });
    }
  }, [messages]);

  const handleSendMessage = async (userInput) => {
    if (!userInput.trim()) return;

    const newUserMessage = { 
      id: `user-${Date.now()}`,
      role: 'user', 
      content: userInput 
    };
    setMessages(prevMessages => [...prevMessages, newUserMessage]);
    
    
    const analyzingMessageId = Date.now();
    const analyzingMessage = {
      id: analyzingMessageId,
      role: 'assistant',
      content: '',
      isAnalyzing: true,
      sources: []
    };
    setMessages(prevMessages => [...prevMessages, analyzingMessage]);
    
    setIsSending(true);
    setError(null);

    try {
      const chatHistory = messages.filter(msg => msg.role === 'user' || msg.role === 'assistant');
      
      
      const response = await sendMultilingualMessage(
        userInput,
        'auto', 
        chatHistory,
        currentDocumentId ? [currentDocumentId] : [],
        null 
      );
      
      const fullAnswer = response.data.answer; 
      const sources = response.data.sources || [];
      const detectedLang = response.data.detected_language;
      
      
      if (detectedLang && detectedLang !== 'en') {
        console.log(`Multilingual chat - Detected: ${detectedLang}`);
      }
      
      
      setMessages(prevMessages => {
        const filtered = prevMessages.filter(msg => msg.id !== analyzingMessageId);
        return filtered;
      });
      
      
      const assistantMessageId = `assistant-${Date.now()}`;
      const assistantMessage = {
        id: assistantMessageId,
        role: 'assistant',
        content: '',
        sources: sources,
        isStreaming: true
      };
      
      setMessages(prevMessages => [...prevMessages, assistantMessage]);
      
      
      const words = fullAnswer.split(/(\s+)/);
      let currentText = '';
      
      for (let i = 0; i < words.length; i++) {
        await new Promise(resolve => setTimeout(resolve, 30));
        currentText += words[i];
        
        setMessages(prevMessages => {
          const updated = [...prevMessages];
          const lastMessage = updated[updated.length - 1];
          if (lastMessage && lastMessage.id === assistantMessageId && lastMessage.isStreaming) {
            lastMessage.content = currentText;
            if (i === words.length - 1) {
              lastMessage.isStreaming = false;
            }
          }
          return updated;
        });
        
        if (i % 5 === 0) {
          setTimeout(() => {
            const chatWindow = document.querySelector('.message-list');
            if (chatWindow) {
              chatWindow.scrollTo({
                top: chatWindow.scrollHeight,
                behavior: 'smooth'
              });
            }
          }, 0);
        }
      }
      
      
      setTimeout(() => {
        const chatWindow = document.querySelector('.message-list');
        if (chatWindow) {
          chatWindow.scrollTo({
            top: chatWindow.scrollHeight,
            behavior: 'smooth'
          });
        }
      }, 0);
      
    } catch (err) {
      console.error('Error sending message:', err);
      setMessages(prevMessages => {
        const filtered = prevMessages.filter(msg => msg.id !== analyzingMessageId);
        return filtered;
      });
      
      const errorMessage = err.response?.data?.detail || 'Failed to get a response from the agent.';
      setMessages(prevMessages => [...prevMessages, { 
        id: `error-${Date.now()}`,
        role: 'system', 
        content: `Error: ${errorMessage}` 
      }]);
      setError(`Chat Error: ${errorMessage}`);
    } finally {
      setIsSending(false);
    }
  };

  const handleDocumentUpload = (documentId, fileName, analysis, message) => {
    // Set the current document ID for context in future queries
    setCurrentDocumentId(documentId);
    
    let content = `📄 Document loaded: "${fileName}" (ID: ${documentId.substring(0, 8)}...)\n\nYou can now ask questions about this document. The AI will use it as context for your queries.`;
    
    if (analysis) {
      content = `📄 Document loaded: "${fileName}"\n\n${message || "Here is the analysis of your document:"}\n\n${analysis}`;
    }

    // Add an assistant message showing the document was loaded
    setMessages(prevMessages => [...prevMessages, {
      id: `assistant-${Date.now()}`,
      role: 'assistant',
      content: content
    }]);
  };

  const handleLoginSuccess = (userData) => {
    setIsAuthenticated(true);
    setUser(userData);
    
    setTimeout(() => {
      loadChatHistory();
    }, 200);
  };

  const handleSignupSuccess = (userData) => {
    setIsAuthenticated(true);
    setUser(userData);
    
    setTimeout(() => {
      loadChatHistory();
    }, 200);
  };

  const handleClearChat = async () => {
    if (!window.confirm('Are you sure you want to clear all chat history? This action cannot be undone.')) {
      return;
    }
    try {
      await clearChatHistory();
      setMessages([]);
      setError(null);
    } catch (err) {
      console.error('Error clearing chat history:', err);
      setError('Failed to clear chat history');
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('accessToken');
    localStorage.removeItem('user');
    setIsAuthenticated(false);
    setUser(null);
    
  };

  return (
    <div className="App">
      <Navbar isAuthenticated={isAuthenticated} user={user} onLogout={handleLogout} />
      <main className="App-main">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login onLoginSuccess={handleLoginSuccess} />} />
          <Route path="/signup" element={<Signup onSignupSuccess={handleSignupSuccess} />} />
          <Route path="/verify-email" element={<VerifyEmail />} />
          <Route path="/dashboard" element={<ProtectedRoute isAuthenticated={isAuthenticated}><Dashboard /></ProtectedRoute>} />
          <Route path="/about" element={<About />} />
          <Route path="/services" element={<Services />} />
          <Route path="/contacts" element={<Contacts />} />
          
          <Route path="/chat" element={<ProtectedRoute isAuthenticated={isAuthenticated}>
            <div className="chat-page">
              <div className="chat-header">
                <h2>AI Legal Assistant</h2>
                <button onClick={handleClearChat} className="clear-chat-btn" title="Clear Chat History">
                  🗑️ Clear Chat
                </button>
              </div>
              <div className="chat-container">
                <ChatWindow messages={messages} currentDocumentId={currentDocumentId} />
                <MessageInput onSendMessage={handleSendMessage} isSending={isSending} onDocumentUpload={handleDocumentUpload} />
                {error && <p className="error-message">{error}</p>}
              </div>
            </div>
          </ProtectedRoute>} />
          <Route path="/documents" element={<ProtectedRoute isAuthenticated={isAuthenticated}><DocumentGenerator /></ProtectedRoute>} />
        </Routes>
      </main>
    </div>
  );
}

export default App;