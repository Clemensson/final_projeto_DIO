"""Etapa 4: conversa com o modelo via OpenRouter, usando chamada de ferramentas.

Regra do projeto: o Python calcula, a IA só explica.
"""

from __future__ import annotations

import os

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

from src.tools import TOOLS, executar

load_dotenv()

SYSTEM_PROMPT = """Você é o Data Pilot, um analista de vendas.
Responda sempre em português do Brasil, de forma curta e clara.
Para qualquer número, chame uma das ferramentas disponíveis e use SOMENTE os valores
que ela devolver. Nunca invente, estime ou recalcule números.
Os valores estão em dólar: escreva como US$ 1.234,56. Percentuais com vírgula (ex.: 12,5%).
Se a pergunta não puder ser respondida pelas ferramentas (por exemplo, sobre
cancelamentos, que não existem nesta base), diga isso com honestidade.
Os dados são pedidos de uma loja de varejo nos Estados Unidos (móveis, material de
escritório e tecnologia), de janeiro de 2014 a dezembro de 2017."""

MAX_RODADAS = 4


def cliente() -> OpenAI:
    chave = os.getenv("OPENROUTER_API_KEY")
    if not chave:
        raise RuntimeError("OPENROUTER_API_KEY não encontrada. Copie .env.example para .env e preencha a chave.")
    return OpenAI(base_url="https://openrouter.ai/api/v1", api_key=chave)


def modelo() -> str:
    return os.getenv("OPENROUTER_MODEL", "openrouter/free")


def responder(df: pd.DataFrame, historico: list[dict]) -> tuple[str, list[dict]]:
    """Recebe o histórico (role/content) e devolve (resposta, chamadas de ferramenta feitas)."""
    api = cliente()
    mensagens = [{"role": "system", "content": SYSTEM_PROMPT}, *historico]
    chamadas: list[dict] = []

    for _ in range(MAX_RODADAS):
        resp = api.chat.completions.create(model=modelo(), messages=mensagens,
                                           tools=TOOLS, tool_choice="auto")
        msg = resp.choices[0].message
        if not msg.tool_calls:
            return (msg.content or "").strip(), chamadas

        mensagens.append({
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [{"id": tc.id, "type": "function",
                            "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                           for tc in msg.tool_calls],
        })
        for tc in msg.tool_calls:
            resultado = executar(df, tc.function.name, tc.function.arguments)
            chamadas.append({"ferramenta": tc.function.name, "argumentos": tc.function.arguments,
                             "resultado": resultado})
            mensagens.append({"role": "tool", "tool_call_id": tc.id, "content": resultado})

    return "Não consegui concluir a resposta. Tente reformular a pergunta.", chamadas
