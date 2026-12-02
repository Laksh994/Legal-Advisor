import React from 'react';

function ChatWindow({ messages, currentDocumentId }) {
  // Function to format message content with proper line breaks for numbered lists and bullet points
  const formatMessageContent = (content) => {
    if (!content) return '';
    
    let formatted = content;
    
    // Add line breaks before numbered lists that appear inline with text
    // Pattern: any character (except newline), whitespace, then "digit. " 
    // This handles cases like "text 1. Point" -> "text\n1. Point"
    // We look for the pattern and add a newline before it
    formatted = formatted.replace(/([^\n])(\s+)(\d+\.\s+)(?=\S)/g, '$1\n$3');
    
    // Add line breaks before bullet points (•, -, *)
    formatted = formatted.replace(/([^\n])(\s+)([•\-\*]\s)/g, '$1\n$3');
    
    // Split by newlines and process each line
    const lines = formatted.split('\n');
    const processedLines = [];
    
    lines.forEach((line, index) => {
      const trimmedLine = line.trim();
      
      if (!trimmedLine) {
        // Empty line - add spacing
        if (processedLines.length > 0) {
          processedLines.push(<div key={`break-${index}`} className="message-line-break">&nbsp;</div>);
        }
        return;
      }
      
      // Check if line is a numbered list item (including bold)
      const numberedMatch = trimmedLine.match(/^(\*\*)?(\d+\.\s+)(\*\*)?(.*)/);
      if (numberedMatch) {
        const isBold = numberedMatch[1] && numberedMatch[3];
        const number = numberedMatch[2];
        const text = numberedMatch[4] || '';
        
        processedLines.push(
          <div key={index} className="message-list-item numbered">
            <span className="list-number">{isBold ? <strong>{number}</strong> : number}</span>
            <span className="list-content">{text.trim()}</span>
          </div>
        );
        return;
      }
      
      // Check if line is a bullet point
      const bulletMatch = trimmedLine.match(/^([•\-\*]\s+)(.*)/);
      if (bulletMatch) {
        processedLines.push(
          <div key={index} className="message-list-item bullet">
            <span className="list-bullet">{bulletMatch[1]}</span>
            <span className="list-content">{bulletMatch[2]}</span>
          </div>
        );
        return;
      }
      
      // Regular line
      processedLines.push(
        <div key={index} className="message-text-line">{line}</div>
      );
    });
    
    return processedLines.length > 0 ? processedLines : [<div key="empty">{content}</div>];
  };

  return (
    <div className="chat-window-container">
      
      
      <div className="message-list">
        {messages.length === 0 ? (
          <div style={{ 
            textAlign: 'center', 
            color: '#9ca3af', 
            marginTop: '60px',
            fontSize: '1.1rem'
          }}>
            <div style={{ fontSize: '3rem', marginBottom: '16px' }}>🤖</div>
            <p>Start a conversation with your AI Legal Assistant</p>
            <p style={{ fontSize: '0.9rem', marginTop: '8px' }}>
                
            </p>
          </div>
        ) : (
          messages.map((msg, index) => {
            const messageKey = msg.id || `msg-${index}`;
            
            if (msg.role === 'system') {
              return (
                <div key={messageKey} className="message-row">
                  <div className="message-bubble system">
                    {msg.content}
                  </div>
                </div>
              );
            }

            
            if (msg.isAnalyzing) {
              return (
                <div key={messageKey} className={`message-row ${msg.role}`}>
                  <div className="message-avatar">
                    {msg.role === 'user' ? 'U' : 'AI'}
                  </div>
                  <div className={`message-bubble ${msg.role} analyzing`}>
                    <div className="message-content">
                      <span className="analyzing-text">Analyzing...</span>
                      <span className="typing-indicator">
                        <span></span>
                        <span></span>
                        <span></span>
                      </span>
                    </div>
                  </div>
                </div>
              );
            }

            return (
              <div key={messageKey} className={`message-row ${msg.role}`}>
                <div className="message-avatar">
                  {msg.role === 'user' ? 'U' : 'AI'}
                </div>
                <div className={`message-bubble ${msg.role}`}>
                  <div className="message-content">
                    {formatMessageContent(msg.content)}
                    {msg.isStreaming && <span className="typing-cursor">|</span>}
                  </div>
                  {msg.sources && msg.sources.length > 0 && (
                    <div className="message-sources">
                      <strong>Sources:</strong>
                      {msg.sources.map((source, i) => (
                        <div key={i}>• {source}</div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}

export default ChatWindow;