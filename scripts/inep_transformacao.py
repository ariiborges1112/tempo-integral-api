import io
import zipfile
from pathlib import Path
import pandas as pd

PASTA_DADOS = Path(__file__).resolve().parent.parent / "dados"

ETAPAS_MAP = [
    ("Educação Infantil", "QT_MAT_INF", "QT_MAT_INF_INT"),
    ("Ensino Fundamental - Anos Iniciais", "QT_MAT_FUND_AI", "QT_MAT_FUND_AI_INT"),
    ("Ensino Fundamental - Anos Finais", "QT_MAT_FUND_AF", "QT_MAT_FUND_AF_INT"),
    ("Ensino Médio", "QT_MAT_MED", "QT_MAT_MED_INT"),
]

DEPENDENCIA_MAP = {1: "Federal", 2: "Estadual", 3: "Municipal", 4: "Privada"}
LOCALIZACAO_MAP = {1: "Urbana", 2: "Rural"}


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
    escolas_dict: dict[str, dict] = {}
    infra_dict: dict[str, dict] = {}
    matriculas_docs: list[dict] = []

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
            dep = DEPENDENCIA_MAP.get(_to_int(row.get("TP_DEPENDENCIA")), "Municipal")
            loc = LOCALIZACAO_MAP.get(_to_int(row.get("TP_LOCALIZACAO")), "Urbana")

            etapas_escola = set(escolas_dict.get(cod_inep, {}).get("etapas_oferecidas", []))

            for etapa, col_tot, col_int in ETAPAS_MAP:
                tot = _to_int(row.get(col_tot))
                integral = min(_to_int(row.get(col_int)), tot)
                if tot > 0:
                    etapas_escola.add(etapa)
                    percentual = round(integral / tot * 100, 2)
                    matriculas_docs.append({
                        "escola_codigo_inep": cod_inep,
                        "ano": ano,
                        "etapa": etapa,
                        "uf": uf.upper(),
                        "codigo_municipio": cod_mun,
                        "municipio": municipio,
                        "dependencia_administrativa": dep,
                        "total_matriculas": tot,
                        "matriculas_tempo_integral": integral,
                        "percentual_tempo_integral": percentual,
                    })

            escolas_dict[cod_inep] = {
                "codigo_inep": cod_inep,
                "nome": str(row.get("NO_ENTIDADE", "")).strip(),
                "uf": uf.upper(),
                "codigo_municipio": cod_mun,
                "municipio": municipio,
                "dependencia_administrativa": dep,
                "localizacao": loc,
                "situacao_funcionamento": "Em atividade",
                "etapas_oferecidas": sorted(etapas_escola),
                "programa_ids": [],
            }

            if cod_inep not in infra_dict or ano >= infra_dict[cod_inep]["ano_referencia"]:
                infra_dict[cod_inep] = {
                    "escola_codigo_inep": cod_inep,
                    "ano_referencia": ano,
                    "possui_biblioteca": _to_bool(row.get("IN_BIBLIOTECA")),
                    "possui_laboratorio_informatica": _to_bool(row.get("IN_LABORATORIO_INFORMATICA")),
                    "possui_laboratorio_ciencias": _to_bool(row.get("IN_LABORATORIO_CIENCIAS")),
                    "possui_quadra_esportes": _to_bool(row.get("IN_QUADRA_ESPORTES")),
                    "possui_refeitorio": _to_bool(row.get("IN_REFEITORIO")),
                    "possui_cozinha": _to_bool(row.get("IN_COZINHA")),
                    "possui_internet": _to_bool(row.get("IN_INTERNET")),
                    "possui_acessibilidade": _to_bool(row.get("IN_ACESSIBILIDADE_INEXISTENTE"), inverter=True),
                }

    return list(escolas_dict.values()), list(infra_dict.values()), matriculas_docs


if __name__ == "__main__":
    escolas, infra, mats = processar_zips("CE")
    print(f"Concluído -> Escolas: {len(escolas)} | Infraestrutura: {len(infra)} | Matrículas: {len(mats)}")