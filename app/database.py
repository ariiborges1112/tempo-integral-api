"""Conexão única com o MongoDB. Os demais módulos importam as coleções daqui."""
from pymongo import MongoClient

from app.config import MONGO_DB, MONGO_URI

# MongoClient conecta de forma "preguiçosa": só tenta de fato na primeira operação.
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
db = client[MONGO_DB]

escolas = db["escolas"]
matriculas = db["matriculas"]
infraestrutura = db["infraestrutura"]
programas = db["programas"]
acompanhamentos = db["acompanhamentos"]
