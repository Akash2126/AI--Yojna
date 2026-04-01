# AI Government Schemes Advisor

## Overview
AI-powered platform to check eligibility for Indian government schemes using profile matching, RAG search, and GenAI advisor.

## Structure
- `backend/` - FastAPI API, eligibility engine, LLaMA GenAI, RAG
- `frontend/` - React app with Tailwind
- `scraper/` - Scheme data scraper
- `data/` - Schemes JSON
- `tools/` - Debug/test scripts

## Backend Setup
```bash
cd backend
pip install -r requirements.txt
python main.py  # or uvicorn main:app --reload
```

## Frontend Setup
```bash
cd frontend
npm install
npm run dev  # or npm run build
```

## Run
Backend: http://localhost:8003
Frontend: http://localhost:3000

## Endpoints
- POST /check-eligibility
- POST /advisor/stream (SSE streaming)
- GET /schemes

## Dependencies
- Ollama LLaMA3.2 (local)
- Optional: Gemini API key (.env)

License: MIT
