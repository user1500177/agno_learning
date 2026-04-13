#!/bin/bash

# Agno Local Agent UI Setup Script
# This script clones the open-source Agent UI and prepares it for local use.

REPO_URL="https://github.com/agno-agi/agent-ui.git"
TARGET_DIR="temp_ui"

echo "-----------------------------------------------------------------"
echo "🚀 AGNO LOCAL AGENT UI SETUP"
echo "-----------------------------------------------------------------"

# 1. Clone the repository if it doesn't exist
if [ ! -d "$TARGET_DIR" ]; then
    echo "📦 Cloning Agent UI repository..."
    git clone "$REPO_URL" "$TARGET_DIR"
else
    echo "👀 Folder 'temp_ui' already exists. Skipping clone."
fi

cd "$TARGET_DIR" || exit

# 2. Install dependencies
echo "🔍 Checking for Node.js package manager..."
if command -v pnpm &> /dev/null; then
    echo "Detected pnpm. Installing dependencies..."
    pnpm install
    START_CMD="pnpm dev"
elif command -v npm &> /dev/null; then
    echo "Detected npm. Installing dependencies..."
    npm install
    START_CMD="npm run dev"
else
    echo "❌ Error: Neither npm nor pnpm was found. Please install Node.js."
    exit 1
fi

echo "-----------------------------------------------------------------"
echo "✅ SETUP COMPLETE!"
echo "-----------------------------------------------------------------"
echo "To start the AI interface, run:"
echo "cd scripts/$TARGET_DIR"
echo "$START_CMD"
echo ""
echo "Then open http://localhost:3000 in your browser."
echo "-----------------------------------------------------------------"
