#!/bin/bash

# HomeSherlock Development Server
# Starts both backend and frontend with hot reload

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🔍 HomeSherlock Development Server${NC}"
echo "=================================="

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

cleanup() {
    echo -e "\n${RED}Shutting down...${NC}"
    kill $BACKEND_PID 2>/dev/null || true
    kill $FRONTEND_PID 2>/dev/null || true
    exit 0
}

trap cleanup SIGINT SIGTERM

if [ ! -d ".venv" ]; then
    echo -e "${RED}Error: .venv not found${NC}"
    exit 1
fi

source .venv/bin/activate

echo -e "${GREEN}Starting Backend (FastAPI)...${NC}"
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

sleep 2

echo -e "${GREEN}Starting Frontend (Vite)...${NC}"
cd "$SCRIPT_DIR/frontend"
npm run dev &
FRONTEND_PID=$!

echo ""
echo -e "${BLUE}=================================="
echo -e "🚀 HomeSherlock is running!"
echo -e "=================================="
echo -e "${GREEN}Backend:  ${NC}http://localhost:8000"
echo -e "${GREEN}Frontend: ${NC}http://localhost:5173"
echo -e "${GREEN}API Docs: ${NC}http://localhost:8000/docs"
echo -e "${BLUE}==================================${NC}"
echo ""
echo "Press Ctrl+C to stop all servers"

wait $BACKEND_PID $FRONTEND_PID
