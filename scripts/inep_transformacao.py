import io
import zipfile
from pathlib import Path
import pandas as pd

PASTA_DADOS = Path(__file__).resolve().parent.parent / "dados"

ETAPAS_MAP = [
    ("educacao_infantil", "QT_MAT_INF", "QT_MAT_INF_INT"),
    ("fundamental_anos_iniciais", "QT_MAT_FUND_AI", "QT_MAT_FUND_AI_INT"),
    ("fundamental_anos_finais", "QT_MAT_FUND_AF", "QT_MAT_FUND_AF_INT"),
    ("ensino_medio", "QT_MAT_MED", "QT_MAT_MED_INT"),
    ("eja", "QT_MAT_EJA", "QT_MAT_EJA_INT"),
    ("educacao_profissional", "QT_MAT_PROF", "QT_MAT_PROF_INT"),
]

DEPENDENCIA_MAP = {1: "federal", 2: "estadual", 3: "municipal", 4: "privada"}
LOCALIZACAO_MAP = {1: "urbana", 2: "rural"}


def ler_csv_do_zip(caminho_zip: Path) -> pd.DataFrame:
    with zipfile.ZipFile(caminho_zip, "r") as zf:
        candidatos = [
            nome for nome in zf.namelist()
            if nome.lower().endswith(".csv")
            and (
                "microdados_ed_basica" in nome.lower()
                or "tabela_escola" in nome.lower()
            )
        ]
        if not candidatos:
            raise FileNotFoundError(f"Nenhum CSV de escolas encontrado dentro de {caminho_zip.name}")

        print(f"  -> Arquivo interno: {candidatos[0]}")
        with zf.open(candidatos[0]) as f:
            return pd.read_csv(
                io.TextIOWrapper(f, encoding="latin1"),
                sep=";",
                low_memory=False,
                na_values=["", "--", "NA", "null"],
            )


def _to_int(val) -> int:
    try:
        return 0 if pd.isna(val) else int(float(val))
    except (ValueError, TypeError):
        return 0


def _to_bool(val, inverter: bool = False) -> bool:
    flag = _to_int(val) == 1
    return not flag if inverter else flag


def processar_zips(uf: str = "CE"):
    escolas_dict = {}
    infra_docs = []
    matriculas_docs = []

    zips = sorted(PASTA_DADOS.glob("*.zip"))
    if not zips:
        raise FileNotFoundError(f"Nenhum arquivo .zip encontrado em {PASTA_DADOS}")

    for caminho_zip in zips:
        print(f"Lendo {caminho_zip.name}...")
        df = ler_csv_do_zip(caminho_zip)
        df = df[(df["SG_UF"] == uf.upper()) & (df["TP_SITUACAO_FUNCIONAMENTO"] == 1)].copy()

        for _, row in df.iterrows():
            cod_inep = str(_to_int(row.get("CO_ENTIDADE"))).zfill(8)
            ano = _to_int(row.get("NU_ANO_CENSO"))
            municipio = str(row.get("NO_MUNICIPIO", "")).strip()
            cod_mun = str(_to_int(row.get("CO_MUNICIPIO"))).zfill(7)
            dep = DEPENDENCIA_MAP.get(_to_int(row.get("TP_DEPENDENCIA")), "municipal")
            loc = LOCALIZACAO_MAP.get(_to_int(row.get("TP_LOCALIZACAO")), "urbana")

            escolas_dict[cod_inep] = {
                "codigo_inep": cod_inep,
                "nome": str(row.get("NO_ENTIDADE", "")).strip(),
                "uf": uf.upper(),
                "municipio": municipio,
                "codigo_municipio": cod_mun,
                "dependencia_administrativa": dep,
                "localizacao": loc,
                "ativa": True,
                "programas_ids": [],
            }

            infra_docs.append({
                "escola_codigo_inep": cod_inep,
                "ano": ano,
                "biblioteca": _to_bool(row.get("IN_BIBLIOTECA")),
                "refeitorio": _to_bool(row.get("IN_REFEITORIO")),
                "internet": _to_bool(row.get("IN_INTERNET")),
                "quadra_esportes": _to_bool(row.get("IN_QUADRA_ESPORTES")),
                "laboratorio_informatica": _to_bool(row.get("IN_LABORATORIO_INFORMATICA")),
                "alimentacao_escolar": _to_bool(row.get("IN_ALIMENTACAO")),
                "agua_potavel": _to_bool(row.get("IN_AGUA_POTAVEL")),
                "acessibilidade_pcd": _to_bool(row.get("IN_ACESSIBILIDADE_INEXISTENTE"), inverter=True),
            })

            for etapa, col_tot, col_int in ETAPAS_MAP:
                tot = _to_int(row.get(col_tot))
                integral = _to_int(row.get(col_int))
                if tot > 0:
                    matriculas_docs.append({
                        "escola_codigo_inep": cod_inep,
                        "ano": ano,
                        "etapa": etapa,
                        "uf": uf.upper(),
                        "municipio": municipio,
                        "codigo_municipio": cod_mun,
                        "dependencia_administrativa": dep,
                        "localizacao": loc,
                        "total_matriculas": tot,
                        "matriculas_tempo_integral": min(integral, tot),
                    })

    return list(escolas_dict.values()), infra_docs, matriculas_docs


if __name__ == "__main__":
    escolas, infra, mats = processar_zips("CE")
    print(f"Concluído -> Escolas: {len(escolas)} | Infraestrutura: {len(infra)} | Matrículas: {len(mats)}")