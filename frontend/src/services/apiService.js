import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000/api/v1'; 

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});


apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('accessToken');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
    console.log('Request interceptor: Token added to request', config.url);
  } else {
    console.log('Request interceptor: No token found for request', config.url);
  }
  return config;
}, (error) => {
  return Promise.reject(error);
});


apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      console.error('401 Unauthorized - Token may be invalid or expired');
      
      
    }
    return Promise.reject(error);
  }
);



export const signup = (email, name, password) => {
  return apiClient.post('/auth/signup', {
    email,
    name,
    password,
  });
};

export const login = (email, password) => {
  return apiClient.post('/auth/login', {
    email,
    password,
  });
};

export const verifyEmail = (token) => {
  return apiClient.post('/auth/verify-email', {
    token,
  });
};

export const resendVerification = (email) => {
  return apiClient.post('/auth/resend-verification', {
    email,
  });
};

export const getCurrentUser = () => {
  return apiClient.get('/auth/me');
};

export const logout = () => {
  localStorage.removeItem('accessToken');
  localStorage.removeItem('user');
};



export const uploadDocument = (file) => {
  const formData = new FormData();
  formData.append('file', file);
  
  return apiClient.post('/document/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
};

export const sendMessage = (query, history, documentId) => {
  return apiClient.post('/chat/', {
    query,
    chat_history: history, 
    document_ids: documentId ? [documentId] : [], 
  });
};

export const getChatHistory = (sessionId = null, limit = 50) => {
  const params = new URLSearchParams();
  if (sessionId) params.append('session_id', sessionId);
  params.append('limit', limit);
  
  return apiClient.get(`/chat/history?${params.toString()}`);
};

export const deleteChatMessage = (messageId) => {
  return apiClient.delete(`/chat/history/${messageId}`);
};

export const clearChatHistory = (sessionId = null) => {
  const params = new URLSearchParams();
  if (sessionId) params.append('session_id', sessionId);
  
  return apiClient.delete(`/chat/history?${params.toString()}`);
};

export const previewDocument = (payload) => {
  return apiClient.post('/document/preview', payload);
};

export const generateDocument = (payload) => {
  return apiClient.post('/document/generate', payload, { 
    responseType: 'arraybuffer' 
  });
};



export const detectLanguage = (text) => {
  return apiClient.post('/multilingual/detect', { text });
};

export const translateText = (text, sourceLanguage = 'auto', targetLanguage = 'en') => {
  return apiClient.post('/multilingual/translate', {
    text,
    source_language: sourceLanguage,
    target_language: targetLanguage,
  });
};

export const getSupportedLanguages = () => {
  return apiClient.get('/multilingual/languages');
};

export const sendMultilingualMessage = (query, userLanguage = 'auto', history = [], documentIds = [], sessionId = null) => {
  return apiClient.post('/multilingual/chat', {
    query,
    user_language: userLanguage,
    chat_history: history,
    document_ids: documentIds,
    session_id: sessionId,
  });
};