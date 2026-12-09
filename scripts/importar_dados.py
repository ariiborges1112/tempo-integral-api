import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from app.database import db
from scripts.inep_transformacao import processar_zips


def inserir_em_lotes(colecao, documentos: list, tamanho_lote: int = 5000):
    if not documentos:
        return
    for i in range(0, len(documentos), tamanho_lote):
        colecao.insert_many(documentos[i : i + tamanho_lote])


def popular_programas_e_acompanhamentos(escolas: list):
    programas = [
        {
            "nome": "Programa Escola em Tempo Integral",
            "descricao": "Fomento à criação de matrículas em tempo integral na educação básica.",
            "esfera": "Federal",
            "orgao_responsavel": "Ministério da Educação (MEC)",
            "publico_alvo": "Educação Básica",
            "ano_inicio": 2023,
            "ano_fim": None,
            "ativo": True,
        },
        {
            "nome": "Escolas Estaduais de Educação Profissional (EEEP)",
            "descricao": "Ensino médio integrado à educação profissional em jornada integral.",
            "esfera": "Estadual",
            "orgao_responsavel": "SEDUC-CE",
            "publico_alvo": "Ensino Médio",
            "ano_inicio": 2008,
            "ano_fim": None,
            "ativo": True,
        },
    ]
    res_prog = db.programas.insert_many(programas)
    prog_ids = list(res_prog.inserted_ids)  # ObjectId reais para o $lookup funcionar

    estaduais = [e["codigo_inep"] for e in escolas if e["dependencia_administrativa"] == "Estadual"][:50]
    if estaduais:
        db.escolas.update_many(
            {"codigo_inep": {"$in": estaduais}},
            {"$set": {"programa_ids": prog_ids}},
        )

    agora = datetime.now(timezone.utc)
    acompanhamentos = [
        {
            "escola_codigo_inep": cod,
            "acao": "Acompanhamento de expansão de matrículas integrais",
            "descricao": "Verificação da oferta de jornada ampliada e infraestrutura de apoio.",
            "responsavel": "Equipe Técnica SEDUC-CE",
            "status": "Em andamento",
            "prioridade": "Alta",
            "data_prevista": agora + timedelta(days=30),
            "data_registro": agora,
            "data_atualizacao": agora,
        }
        for cod in estaduais[:20]
    ]
    if acompanhamentos:
        db.acompanhamentos.insert_many(acompanhamentos)


def main():
    print("1. Limpando coleções antigas...")
    for nome in ["escolas", "infraestrutura", "matriculas", "programas", "acompanhamentos"]:
        db[nome].drop()

    print("2. Extraindo e transformando os ZIPs do INEP (CE)...")
    escolas, infra, matriculas = processar_zips("CE")

    print("3. Inserindo documentos no MongoDB...")
    inserir_em_lotes(db.escolas, escolas)
    inserir_em_lotes(db.infraestrutura, infra)
    inserir_em_lotes(db.matriculas, matriculas)
    popular_programas_e_acompanhamentos(escolas)

    print("\nImportação concluída com sucesso!")
    for nome in ["escolas", "infraestrutura", "matriculas", "programas", "acompanhamentos"]:
        print(f" - {nome}: {db[nome].count_documents({})} documentos")


if __name__ == "__main__":
    main()