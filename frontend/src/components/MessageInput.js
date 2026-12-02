import React, { useState, useEffect, useRef } from 'react';
import { detectLanguage, uploadDocument } from '../services/apiService';

function MessageInput({ onSendMessage, isSending, onDocumentUpload }) {
  const [input, setInput] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [detectedLanguage, setDetectedLanguage] = useState(null);
  const [showLanguageHint, setShowLanguageHint] = useState(false);
  const [selectedVoiceLanguage, setSelectedVoiceLanguage] = useState('en-US'); 
  const [showLanguageSelector, setShowLanguageSelector] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState(null);
  const recognitionRef = useRef(null);
  const fileInputRef = useRef(null);

  
  const voiceLanguages = {
    'en-US': '🇺🇸 English',
    'hi-IN': '🇮🇳 Hindi',
    'ta-IN': '🇮🇳 Tamil',
    'te-IN': '🇮🇳 Telugu',
    'ml-IN': '🇮🇳 Malayalam',
    'kn-IN': '🇮🇳 Kannada',
    'bn-IN': '🇮🇳 Bengali',
    'mr-IN': '🇮🇳 Marathi',
    'gu-IN': '🇮🇳 Gujarati',
    'pa-IN': '🇮🇳 Punjabi',
    'ur-IN': '🇮🇳 Urdu',
  };

  
  useEffect(() => {
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      recognitionRef.current = new SpeechRecognition();
      recognitionRef.current.continuous = false;
      recognitionRef.current.interimResults = false;
      recognitionRef.current.lang = selectedVoiceLanguage; 

      
      recognitionRef.current.onresult = async (event) => {
        const transcript = event.results[0][0].transcript;
        setInput(transcript);
        setIsListening(false);

        
        try {
          const response = await detectLanguage(transcript);
          if (response.data.success && response.data.language_code !== 'en') {
            setDetectedLanguage(response.data.language_name);
            setShowLanguageHint(true);
            setTimeout(() => setShowLanguageHint(false), 3000);
          }
        } catch (error) {
          console.error('Language detection error:', error);
        }
      };

      recognitionRef.current.onerror = (event) => {
        console.error('Speech recognition error:', event.error);
        setIsListening(false);
        if (event.error === 'no-speech') {
          alert('No speech detected. Please try again.');
        } else if (event.error === 'language-not-supported') {
          alert('This language is not supported by your browser.');
        }
      };

      recognitionRef.current.onend = () => {
        setIsListening(false);
      };
    }

    return () => {
      if (recognitionRef.current) {
        recognitionRef.current.stop();
      }
    };
  }, [selectedVoiceLanguage]); 

  const toggleListening = () => {
    if (!recognitionRef.current) {
      alert('Speech recognition is not supported in your browser. Please use Chrome or Edge.');
      return;
    }

    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      
      recognitionRef.current.lang = selectedVoiceLanguage;
      recognitionRef.current.start();
      setIsListening(true);
    }
  };

  const handleLanguageChange = (langCode) => {
    setSelectedVoiceLanguage(langCode);
    setShowLanguageSelector(false);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (input.trim() && !isSending) {
      onSendMessage(input);
      setInput('');
      setDetectedLanguage(null);
      setShowLanguageHint(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleFileSelect = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      handleFileUpload(file);
    }
  };

  const handleFileUpload = async (file) => {
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setUploadStatus('❌ Please select a PDF file');
      setTimeout(() => setUploadStatus(null), 3000);
      return;
    }

    const fileSizeMB = file.size / (1024 * 1024);
    if (fileSizeMB > 50) {
      setUploadStatus('❌ File size must be less than 50MB');
      setTimeout(() => setUploadStatus(null), 3000);
      return;
    }

    setIsUploading(true);
    setUploadStatus('📤 Uploading PDF...');

    try {
      const response = await uploadDocument(file);
      
      if (response.data.success) {
        setUploadStatus('✅ ' + response.data.message);
        
        // Call parent callback with document ID, analysis, and message
        if (onDocumentUpload) {
          onDocumentUpload(response.data.document_id, response.data.file_name, response.data.analysis, response.data.message);
        }

        // Auto-hide success message after 5 seconds
        setTimeout(() => setUploadStatus(null), 5000);
      } else {
        setUploadStatus(`❌ Upload failed: ${response.data.message || 'Unknown error'}`);
        setTimeout(() => setUploadStatus(null), 3000);
      }
    } catch (error) {
      console.error('Upload error:', error);
      const errorMsg = error.response?.data?.detail || error.message || 'Upload failed';
      setUploadStatus(`❌ Error: ${errorMsg}`);
      setTimeout(() => setUploadStatus(null), 3000);
    } finally {
      setIsUploading(false);
      // Reset file input
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  return (
    <div className="message-input-wrapper">
      {uploadStatus && (
        <div className="upload-status">
          {uploadStatus}
        </div>
      )}
      
      {showLanguageSelector && (
        <div className="voice-language-selector">
          <div className="language-selector-header">
            Select Voice Language
          </div>
          {Object.entries(voiceLanguages).map(([code, name]) => (
            <div
              key={code}
              className={`language-option ${selectedVoiceLanguage === code ? 'active' : ''}`}
              onClick={() => handleLanguageChange(code)}
            >
              {name}
              {selectedVoiceLanguage === code && <span className="checkmark">✓</span>}
            </div>
          ))}
        </div>
      )}

      <div className="message-input-container">
        
        <button
          className="language-selector-btn"
          onClick={() => setShowLanguageSelector(!showLanguageSelector)}
          disabled={isSending || isListening || isUploading}
          type="button"
          title="Select voice language"
        >
          <svg 
            width="20" 
            height="20" 
            viewBox="0 0 24 24" 
            fill="none" 
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <circle cx="12" cy="12" r="10"/>
            <line x1="2" y1="12" x2="22" y2="12"/>
            <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>
          </svg>
        </button>

        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf"
          onChange={handleFileSelect}
          style={{ display: 'none' }}
          disabled={isSending || isUploading}
        />

        <button 
          className="file-upload-btn"
          onClick={() => fileInputRef.current?.click()}
          disabled={isSending || isUploading}
          type="button"
          title="Upload PDF document"
        >
          <svg 
            width="20" 
            height="20" 
            viewBox="0 0 24 24" 
            fill="none" 
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
            <polyline points="17 8 12 3 7 8"></polyline>
            <line x1="12" y1="3" x2="12" y2="15"></line>
          </svg>
        </button>
        
        <button 
          className={`mic-button ${isListening ? 'listening' : ''}`}
          onClick={toggleListening}
          disabled={isSending || isUploading}
          type="button"
          title={`Voice input (${voiceLanguages[selectedVoiceLanguage]})`}
        >
          <svg 
            width="20" 
            height="20" 
            viewBox="0 0 24 24" 
            fill="none" 
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            {isListening ? (
              <>
                <rect x="9" y="2" width="6" height="11" rx="3" />
                <path d="M12 18v4" />
                <path d="M8 22h8" />
                <circle cx="12" cy="7" r="2" fill="currentColor" />
              </>
            ) : (
              <>
                <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" y1="19" x2="12" y2="23" />
                <line x1="8" y1="23" x2="16" y2="23" />
              </>
            )}
          </svg>
        </button>
        
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder={isListening ? `Listening in ${voiceLanguages[selectedVoiceLanguage]}...` : "Ask me anything in any language..."}
          disabled={isSending || isListening || isUploading}
        />
        
        <button 
          onClick={handleSubmit} 
          disabled={isSending || !input.trim() || isUploading}
          type="submit"
        >
          <svg 
            width="20" 
            height="20" 
            viewBox="0 0 24 24" 
            fill="none" 
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <line x1="22" y1="2" x2="11" y2="13"></line>
            <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
          </svg>
        </button>
      </div>
    </div>
  );
}

export default MessageInput;