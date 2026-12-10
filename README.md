<<<<<<< HEAD
# Interactive Document Q&A System using RAG & Vector Search

An enterprise-grade, full-stack AI assistant that answers questions from uploaded documents (PDF, DOCX, TXT) with precise page-level citations using **Retrieval Augmented Generation (RAG)**, **Gemini Models & Embeddings**, **ChromaDB**, **LangChain**, **FastAPI**, and **React**.

---

## Key Features

- **Multi-Format Document Upload**: Support for PDF (PyMuPDF with Tesseract OCR fallback for scanned documents), DOCX, and TXT files.
- **RAG Architecture**: Vector similarity search in ChromaDB combined with Gemini 2.5 Pro / Flash synthesis.
- **Source Citations**: Quotations with exact document names, page numbers, and snippet previews.
- **Interactive React UI**: Dark/Light mode toggle, typing response animation, markdown rendering, copy answer, chat history download, voice input & reading.
- **Multi-Document Filter**: Target specific uploaded files or query across your entire document repository.
- **Conversation Memory**: Follow-up questions, history tracking, memory reset, and auto-summarization.
- **Evaluation Dashboard**: Live benchmarks for Precision@K, Recall, Latency (ms), and Hallucination Audit.
- **Admin Dashboard**: System telemetry, document chunk statistics, vector database size monitoring, and index re-building.
- **JWT Authentication**: User signup, login, role-based access control (Admin / User).
- **Bonus Features**: Document executive summarization, cross-document comparison mode, and voice interaction.

---

## Tech Stack

| Component | Technology |
|---|---|
| **Frontend** | React, Vite, Lucide React, Recharts, React Markdown |
| **Backend** | FastAPI, Uvicorn, Pydantic v2, Python 3.11/3.13 |
| **LLM & Embeddings** | Gemini 2.5 Flash / Pro, Gemini Embedding (`text-embedding-004`) |
| **Vector Database** | ChromaDB (Cosine similarity persistence) |
| **Framework** | LangChain |
| **PDF & OCR Parser** | PyMuPDF (fitz), python-docx, PyTesseract OCR |
| **Database** | SQLite + SQLAlchemy |
| **Deployment** | Docker, Docker Compose, Render + Vercel |

---

## Getting Started

### Prerequisites

- Python 3.11 or higher
- Node.js 18+ and npm
- (Optional) Tesseract OCR binary installed on OS

---

### Quick Start (Local Development)

#### 1. Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables (.env)
cp .env.example .env
# Set GEMINI_API_KEY="your_api_key_here" in .env

# Run FastAPI dev server
uvicorn app.main:app --reload --port 8000
```
FastAPI Swagger API docs will be live at: `http://localhost:8000/docs`

#### 2. Frontend Setup
```bash
cd frontend

# Install node dependencies
npm install

# Run Vite dev server
npm run dev
```
Open `http://localhost:3000` in your browser.

---

### Docker Deployment

To launch the full stack via Docker Compose:
```bash
docker-compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`

---

## Deployment Instructions

### Backend (Render)
1. Create a new Web Service on Render and connect your GitHub repository.
2. Set Build Command: `pip install -r backend/requirements.txt`
3. Set Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Add Environment Variable: `GEMINI_API_KEY`

### Frontend (Vercel)
1. Import the `frontend/` directory into Vercel.
2. Framework Preset: **Vite**.
3. Set Build Command: `npm run build` and Output Directory: `dist`.
4. Deploy!
=======
# Interactive-Document-Q-A-System
An AI-powered document question-answering system using RAG, ChromaDB, vector search, and Gemini AI to generate accurate, context-aware answers with source citations.
>>>>>>> f00ab73d014f26672428a1a8cb3b151364dbb19b
