"""
config.py — Load settings and API keys for Marketing Tools AI
"""
import os
import json
from pathlib import Path
from dotenv import load_dotenv

# Load .env from config/ directory
_env_path = Path(__file__).parent.parent / "config" / ".env"
load_dotenv(_env_path)

# Script directory (for calling other scripts)
SCRIPTS_DIR = Path(__file__).parent
PROJECT_DIR = SCRIPTS_DIR.parent

# API Keys
DATAFORSEO_LOGIN = os.getenv("DATAFORSEO_LOGIN", "")
DATAFORSEO_PASSWORD = os.getenv("DATAFORSEO_PASSWORD", "")
PAGESPEED_API_KEY = os.getenv("PAGESPEED_API_KEY", "")

# Clients base directory
CLIENTS_DIR = Path.home() / "clients"
CLIENTS_DIR.mkdir(exist_ok=True)

# Active client config
CLIENT_CONFIG_PATH = Path.home() / ".claude" / "market-client.json"

def has_dataforseo() -> bool:
    return bool(DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD)

def get_scripts_dir() -> Path:
    return SCRIPTS_DIR
