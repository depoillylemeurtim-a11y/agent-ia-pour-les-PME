import os
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
RESTAURANT_NAME = os.getenv("RESTAURANT_NAME", "Mon Restaurant")
RESTAURANT_EMAIL = os.getenv("RESTAURANT_EMAIL", "contact@restaurant.fr")
DEMO_MODE = os.getenv("DEMO_MODE", "true").lower() == "true"
DATABASE_PATH = os.getenv("DATABASE_PATH", "restaurant.db")

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
