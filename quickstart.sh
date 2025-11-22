#!/bin/bash

# RAG Battle 2 - Quick Start Script
# This script helps you get started quickly

echo "================================================"
echo "🚀 RAG Battle 2 - Quick Start"
echo "================================================"

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found!"
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate virtual environment
echo "📦 Activating virtual environment..."
source .venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet

echo ""
echo "✅ Setup complete!"
echo ""
echo "================================================"
echo "🔧 Next Steps:"
echo "================================================"
echo ""
echo "1. Start Neo4j in Docker:"
echo "   docker run -d --name neo4j \\"
echo "     -p 7474:7474 -p 7687:7687 \\"
echo "     -e NEO4J_AUTH=neo4j/password \\"
echo "     neo4j:latest"
echo ""
echo "2. Configure your .env file with API keys"
echo ""
echo "3. Run setup verification:"
echo "   python setup.py"
echo ""
echo "4. Start the application:"
echo "   streamlit run app.py"
echo ""
echo "================================================"
