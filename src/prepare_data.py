"""Etapa 1: preparação dos dados.

Lê data/raw/sales.csv (dataset Superstore: vendas de uma loja nos EUA, 2014-2017),
renomeia as colunas para português, converte datas, padroniza os textos,
remove duplicados e cria as colunas de receita, margem e dias de envio.
Salva data/processed/sales_clean.csv com ";" como separador e "," como decimal,
e lê do mesmo jeito.

Uso:
    python -m src.prepare_data
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "sales.csv"
CLEAN_PATH = ROOT / "data" / "processed" / "sales_clean.csv"

SEP = ";"
DECIMAL = ","

COLUNAS = {
    "Row ID": "id_linha", "Order ID": "id_pedido", "Order Date": "data_pedido",
    "Ship Date": "data_envio", "Ship Mode": "modo_envio", "Customer ID": "id_cliente",
    "Customer Name": "cliente", "Segment": "segmento", "Country": "pais", "City": "cidade",
    "State": "estado", "Postal Code": "cep", "Region": "regiao", "Product ID": "id_produto",
    "Category": "categoria", "Sub-Category": "subcategoria", "Product Name": "produto",
    "Sales": "vendas", "Quantity": "quantidade", "Discount": "desconto", "Profit": "lucro",
}

TRADUCOES = {
    "categoria": {"Furniture": "Móveis", "Office Supplies": "Material de escritório", "Technology": "Tecnologia"},
    "regiao": {"West": "Oeste", "East": "Leste", "Central": "Central", "South": "Sul"},
    "segmento": {"Consumer": "Consumidor", "Corporate": "Corporativo", "Home Office": "Home office"},
    "modo_envio": {"Standard Class": "Padrão", "Second Class": "Segunda classe",
                   "First Class": "Primeira classe", "Same Day": "Mesmo dia"},
    "subcategoria": {"Bookcases": "Estantes", "Chairs": "Cadeiras", "Labels": "Etiquetas", "Tables": "Mesas",
                     "Storage": "Armazenamento", "Furnishings": "Decoração", "Art": "Material de arte",
                     "Phones": "Telefones", "Binders": "Fichários", "Appliances": "Eletrodomésticos",
                     "Paper": "Papel", "Accessories": "Acessórios", "Envelopes": "Envelopes",
                     "Fasteners": "Fixadores", "Supplies": "Suprimentos", "Machines": "Máquinas",
                     "Copiers": "Copiadoras"},
}


def ler_bruto(path: Path = RAW_PATH) -> pd.DataFrame:
    """O CSV original vem em latin-1; tenta UTF-8 primeiro para aceitar versões regravadas."""
    try:
        return pd.read_csv(path, encoding="utf-8")
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="latin-1")


def preparar(raw_path: Path = RAW_PATH) -> pd.DataFrame:
    df = ler_bruto(raw_path)
    df.columns = df.columns.str.strip()
    df = df.rename(columns=COLUNAS)

    # textos: tira espaços extras e traduz os valores categóricos
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype(str).str.strip()
    for col, mapa in TRADUCOES.items():
        df[col] = df[col].replace(mapa)

    # datas no formato DD-MM-AAAA
    df["data_pedido"] = pd.to_datetime(df["data_pedido"], format="%d-%m-%Y", errors="coerce")
    df["data_envio"] = pd.to_datetime(df["data_envio"], format="%d-%m-%Y", errors="coerce")

    # duplicados: a mesma linha de pedido repetida (ignorando o número sequencial da linha)
    df = df.drop_duplicates(subset=[c for c in df.columns if c != "id_linha"])
    df = df.dropna(subset=["data_pedido", "vendas"])

    # colunas calculadas
    df["receita"] = df["vendas"].round(2)                      # "Sales" já é o valor líquido, após desconto
    df["lucro"] = df["lucro"].round(2)
    df["dias_envio"] = (df["data_envio"] - df["data_pedido"]).dt.days

    df = df.drop(columns=["vendas", "pais"])                    # país é sempre "United States"
    return df.sort_values(["data_pedido", "id_linha"]).reset_index(drop=True)


def salvar(df: pd.DataFrame, path: Path = CLEAN_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, sep=SEP, decimal=DECIMAL, index=False, date_format="%Y-%m-%d", encoding="utf-8")


def carregar(path: Path = CLEAN_PATH) -> pd.DataFrame:
    """Lê o arquivo limpo do mesmo jeito que foi salvo."""
    return pd.read_csv(path, sep=SEP, decimal=DECIMAL, parse_dates=["data_pedido", "data_envio"],
                       dtype={"cep": str})


if __name__ == "__main__":
    bruto = ler_bruto()
    limpo = preparar()
    salvar(limpo)
    print(f"Linhas brutas: {len(bruto)} | após limpeza: {len(limpo)} | pedidos: {limpo['id_pedido'].nunique()}")
    print(f"Período: {limpo['data_pedido'].min():%d/%m/%Y} a {limpo['data_pedido'].max():%d/%m/%Y}")
    print(f"Arquivo limpo salvo em {CLEAN_PATH}")
