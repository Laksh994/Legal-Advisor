import React from 'react';

function Contacts() {
  return (
    <div className="contacts-page">
      <h2>Contact Us</h2>
      <p>
        We'd love to hear from you! Whether you have questions, feedback, or 
        partnership inquiries, our team is here to help.
      </p>
      <div style={{ marginTop: '32px', lineHeight: '2' }}>
        <p><strong>📧 Email:</strong> support@legaladvisor.ai</p>
        <p><strong>📞 Phone:</strong> +1 (555) 123-4567</p>
        <p><strong>🏢 Office:</strong> 123 Legal Street, Suite 100, City, State 12345</p>
        <p><strong>🕐 Business Hours:</strong> Monday - Friday, 9:00 AM - 6:00 PM EST</p>
      </div>
      <p style={{ marginTop: '32px', color: '#667eea', fontWeight: '600' }}>
        For urgent support inquiries, please email us at urgent@legaladvisor.ai
      </p>
    </div>
  );
}

export default Contacts;