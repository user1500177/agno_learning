#!/bin/bash

# Script to launch the AG-UI Dojo Frontend
# Dojo is an advanced interface for AG-UI agents.

DOJO_PATH="ag-ui/apps/dojo"

echo "-----------------------------------------------------------------"
echo "🥋 LAUNCHING AG-UI DOJO"
echo "-----------------------------------------------------------------"

if [ ! -d "$DOJO_PATH" ]; then
    echo "❌ Error: Dojo path not found at $DOJO_PATH"
    echo "Please ensure you have cloned the ag-ui repository into the root."
    exit 1
fi

echo "🚀 Starting Dojo development server..."
cd "$DOJO_PATH" || exit

# Using pnpm run dev as per package.json
pnpm run dev
