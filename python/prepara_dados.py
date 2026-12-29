"""
Prepara os dados de crimes violentos letais intencionais (CVLI) de MS para o Power BI.

Junta as duas publicações da SEJUSP, cria a categoria principal de cada
ocorrência, confere a qualidade e grava as tabelas do modelo em data/processed:

    fato_cvli.csv       uma linha por ocorrência
    dim_municipio.csv   municípios com a população estimada pelo IBGE

Uso (na pasta crimes-ms):
    python python/prepara_dados.py
"""

from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
RAW = RAIZ / "data" / "raw"
SAIDA = RAIZ / "data" / "processed"

# A SEJUSP publica uma janela de anos: a versão nova já não traz 2015.
# A versão antiga completa o que ficou fora da janela.
ARQUIVO_ANTIGO = "cvli_2025-12.csv"
ARQUIVO_NOVO = "cvli_2026-09.csv"
ARQUIVO_POPULACAO = "POP2025_20260113.xls"

# Uma ocorrência pode ter vários crimes. A categoria principal segue esta
# ordem: a primeira que aparecer no FATO AGRUPADO vence.
CATEGORIAS = [
    ("FEMINICIDIO", "Feminicídio"),
    ("ROUBO", "Roubo seguido de morte"),
    ("HOMICIDIO DOLOSO", "Homicídio doloso"),
    ("LESAO CORPORAL", "Lesão corporal seguida de morte"),
]


class FalhaQualidade(Exception):
    pass


def ler_cvli(nome):
    df = pd.read_csv(RAW / nome, dtype=str, encoding="utf-8")
    df["data"] = pd.to_datetime(df["DATA DO FATO"], format="%d/%m/%Y")
    if df["Nº/ANO"].duplicated().any():
        raise FalhaQualidade(f"{nome}: Nº/ANO repetido")
    print(f"{nome}: {len(df)} ocorrências, de {df['data'].min():%d/%m/%Y} a {df['data'].max():%d/%m/%Y}")
    return df


def juntar_publicacoes(antigo, novo):
    # Fica a versão nova de cada ocorrência. Da antiga, entram só as que
    # ficaram fora da janela da nova (anteriores à primeira data dela).
    inicio_novo = novo["data"].min()
    so_antigo = antigo[~antigo["Nº/ANO"].isin(novo["Nº/ANO"])]
    fora_da_janela = so_antigo[so_antigo["data"] < inicio_novo]
    retiradas = so_antigo[so_antigo["data"] >= inicio_novo]

    print(f"  vindas da publicação antiga (antes de {inicio_novo:%d/%m/%Y}): {len(fora_da_janela)}")
    print(f"  retiradas pela SEJUSP na publicação nova (não entram): {len(retiradas)}")

    novo = novo.assign(publicacao=ARQUIVO_NOVO)
    fora_da_janela = fora_da_janela.assign(publicacao=ARQUIVO_ANTIGO)
    return pd.concat([novo, fora_da_janela], ignore_index=True)


def categoria_principal(fato_agrupado):
    for termo, categoria in CATEGORIAS:
        if termo in fato_agrupado:
            return categoria
    return "Outros"


def periodo(hora):
    if hora < 6:
        return "Madrugada"
    if hora < 12:
        return "Manhã"
    if hora < 18:
        return "Tarde"
    return "Noite"


def tratar(df):
    df["hora"] = pd.to_datetime(df["HORA DO FATO"], format="%H:%M:%S").dt.time
    horas = pd.to_datetime(df["HORA DO FATO"], format="%H:%M:%S").dt.hour
    # 00:00:00 costuma ser hora não informada: fica marcada e fora do período.
    df["hora_informada"] = df["HORA DO FATO"] != "00:00:00"
    df["periodo"] = horas.map(periodo).where(df["hora_informada"], "Não informado")

    df["categoria"] = df["FATO AGRUPADO"].fillna("").map(categoria_principal)
    df["bairro"] = df["BAIRRO"].fillna("Não informado").str.strip()
    df["cod_ibge"] = df["CÓDIGO IBGE"].astype(int)

    # Checagens: param o script se algo estiver errado.
    if df["Nº/ANO"].duplicated().any():
        raise FalhaQualidade("ocorrência repetida depois de juntar as publicações")
    if (df["UF"] != "MS").any():
        raise FalhaQualidade("ocorrência fora de MS")
    if df.groupby("cod_ibge")["MUNICÍPIO"].nunique().max() > 1:
        raise FalhaQualidade("um código IBGE com mais de um nome de município")

    print(f"  horas 00:00:00 (marcadas como não informadas): {(~df['hora_informada']).sum()}")
    print(f"  sem bairro: {(df['bairro'] == 'Não informado').sum()}")
    print("  por categoria:", df["categoria"].value_counts().to_dict())
    return df


def montar_fato(df):
    return pd.DataFrame({
        "id_ocorrencia": df["Nº/ANO"],
        "data": df["data"].dt.strftime("%Y-%m-%d"),
        "hora": df["HORA DO FATO"],
        "hora_informada": df["hora_informada"],
        "periodo": df["periodo"],
        "cod_ibge": df["cod_ibge"],
        "bairro": df["bairro"],
        "categoria": df["categoria"],
        "fato": df["FATO"],
        "publicacao": df["publicacao"],
    }).sort_values("data")


def montar_municipios(df):
    municipios = (df[["cod_ibge", "MUNICÍPIO"]].drop_duplicates()
                  .rename(columns={"MUNICÍPIO": "municipio"}))
    arquivo = RAW / ARQUIVO_POPULACAO
    if not arquivo.exists():
        print(f"  aviso: {ARQUIVO_POPULACAO} não encontrado; dim_municipio sai sem população")
        return municipios.sort_values("municipio")

    pop = ler_populacao(arquivo)
    municipios = municipios.merge(pop, on="cod_ibge", how="left")
    sem_pop = municipios[municipios["populacao_2025"].isna()]
    if len(sem_pop):
        raise FalhaQualidade(f"municípios sem população: {sem_pop['municipio'].tolist()}")
    return municipios.sort_values("municipio")


def ler_populacao(arquivo):
    # Planilha "Municípios": título na 1ª linha, cabeçalho na 2ª, notas no fim.
    pop = pd.read_excel(arquivo, sheet_name="Municípios", header=1, dtype=str)
    pop = pop[pop["UF"] == "MS"]
    # Código IBGE de 7 dígitos = código da UF (2) + código do município (5).
    cod_ibge = (pop["COD. UF"] + pop["COD. MUNIC"]).astype(int)
    # Alguns valores trazem marcas de nota, como "12345(1)": ficam só os dígitos.
    populacao = pop["POPULAÇÃO ESTIMADA"].str.replace(r"\D", "", regex=True).astype(int)
    total = f"{populacao.sum():,}".replace(",", ".")
    print(f"  população de {len(pop)} municípios de MS (IBGE, 1º/07/2025): {total}")
    return pd.DataFrame({"cod_ibge": cod_ibge, "populacao_2025": populacao})


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    antigo = ler_cvli(ARQUIVO_ANTIGO)
    novo = ler_cvli(ARQUIVO_NOVO)
    df = tratar(juntar_publicacoes(antigo, novo))

    fato = montar_fato(df)
    municipios = montar_municipios(df)
    fato.to_csv(SAIDA / "fato_cvli.csv", index=False, encoding="utf-8")
    municipios.to_csv(SAIDA / "dim_municipio.csv", index=False, encoding="utf-8")
    print(f"\nOK: {len(fato)} ocorrências, {len(municipios)} municípios. Arquivos em {SAIDA}")


if __name__ == "__main__":
    try:
        main()
    except FalhaQualidade as erro:
        raise SystemExit(f"FALHA DE QUALIDADE: {erro}")
