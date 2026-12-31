"""Etapa 5: ferramentas que o modelo pode chamar.

Cada ferramenta tem nome, descrição e parâmetros (formato de function calling
da API compatível com OpenAI, usada pelo OpenRouter). O modelo escolhe a
ferramenta pelo nome; o Python executa e devolve o número calculado.
"""

from __future__ import annotations

import json
from typing import Any, Callable

import pandas as pd

from src import metrics as m

_CATEGORIA = {
    "type": "string",
    "enum": ["Móveis", "Material de escritório", "Tecnologia"],
    "description": "Categoria de produto para filtrar. Omita para todas.",
}
_REGIAO = {
    "type": "string",
    "enum": ["Central", "Leste", "Oeste", "Sul"],
    "description": "Região dos EUA para filtrar. Omita para todas.",
}
_FILTROS = {"categoria": _CATEGORIA, "regiao": _REGIAO}
_N = {"type": "integer", "description": "Quantos itens mostrar no ranking. Padrão 5."}
_DATA_INICIO = {"type": "string", "description": "Data inicial do período, formato AAAA-MM-DD (inclusiva)."}
_DATA_FIM = {"type": "string", "description": "Data final do período, formato AAAA-MM-DD (inclusiva)."}


def _tool(nome: str, descricao: str, propriedades: dict | None = None, obrigatorios: list | None = None) -> dict:
    return {
        "type": "function",
        "function": {
            "name": nome,
            "description": descricao,
            "parameters": {"type": "object", "properties": propriedades or {}, "required": obrigatorios or []},
        },
    }


TOOLS: list[dict] = [
    _tool("resumo_vendas", "Visão geral com todas as métricas principais de uma vez (receita, pedidos, ticket, "
          "clientes, lucro, margem, desconto, envio). Use para perguntas gerais como 'como estão as vendas?'.",
          _FILTROS),
    _tool("receita_total", "Receita total (faturamento, quanto foi vendido em US$).", _FILTROS),
    _tool("total_pedidos", "Quantidade de pedidos (número de vendas).", _FILTROS),
    _tool("ticket_medio", "Ticket médio: receita dividida pelo número de pedidos (valor médio por pedido).", _FILTROS),
    _tool("clientes_unicos", "Número de clientes diferentes que compraram.", _FILTROS),
    _tool("lucro_e_margem", "Lucro total em US$ e margem de lucro em % (lucro dividido pela receita).", _FILTROS),
    _tool("receita_por_ano", "Receita, lucro e pedidos de cada ano (evolução, crescimento, melhor ano).", _FILTROS),
    _tool("receita_por_mes", "Receita de cada mês (evolução mensal, sazonalidade, melhor e pior mês).", _FILTROS),
    _tool("receita_media_por_cliente", "Receita média por cliente: quanto, em média, cada cliente gastou no total.",
          _FILTROS),
    _tool("top_cidades", "Ranking das cidades que mais vendem (maior receita).", {"n": _N, **_FILTROS}),
    _tool("top_clientes", "Ranking dos clientes que mais compraram (maior receita).", {"n": _N, **_FILTROS}),
    _tool("ranking_subcategorias",
          "Ranking das subcategorias de produto (cadeiras, telefones, mesas...) por receita ou lucro. "
          "Use ordem='menores' com por='lucro' para achar as que dão prejuízo.",
          {"n": _N, "por": {"type": "string", "enum": ["receita", "lucro"]},
           "ordem": {"type": "string", "enum": ["maiores", "menores"]}, **_FILTROS}),
    _tool("receita_por_segmento", "Receita, lucro e clientes por segmento (Consumidor, Corporativo, Home office).",
          _FILTROS),
    _tool("desconto_e_envio", "Desconto médio concedido (%) e tempo médio de envio em dias.", _FILTROS),
    _tool("receita_por_periodo",
          "Receita, pedidos, ticket médio, clientes e lucro entre duas datas. Use quando a pergunta citar "
          "um período, um ano específico, um mês, um trimestre ou datas. Os dados vão de 2014 a 2017.",
          {"data_inicio": _DATA_INICIO, "data_fim": _DATA_FIM, **_FILTROS}, ["data_inicio", "data_fim"]),
]


def _executores(df: pd.DataFrame) -> dict[str, Callable[..., Any]]:
    def f(categoria=None, regiao=None, **_):
        return m.filtrar(df, categoria, regiao)

    def numero(func):
        return lambda categoria=None, regiao=None, **_: func(f(categoria, regiao))

    def tabela(func):
        return lambda categoria=None, regiao=None, **_: func(f(categoria, regiao)).to_dict(orient="records")

    def ranking(func):
        return lambda n=5, categoria=None, regiao=None, **_: \
            func(f(categoria, regiao), int(n)).to_dict(orient="records")

    def por_periodo(data_inicio, data_fim, categoria=None, regiao=None, **_):
        r = m.filtrar(df, categoria, regiao, data_inicio, data_fim)
        return {"data_inicio": data_inicio, "data_fim": data_fim, "receita": m.receita_total(r),
                "pedidos": m.total_pedidos(r), "ticket_medio": m.ticket_medio(r),
                "clientes_unicos": m.clientes_unicos(r), "lucro": m.lucro_total(r)}

    return {
        "resumo_vendas": numero(m.resumo),
        "receita_total": numero(m.receita_total),
        "total_pedidos": numero(m.total_pedidos),
        "ticket_medio": numero(m.ticket_medio),
        "clientes_unicos": numero(m.clientes_unicos),
        "lucro_e_margem": lambda categoria=None, regiao=None, **_: {
            "lucro_total": m.lucro_total(f(categoria, regiao)),
            "margem_lucro_pct": m.margem_lucro(f(categoria, regiao))},
        "receita_por_ano": tabela(m.receita_por_ano),
        "receita_por_mes": tabela(m.receita_por_mes),
        "receita_media_por_cliente": numero(m.receita_media_por_cliente),
        "top_cidades": ranking(m.top_cidades),
        "top_clientes": ranking(m.top_clientes),
        "ranking_subcategorias": lambda n=5, por="receita", ordem="maiores", categoria=None, regiao=None, **_:
            m.ranking_subcategorias(f(categoria, regiao), int(n), por, ordem).to_dict(orient="records"),
        "receita_por_segmento": tabela(m.receita_por_segmento),
        "desconto_e_envio": lambda categoria=None, regiao=None, **_: {
            "desconto_medio_pct": m.desconto_medio(f(categoria, regiao)),
            "tempo_medio_envio_dias": m.tempo_medio_envio(f(categoria, regiao))},
        "receita_por_periodo": por_periodo,
    }


def executar(df: pd.DataFrame, nome: str, argumentos: str | dict | None) -> str:
    """Executa a ferramenta pedida pelo modelo e devolve o resultado em JSON."""
    funcoes = _executores(df)
    if nome not in funcoes:
        return json.dumps({"erro": f"ferramenta desconhecida: {nome}"}, ensure_ascii=False)
    try:
        if isinstance(argumentos, str):
            argumentos = json.loads(argumentos or "{}")
        resultado = funcoes[nome](**(argumentos or {}))
    except Exception as exc:  # devolve o erro ao modelo em vez de quebrar o app
        return json.dumps({"erro": str(exc)}, ensure_ascii=False)
    return json.dumps({"ferramenta": nome, "argumentos": argumentos, "resultado": resultado},
                      ensure_ascii=False, default=str)
