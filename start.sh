#!/bin/bash
echo "🚀 Starting DavixConverter Backend..."
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 not found. Install it with: brew install python"
    exit 1
fi

# Check LibreOffice
if [ ! -f "/Applications/LibreOffice.app/Contents/MacOS/soffice" ]; then
    echo "⚠️  LibreOffice not found."
    echo "Install it with: brew install --cask libreoffice"
    echo "Or download from: https://www.libreoffice.org/download/"
    echo ""
fi

# Install dependencies
echo "📦 Installing Python dependencies..."
pip3 install -r requirements.txt -q

echo ""
echo "✅ Backend running at: http://localhost:5000"
echo "🌐 Keep this Terminal window open while using DavixConverter"
echo "⛔ Press Ctrl+C to stop the server"
echo ""

python3 app.py
