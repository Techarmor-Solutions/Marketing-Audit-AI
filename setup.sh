#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "Setting up Marketing Tools AI..."

# Install Python dependencies
echo "Installing Python dependencies..."
pip3 install -r "$SCRIPT_DIR/requirements.txt" --quiet

# Create .env if it doesn't exist
if [ ! -f "$SCRIPT_DIR/config/.env" ]; then
    cp "$SCRIPT_DIR/config/.env.example" "$SCRIPT_DIR/config/.env"
    echo ""
    echo "Created config/.env — please add your DataForSEO credentials:"
    echo "  DATAFORSEO_LOGIN=your@email.com"
    echo "  DATAFORSEO_PASSWORD=your_api_password"
    echo ""
    echo "Get free trial at https://dataforseo.com"
fi

# Create ~/clients directory
mkdir -p "$HOME/clients/_default"
echo "Created ~/clients/ directory for client reports."

echo ""
echo "Setup complete! Commands available:"
echo "  /market set-client \"Client Name\"  — set active client"
echo "  /market quick <url>              — 60-second snapshot"
echo "  /market seo <url>               — full SEO audit"
echo "  /market audit <url>             — full marketing audit"
echo "  /market keywords <topic>        — keyword research"
