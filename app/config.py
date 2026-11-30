"""Reads settings from the .env file / environment variables."""
import os
from dotenv import load_dotenv

load_dotenv()

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")
DB_PATH = os.getenv("DB_PATH", "data/meetnote.db")
PDF_DIR = os.getenv("PDF_DIR", "data/pdfs")

SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER)

os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
os.makedirs(PDF_DIR, exist_ok=True)
