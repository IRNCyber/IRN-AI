# IRN-AI — Multi‑Domain RAG + Web‑Search AI Chatbot

Production-style reference implementation of a multi-domain AI assistant (Legal / Medical / Coding / General) with:

- Orchestrator (domain + intent classifier, tool routing)
- RAG (FAISS + embeddings) with ingestion pipeline
- Real-time web search (Tavily or SerpAPI) + page fetch + LLM summarization
- Conversational memory (short-term SQLite + long-term vector memory)
- Streaming chat UI (Next.js) + streaming backend (FastAPI SSE)
- Docker + docker-compose + optional GitHub Actions CI

## 1) Quick start (local)

### Prereqs
- Python 3.11+
- Node.js 18+
- An OpenAI API key (or Ollama for local LLM)

### Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

### Frontend
```powershell
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

Open: http://localhost:3000

## 2) RAG ingestion

Put documents under `backend/data/docs/` then run:
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m scripts.ingest --docs-dir .\data\docs --index-dir .\data\indexes\kb
```

## 3) Sample test queries

- General: “Explain the difference between REST and GraphQL. Include actionable steps to choose.”
- Coding: “Generate a CI/CD pipeline for a Python + Next.js app using GitHub Actions.”
- Medical: “I have a sore throat and fever since yesterday—what should I watch for and when to seek care?”
- Legal: “What are the typical steps in creating an LLC in the US? Provide a checklist.” (Jurisdiction matters)
- Web: “What’s the latest stable release of Python today? Include sources.” (Triggers web search)

## 4) Deployment (Docker)
```powershell
cd infra
docker compose up --build
```

