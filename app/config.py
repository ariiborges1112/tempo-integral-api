"""Configurações lidas do arquivo .env (nunca coloque senhas no código)."""
import os

from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "tempo_integral")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
