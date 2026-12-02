import React, { useState } from 'react';
import { generateDocument, previewDocument } from '../services/apiService';

function DocumentGenerator() {
  const [formData, setFormData] = useState({
    documentType: 'complaint',
    name: '',
    address: '',
    phoneNumber: '',
    purpose: '',
    additionalDetails: ''
  });
  
  const [preview, setPreview] = useState(null);
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(false);
  const [showPreview, setShowPreview] = useState(false);

  const documentTypes = [
    { value: 'complaint', label: 'Complaint' },
    { value: 'affidavit', label: 'Affidavit' },
    { value: 'agreement', label: 'Agreement' },
    { value: 'contract', label: 'Contract' },
    { value: 'notice', label: 'Legal Notice' },
    { value: 'petition', label: 'Petition' },
    { value: 'consumer_complaint', label: 'Consumer Complaint' },
    { value: 'fir', label: 'FIR Template' }
  ];

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const validateForm = () => {
    const { name, address, phoneNumber, purpose } = formData;
    if (!name.trim()) {
      setStatus('⚠️ Please enter your name');
      return false;
    }
    if (!address.trim()) {
      setStatus('⚠️ Please enter your address');
      return false;
    }
    if (!phoneNumber.trim()) {
      setStatus('⚠️ Please enter your phone number');
      return false;
    }
    if (!purpose.trim()) {
      setStatus('⚠️ Please describe the purpose of the document');
      return false;
    }
    return true;
  };

  const handlePreview = async () => {
    if (!validateForm()) return;

    setLoading(true);
    setStatus('Analyzing your input and generating preview...');
    setShowPreview(false);
    
    try {
      const payload = {
        document_type: formData.documentType,
        query: formData.purpose,
        metadata: {
          name: formData.name,
          address: formData.address,
          phone_number: formData.phoneNumber,
          additional_details: formData.additionalDetails || ''
        }
      };

      console.log('📤 Sending preview request:', payload);
      const response = await previewDocument(payload);
      console.log('📥 Preview response:', response);
      
      if (response.data && response.data.need_more_info) {
        const message = response.data.message || 'Need more information';
        setStatus(`⚠️ ${message}`);
        
        if (response.data.missing_details && response.data.missing_details.length > 0) {
          console.log('Missing details:', response.data.missing_details);
        }
        return;
      }

      if (response.data && response.data.preview) {
        setPreview(response.data.preview);
        setShowPreview(true);
        setStatus('✅ Preview generated successfully! Review the document and download PDF when ready.');
      } else {
        setStatus('❌ Error: No preview data received');
      }
    } catch (err) {
      console.error('❌ Preview error:', err);
      const message = err.response?.data?.detail || err.message || 'Failed to generate preview';
      setStatus(`❌ Error: ${message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async () => {
    if (!validateForm()) return;

    setLoading(true);
    setStatus('Generating PDF... This may take a few moments.');
    
    try {
      const payload = {
        document_type: formData.documentType,
        query: formData.purpose,
        metadata: {
          name: formData.name,
          address: formData.address,
          phone_number: formData.phoneNumber,
          additional_details: formData.additionalDetails || ''
        }
      };

      console.log('📤 Sending PDF generation request:', payload);
      const response = await generateDocument(payload);
      console.log('📥 PDF response received, size:', response.data?.size || response.data?.byteLength || 'unknown');

      
      if (response.data && typeof response.data === 'object' && response.data.need_more_info) {
        setStatus(`⚠️ ${response.data.message || 'Need more information'}`);
        return;
      }

      if (response.data && typeof response.data === 'object' && response.data.detail) {
        setStatus(`❌ Error: ${response.data.detail}`);
        return;
      }

      
      if (!response.data || response.data.size === 0 || response.data.byteLength === 0) {
        setStatus('❌ Error: Received empty PDF file');
        return;
      }

      
      const blob = new Blob([response.data], { type: 'application/pdf' });
      
      
      if (blob.size === 0) {
        setStatus('❌ Error: Generated PDF is empty');
        return;
      }

      console.log('✅ PDF blob created, size:', blob.size);
      
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${formData.documentType}_${formData.name.replace(/\s+/g, '_')}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      
      setStatus(`✅ PDF downloaded successfully! (${(blob.size / 1024).toFixed(2)} KB)`);
    } catch (err) {
      console.error('❌ Download error:', err);
      console.error('Error response:', err.response);
      
      let message = 'Failed to generate document';
      
      if (err.response?.data) {
        
        if (typeof err.response.data === 'string') {
          message = err.response.data;
        } else if (err.response.data.detail) {
          message = err.response.data.detail;
        } else if (err.response.data.message) {
          message = err.response.data.message;
        }
      } else if (err.message) {
        message = err.message;
      }
      
      setStatus(`❌ Error: ${message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setFormData({
      documentType: 'complaint',
      name: '',
      address: '',
      phoneNumber: '',
      purpose: '',
      additionalDetails: ''
    });
    setPreview(null);
    setShowPreview(false);
    setStatus(null);
  };


  const handleCopyToClipboard = () => {
    if (preview) {
      navigator.clipboard.writeText(preview).then(() => {
        setStatus('✅ Document copied to clipboard! You can paste it into any editor.');
        setTimeout(() => setStatus('ℹ️ You can now download the PDF version'), 3000);
      }).catch(err => {
        console.error('Clipboard error:', err);
        setStatus('❌ Failed to copy to clipboard');
      });
    }
  };

  return (
    <div className="document-generator">
      <div className="generator-header">
        <h2>AI-Powered Legal Document Generator</h2>
        <p className="generator-description">
          Our advanced AI legal assistant helps you create professional, legally compliant documents 
          tailored to Indian law. Whether you need a complaint, affidavit, agreement, contract, or any 
          other legal document, simply provide the required information and our AI will generate a 
          comprehensive document for you.
        </p>
        <p className="generator-subtitle">
          Fill in the details below to generate your customized Indian legal document. Our system uses 
          advanced natural language processing to understand your requirements and create documents that 
          comply with Indian legal standards and practices.
        </p>
      </div>

      <div className="generator-content">
        <div className="form-section">
          <h3>Document Details</h3>
          
          <div className="form-group">
            <label htmlFor="documentType">Document Type *</label>
            <select
              id="documentType"
              name="documentType"
              value={formData.documentType}
              onChange={handleInputChange}
              disabled={loading}
            >
              {documentTypes.map(type => (
                <option key={type.value} value={type.value}>
                  {type.label}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="name">Full Name *</label>
            <input
              id="name"
              name="name"
              type="text"
              value={formData.name}
              onChange={handleInputChange}
              placeholder="Enter your full name"
              disabled={loading}
            />
          </div>

          <div className="form-group">
            <label htmlFor="address">Address *</label>
            <textarea
              id="address"
              name="address"
              value={formData.address}
              onChange={handleInputChange}
              placeholder="Enter your complete address with PIN code"
              rows={3}
              disabled={loading}
            />
          </div>

          <div className="form-group">
            <label htmlFor="phoneNumber">Phone Number *</label>
            <input
              id="phoneNumber"
              name="phoneNumber"
              type="tel"
              value={formData.phoneNumber}
              onChange={handleInputChange}
              placeholder="Enter your phone number (e.g., +91 9876543210)"
              disabled={loading}
            />
          </div>

          <div className="form-group">
            <label htmlFor="purpose">Purpose/Description *</label>
            <textarea
              id="purpose"
              name="purpose"
              value={formData.purpose}
              onChange={handleInputChange}
              placeholder="Describe the purpose and key details: date, time, location, what happened, damages, etc."
              rows={6}
              disabled={loading}
            />
            <small style={{ color: '#6b7280', fontSize: '0.85rem', marginTop: '4px', display: 'block' }}>
              💡 Tip: Include date, time, location, parties involved, what happened, and damages for better results
            </small>
          </div>

          <div className="form-group">
            <label htmlFor="additionalDetails">Additional Details (Optional)</label>
            <textarea
              id="additionalDetails"
              name="additionalDetails"
              value={formData.additionalDetails}
              onChange={handleInputChange}
              placeholder="Any additional information, FIR details, or specific requirements"
              rows={3}
              disabled={loading}
            />
          </div>

          <div className="form-actions">
            <button 
              onClick={handlePreview} 
              disabled={loading}
              className="btn-preview"
            >
              {loading ? '⏳ Processing...' : '👁️ Generate Preview'}
            </button>
            <button 
              onClick={handleDownload} 
              disabled={loading}
              className="btn-download"
            >
              {loading ? '⏳ Processing...' : '📥 Download PDF'}
            </button>
            <button 
              onClick={handleReset} 
              disabled={loading}
              className="btn-reset"
            >
              🔄 Reset Form
            </button>
          </div>

          {status && (
            <div className={`status-message ${status.includes('Error') || status.includes('❌') ? 'error' : status.includes('⚠️') ? 'warning' : 'success'}`}>
              {status}
            </div>
          )}
        </div>

        {showPreview && preview && (
          <div className="preview-section">
            <h3>
              Document Preview
              <div className="preview-actions">
                <button onClick={handleCopyToClipboard} className="btn-copy" title="Copy to clipboard">
                  📋 Copy
                </button>
              </div>
            </h3>
            <div className="preview-content">
              <div className="preview-scroll">
                {preview.split('\n').map((line, index) => (
                  <p key={index}>{line || '\u00A0'}</p>
                ))}
              </div>
            </div>
            <button onClick={() => setShowPreview(false)} className="btn-close-preview">
              ✖️ Close Preview
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

export default DocumentGenerator;