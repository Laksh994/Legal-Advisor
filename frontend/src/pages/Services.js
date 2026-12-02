import React from 'react';

function Services() {
  return (
    <div className="services-page">
      <h2>Our Services</h2>
      <p>
        We provide a comprehensive suite of AI-powered legal services designed 
        to meet your needs:
      </p>
      <div style={{ marginTop: '24px', lineHeight: '2' }}>
        <p><strong>📚 Legal Information Retrieval:</strong> Quick access to relevant legal information and case law</p>
        <p><strong>📄 Document Generation:</strong> Create complaints, affidavits, agreements, and other legal documents</p>
        <p><strong>🌐 Multilingual Support:</strong> Access legal assistance in multiple languages</p>
        <p><strong>💬 24/7 AI Assistant:</strong> Get instant answers to your legal questions anytime</p>
        <p><strong>🔒 Secure & Confidential:</strong> Your data is protected with enterprise-grade security</p>
      </div>
    </div>
  );
}

export default Services;