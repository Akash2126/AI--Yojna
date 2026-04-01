#!/bin/bash
# Quick start script for AI Government Scheme Platform
# Usage: ./start.sh

echo ""
echo "🇮🇳  Yojana AI — Government Scheme Eligibility Platform"
echo "========================================================"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.10+"
    exit 1
fi

# Check Node.js
if ! command -v node &> /dev/null; then
    echo "❌ Node.js not found. Please install Node.js 18+"
    exit 1
fi

# Setup backend
echo "📦 Setting up backend..."
cd backend

if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "  ✅ Created backend/.env — Please add your GEMINI_API_KEY"
fi

if [ ! -d "../venv" ]; then
    echo "  Creating virtual environment..."
    python3 -m venv ../venv
fi

source ../venv/bin/activate
pip install -r ../requirements.txt -q

# Setup frontend
echo "📦 Setting up frontend..."
cd ../frontend

if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "  ✅ Created frontend/.env"
fi

if [ ! -d "node_modules" ]; then
    echo "  Installing npm packages (this may take a moment)..."
    npm install --silent
fi

cd ..

echo ""
echo "🚀 Starting services..."
echo ""

# Start backend in background
cd backend
source ../venv/bin/activate
uvicorn main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
echo "  ✅ Backend running at http://localhost:8000"
echo "  📖 API Docs at http://localhost:8000/docs"

# Start frontend
cd ../frontend
echo "  ✅ Starting frontend at http://localhost:3000"
echo ""
echo "  Press Ctrl+C to stop all services"
echo ""

# Cleanup on exit
trap "kill $BACKEND_PID; exit" INT TERM

npm start

# Cleanup
kill $BACKEND_PID
