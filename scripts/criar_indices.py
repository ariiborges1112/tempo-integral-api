import sys
from pathlib import Path
from pymongo import ASCENDING

sys.path.append(str(Path(__file__).resolve().parent.parent))

from app.database import get_db


def main():
    db = get_db()
    filtro_teste = {"ano": 2024, "codigo_municipio": "2304400"}  # Fortaleza

    # 1. Remove índices anteriores (exceto _id) para medir antes
    db.matriculas.drop_indexes()
    antes = db.matriculas.find(filtro_teste).explain()["executionStats"]

    # 2. Cria os índices nas coleções principais
    db.escolas.create_index([("codigo_inep", ASCENDING)], unique=True)
    db.escolas.create_index([("municipio", ASCENDING), ("dependencia_administrativa", ASCENDING)])
    db.infraestrutura.create_index([("escola_codigo_inep", ASCENDING), ("ano", ASCENDING)], unique=True)
    db.matriculas.create_index([("escola_codigo_inep", ASCENDING), ("ano", ASCENDING), ("etapa", ASCENDING)])
    db.matriculas.create_index([("ano", ASCENDING), ("codigo_municipio", ASCENDING)])

    # 3. Mede novamente após a criação dos índices
    depois = db.matriculas.find(filtro_teste).explain()["executionStats"]

    print("=== COMPARATIVO DE DESEMPENHO (explain) ===")
    print(f"ANTES  -> Stage: {antes['executionStages']['stage']} | Docs examinados: {antes['totalDocsExamined']} | Tempo: {antes['executionTimeMillis']} ms")
    print(f"DEPOIS -> Stage: {depois['executionStages']['stage']} | Docs examinados: {depois['totalDocsExamined']} | Tempo: {depois['executionTimeMillis']} ms")


if __name__ == "__main__":
    main()