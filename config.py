"""
Configuration file for the Telegram Request Bot.
Loads environment variables and defines constants.
"""

import os
from dotenv import load_dotenv, set_key
from pathlib import Path

# Load environment variables from .env file
load_dotenv()

# Path to .env file for dynamic updates
ENV_FILE = Path(".env")

# Bot Configuration
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN not found in .env file")

# Supabase Configuration
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in .env file")

# Admin Configuration
ADMIN_IDS_STR = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = [int(id.strip()) for id in ADMIN_IDS_STR.split(",") if id.strip()]

# Bot Behavior Settings
REMOVE_ON_DONE = os.getenv("REMOVE_ON_DONE", "false").lower() == "true"

# Messages
INVALID_REQUEST_MESSAGE = """❌ সঠিকভাবে request করা হয়নি!
সঠিক উপায়:
👉 /request Interstellar"""

DUPLICATE_REQUEST_MESSAGE = "⚠️ {name} already requested! Current status: {status}"
NO_NAME_PROVIDED_MESSAGE = "❌ Please provide a name. Example: /request Interstellar"
WRONG_DONE_FORMAT_MESSAGE = "❌ Wrong format! Correct way: /done Interstellar | https://t.me/..."
NOT_FOUND_MESSAGE = "⚠️ '{name}' not found in the request list."

# Helper function to update .env file
def update_env(key: str, value: str):
    """Update a key in the .env file"""
    if ENV_FILE.exists():
        set_key(ENV_FILE, key, value)