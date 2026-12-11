import json
from pathlib import Path
from app.database import db

PASTA_DADOS = Path("dados_ceara")
COLECOES = ["escolas", "infraestrutura", "matriculas", "programas", "acompanhamentos"]

def importar():
    for nome in COLECOES:
        arquivo = PASTA_DADOS / f"{nome}.json"
        if not arquivo.exists():
            print(f"[AVISO] Ficheiro {arquivo} não encontrado.")
            continue

        with open(arquivo, "r", encoding="utf-8") as f:
            registros = json.load(f)

        db[nome].delete_many({})
        if registros:
            db[nome].insert_many(registros)
        print(f"[OK] {nome}: {len(registros)} documentos importados.")

if __name__ == "__main__":
    importar()