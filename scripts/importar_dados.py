import sys
from datetime import datetime, timezone
from pathlib import Path


sys.path.append(str(Path(__file__).resolve().parent.parent))

from app.database import get_db
from scripts.inep_transformacao import processar_zips


def inserir_em_lotes(colecao, documentos: list, tamanho_lote: int = 5000):
    if not documentos:
        return
    for i in range(0, len(documentos), tamanho_lote):
        colecao.insert_many(documentos[i : i + tamanho_lote])


def popular_programas_e_acompanhamentos(db, escolas: list):
    programas = [
        {
            "codigo": "ETI_MEC",
            "nome": "Programa Escola em Tempo Integral",
            "esfera": "federal",
            "orgao_responsavel": "Ministério da Educação (MEC)",
            "ano_criacao": 2023,
            "ativo": True,
            "url_oficial": "https://www.gov.br/mec/pt-br/escola-em-tempo-integral",
            "descricao": "Fomento à criação de matrículas em tempo integral na educação básica.",
        },
        {
            "codigo": "EEEP_CE",
            "nome": "Escolas Estaduais de Educação Profissional",
            "esfera": "estadual",
            "orgao_responsavel": "SEDUC-CE",
            "ano_criacao": 2008,
            "ativo": True,
            "url_oficial": "https://www.seduc.ce.gov.br/",
            "descricao": "Ensino médio integrado à educação profissional em jornada integral.",
        },
    ]
    res_prog = db.programas.insert_many(programas)
    prog_ids = [str(pid) for pid in res_prog.inserted_ids]

    # Vincula algumas escolas estaduais aos programas (relacionamento N:N)
    estaduais = [e["codigo_inep"] for e in escolas if e["dependencia_administrativa"] == "estadual"][:50]
    if estaduais:
        db.escolas.update_many(
            {"codigo_inep": {"$in": estaduais}},
            {"$set": {"programas_ids": prog_ids}},
        )

    # Cria registos iniciais de acompanhamento (relacionamento 1:N)
    acompanhamentos = [
        {
            "escola_codigo_inep": cod,
            "programa_codigo": "ETI_MEC",
            "data_visita": datetime(2025, 3, 15, tzinfo=timezone.utc),
            "responsavel": "Equipe Técnica SEDUC-CE",
            "status": "regular",
            "vagas_pactuadas": 120,
            "observacoes": "Oferta de jornada ampliada validada no censo.",
            "metas_cumpridas": True,
        }
        for cod in estaduais[:20]
    ]
    if acompanhamentos:
        db.acompanhamentos.insert_many(acompanhamentos)


def main():
    db = get_db()

    print("1. A limpar coleções antigas...")
    for nome in ["escolas", "infraestrutura", "matriculas", "programas", "acompanhamentos"]:
        db[nome].drop()

    print("2. A extrair e transformar os ZIPs do INEP (CE)...")
    escolas, infra, matriculas = processar_zips("CE")

    print("3. A inserir documentos no MongoDB...")
    inserir_em_lotes(db.escolas, escolas)
    inserir_em_lotes(db.infraestrutura, infra)
    inserir_em_lotes(db.matriculas, matriculas)
    popular_programas_e_acompanhamentos(db, escolas)

    print("\nImportação concluída com sucesso!")
    for nome in ["escolas", "infraestrutura", "matriculas", "programas", "acompanhamentos"]:
        print(f" - {nome}: {db[nome].count_documents({})} documentos")


if __name__ == "__main__":
    main()