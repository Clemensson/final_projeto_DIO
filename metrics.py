"""Etapa 2: métricas.

Uma função por pergunta de negócio. O painel e o chat chamam estas mesmas
funções, por isso os números batem.

Cada linha do dataset é um item de um pedido; um pedido pode ter vários itens.
Por isso "pedidos" conta id_pedido distintos.

O dataset Superstore não tem status de pedido (não há cancelados), então todos
os pedidos contam como concluídos e a "taxa de cancelamento" do desafio foi
trocada pela "margem de lucro".
"""

from __future__ import annotations

from typing import Optional

import pandas as pd

TODOS = ("todas", "todos", "all", "")


# ---------- filtros ----------

def filtrar(df: pd.DataFrame, categoria: Optional[str] = None, regiao: Optional[str] = None,
            data_inicio: Optional[str] = None, data_fim: Optional[str] = None) -> pd.DataFrame:
    """Filtra por categoria, região e período (datas 'AAAA-MM-DD', inclusivas)."""
    out = df
    if categoria and categoria.lower() not in TODOS:
        out = out[out["categoria"].str.lower() == categoria.lower()]
    if regiao and regiao.lower() not in TODOS:
        out = out[out["regiao"].str.lower() == regiao.lower()]
    if data_inicio:
        out = out[out["data_pedido"] >= pd.Timestamp(data_inicio)]
    if data_fim:
        out = out[out["data_pedido"] <= pd.Timestamp(data_fim)]
    return out


def categorias(df: pd.DataFrame) -> list[str]:
    return sorted(df["categoria"].unique().tolist())


def regioes(df: pd.DataFrame) -> list[str]:
    return sorted(df["regiao"].unique().tolist())


# ---------- métricas pedidas no desafio ----------

def receita_total(df: pd.DataFrame) -> float:
    return round(float(df["receita"].sum()), 2)


def total_pedidos(df: pd.DataFrame) -> int:
    return int(df["id_pedido"].nunique())


def ticket_medio(df: pd.DataFrame) -> float:
    pedidos = total_pedidos(df)
    return round(receita_total(df) / pedidos, 2) if pedidos else 0.0


def clientes_unicos(df: pd.DataFrame) -> int:
    return int(df["id_cliente"].nunique())


def lucro_total(df: pd.DataFrame) -> float:
    return round(float(df["lucro"].sum()), 2)


def margem_lucro(df: pd.DataFrame) -> float:
    """Lucro / receita, em % (substitui a taxa de cancelamento, que não existe nesta base)."""
    receita = receita_total(df)
    return round(100 * lucro_total(df) / receita, 2) if receita else 0.0


def receita_por_mes(df: pd.DataFrame) -> pd.DataFrame:
    mensal = (df.groupby(df["data_pedido"].dt.to_period("M"))["receita"]
              .sum().round(2).reset_index())
    mensal.columns = ["mes", "receita"]
    mensal["mes"] = mensal["mes"].astype(str)
    return mensal


def receita_por_ano(df: pd.DataFrame) -> pd.DataFrame:
    anual = (df.groupby(df["data_pedido"].dt.year)
             .agg(receita=("receita", "sum"), lucro=("lucro", "sum"), pedidos=("id_pedido", "nunique"))
             .round(2).reset_index().rename(columns={"data_pedido": "ano"}))
    return anual


# ---------- melhorias ----------

def receita_media_por_cliente(df: pd.DataFrame) -> float:
    """Métrica nova: receita total / clientes únicos."""
    clientes = clientes_unicos(df)
    return round(receita_total(df) / clientes, 2) if clientes else 0.0


def top_cidades(df: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    """Gráfico novo: as n cidades com maior receita."""
    top = (df.groupby(["cidade", "estado"])["receita"].sum().round(2)
           .sort_values(ascending=False).head(n).reset_index())
    return top


def top_clientes(df: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    top = (df.groupby("cliente").agg(receita=("receita", "sum"), pedidos=("id_pedido", "nunique"))
           .round(2).sort_values("receita", ascending=False).head(n).reset_index())
    return top


def ranking_subcategorias(df: pd.DataFrame, n: int = 5, por: str = "receita", ordem: str = "maiores") -> pd.DataFrame:
    """Subcategorias por receita ou lucro; ordem='menores' mostra as que dão prejuízo."""
    por = por if por in ("receita", "lucro") else "receita"
    serie = df.groupby("subcategoria")[por].sum().round(2)
    serie = serie.sort_values(ascending=(ordem == "menores")).head(n)
    return serie.reset_index()


def receita_por_segmento(df: pd.DataFrame) -> pd.DataFrame:
    return (df.groupby("segmento").agg(receita=("receita", "sum"), lucro=("lucro", "sum"),
                                       clientes=("id_cliente", "nunique"))
            .round(2).sort_values("receita", ascending=False).reset_index())


def desconto_medio(df: pd.DataFrame) -> float:
    """Desconto médio por item, em %."""
    return round(100 * float(df["desconto"].mean()), 2) if len(df) else 0.0


def tempo_medio_envio(df: pd.DataFrame) -> float:
    return round(float(df["dias_envio"].mean()), 1) if len(df) else 0.0


def resumo(df: pd.DataFrame) -> dict:
    """Todas as métricas principais de uma vez (cards do painel e chat)."""
    return {
        "receita_total": receita_total(df),
        "total_pedidos": total_pedidos(df),
        "ticket_medio": ticket_medio(df),
        "clientes_unicos": clientes_unicos(df),
        "lucro_total": lucro_total(df),
        "margem_lucro_pct": margem_lucro(df),
        "receita_media_por_cliente": receita_media_por_cliente(df),
        "desconto_medio_pct": desconto_medio(df),
        "tempo_medio_envio_dias": tempo_medio_envio(df),
    }


def moeda(valor: float) -> str:
    """Formata no padrão brasileiro: 1234.5 -> 'US$ 1.234,50' (valores do dataset em dólar)."""
    return "US$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
