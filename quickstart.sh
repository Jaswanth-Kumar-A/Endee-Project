#!/bin/bash
# Quick Start Script for RAG Agent System

echo "=================================="
echo "RAG Agent System - Quick Start"
echo "=================================="

# Check Python version
echo ""
echo "[1/5] Checking Python version..."
python_version=$(python --version 2>&1 | awk '{print $2}')
echo "✓ Python $python_version"

# Create virtual environment
echo ""
echo "[2/5] Setting up virtual environment..."
if [ ! -d "venv" ]; then
    python -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi

# Activate virtual environment
echo ""
echo "[3/5] Activating virtual environment..."
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "cygwin" ]]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi
echo "✓ Virtual environment activated"

# Install dependencies
echo ""
echo "[4/5] Installing dependencies..."
pip install -q -r requirements.txt
echo "✓ Dependencies installed"

# Create data directories
echo ""
echo "[5/5] Creating data directories..."
mkdir -p data/documents
mkdir -p data/temp_uploads
echo "✓ Data directories created"

echo ""
echo "=================================="
echo "Setup Complete!"
echo "=================================="
echo ""
echo "Next steps:"
echo ""
echo "1. Start Ollama (if using local LLM):"
echo "   ollama serve"
echo ""
echo "2. In another terminal, start the API:"
echo "   python api/main.py"
echo ""
echo "3. In another terminal, start the UI (optional):"
echo "   streamlit run ui/app.py"
echo ""
echo "4. Upload documents and start querying!"
echo ""
