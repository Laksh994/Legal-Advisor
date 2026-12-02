# LeagalAdvisor

A full-stack application combining a FastAPI backend with a React frontend for document processing and intelligent query answering using RAG (Retrieval Augmented Generation) technology.

## Project Overview

LeagalAdvisor is built with two main components:

### Backend
The backend is a **FastAPI** application that provides REST API endpoints for document management and AI-powered chat functionality.

**Key Features:**
- **RAG Pipeline**: Retrieves relevant documents and generates contextual responses using LLM
- **Document Processing**: Handles PDF document uploads and processing
- **Vector Store**: Uses FAISS for efficient semantic search on document embeddings
- **Multi-language Support**: Supports translation and multilingual document processing
- **Authentication**: Implements user authentication and authorization using JWT tokens
- **Chat History**: Maintains conversation history for each user
- **Email Verification**: User signup with email verification support
- **Database Integration**: SQLAlchemy ORM for data persistence

**Technology Stack:**
- **Framework**: FastAPI with Uvicorn server
- **LLM Integration**: Google Generative AI, Ollama
- **Vector Database**: FAISS (CPU-based)
- **Embeddings**: Sentence Transformers
- **Database**: SQLAlchemy with SQLite
- **PDF Processing**: PyPDF2, ReportLab
- **Authentication**: python-jose, bcrypt
- **Translation**: googletrans, langdetect, deep-translator
- **ML Libraries**: scikit-learn, TensorFlow/Keras
- **Testing**: pytest

### Frontend
The frontend is a **React** web application that provides an intuitive user interface for interacting with the backend.

**Key Features:**
- **Chat Interface**: Real-time chat window for querying documents
- **User Authentication**: Login and signup pages with email verification
- **Document Management**: Upload and manage documents
- **Responsive Design**: Modern UI with navigation bar
- **Dashboard**: Main dashboard for user interactions
- **Service Pages**: Information pages for services and contact
- **API Integration**: Axios-based API calls to backend

**Technology Stack:**
- **Framework**: React 19.1.0
- **Routing**: React Router DOM 7.9.6
- **HTTP Client**: Axios 1.9.0
- **Icons**: React Icons 5.5.0
- **Build Tool**: Create React App (react-scripts 5.0.1)
- **Testing**: Jest with React Testing Library

## Project Structure

```
leagaladvisor/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI application entry point
│   │   ├── api/
│   │   │   └── endpoints.py        # API route definitions
│   │   ├── core/
│   │   │   └── config.py           # Configuration settings
│   │   ├── models/
│   │   │   ├── chat_models.py      # Chat data models
│   │   │   ├── database.py         # Database models
│   │   │   └── multilingual_models.py
│   │   ├── services/
│   │   │   ├── agent.py            # AI agent logic
│   │   │   ├── auth_service.py     # Authentication service
│   │   │   ├── chat_history_service.py
│   │   │   ├── document_processor.py
│   │   │   ├── document_service.py
│   │   │   ├── embedding_generator.py
│   │   │   ├── indexer.py          # FAISS indexing
│   │   │   ├── llm_clients.py      # LLM integration
│   │   │   ├── rag_pipeline.py     # RAG pipeline
│   │   │   ├── translation_service.py
│   │   │   └── vector_store_manager.py
│   │   ├── uploads/                # Uploaded documents
│   │   └── vector_store_data/      # FAISS index files
│   └── requirements.txt            # Python dependencies
│
├── frontend/
│   ├── public/
│   │   ├── index.html
│   │   ├── manifest.json
│   │   └── robots.txt
│   ├── src/
│   │   ├── App.js                  # Main app component
│   │   ├── App.css
│   │   ├── index.js                # React entry point
│   │   ├── index.css
│   │   ├── components/
│   │   │   ├── ChatWindow.js       # Chat interface
│   │   │   ├── MessageInput.js     # Message input component
│   │   │   └── Navbar.js           # Navigation bar
│   │   ├── pages/
│   │   │   ├── About.js
│   │   │   ├── Contacts.js
│   │   │   ├── Dashboard.js        # Main dashboard
│   │   │   ├── DocumentGenerator.js
│   │   │   ├── Login.js
│   │   │   ├── Services.js
│   │   │   ├── Signup.js
│   │   │   └── VerifyEmail.js
│   │   └── services/
│   │       └── apiService.js       # API client service
│   ├── package.json
│   └── node_modules/               # (generated after npm install)
│
└── README.md                        # This file
```

## Getting Started

### Prerequisites

- **Python 3.8+** (for backend)
- **Node.js 16+** (for frontend)
- **npm** (for frontend dependency management)
- **pip** (for Python package management)

### Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Create a Python virtual environment:
   ```bash
   python -m venv venv
   ```

3. Activate the virtual environment:
   - Windows:
     ```bash
     venv\Scripts\activate
     ```
   - macOS/Linux:
     ```bash
     source venv/bin/activate
     ```

4. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

5. Configure environment variables:
   - Create a `.env` file in the `backend` directory with necessary configuration

6. Run the backend server:
   ```bash
   python -m uvicorn app.main:app --reload
   ```
   The API will be available at `http://localhost:8000`
   API documentation: `http://localhost:8000/docs`

### Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm start
   ```
   The application will open at `http://localhost:3000`

## API Endpoints

The backend provides REST API endpoints for:
- **Authentication**: User login, signup, email verification
- **Documents**: Upload, retrieve, delete documents
- **Chat**: Submit queries, get responses with document references
- **Vector Store**: Index management and semantic search

Full API documentation is available at `/docs` when the FastAPI server is running.

## Key Features

### Document Management
- Upload PDF documents
- Automatic text extraction and processing
- Semantic indexing using FAISS
- Support for multiple documents

### Intelligent Query System
- RAG-based responses using document context
- Multi-language support
- Chat history tracking
- Context-aware conversations

### User Management
- Secure authentication with JWT
- Email verification for new users
- User profile management
- Password encryption with bcrypt

## Environment Configuration

Backend configuration is managed through:
- `app/core/config.py`: Application settings
- `.env` file: Environment variables (create this file)

Key configuration includes:
- API endpoints and versioning
- Database URL
- Vector store path
- LLM API keys
- CORS settings

## Running Tests

### Backend Tests
```bash
cd backend
pytest
```

### Frontend Tests
```bash
cd frontend
npm test
```

## Production Deployment

### Backend
- Use a production ASGI server (Gunicorn with Uvicorn workers)
- Set `DEBUG=False` in configuration
- Configure proper CORS origins
- Use environment variables for sensitive data
- Deploy vector store with application

### Frontend
- Build optimized production bundle:
  ```bash
  npm run build
  ```
- Deploy to static hosting or serve from backend
- Update API base URL for production environment

## Contributing

1. Create a feature branch
2. Make your changes
3. Write tests for new functionality
4. Submit a pull request

## Troubleshooting

### Backend Issues
- Ensure all Python dependencies are installed correctly
- Check that environment variables are properly configured
- Verify FAISS index path exists and is writable

### Frontend Issues
- Clear node_modules and npm cache if experiencing issues:
  ```bash
  rm -r node_modules package-lock.json
  npm install
  ```
- Ensure backend server is running before making API calls

## License

This project is proprietary and confidential.

## Contact

For questions or support, please visit the Contacts page in the application.
Updated using Visual Studio Code.