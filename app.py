"""Data Pilot: painel de vendas que também conversa.

Rode com:
    streamlit run app.py
"""

import json

import plotly.express as px
import streamlit as st

from src import metrics as m
from src.prepare_data import CLEAN_PATH, carregar, preparar, salvar

st.set_page_config(page_title="Data Pilot", page_icon="📊", layout="wide")


@st.cache_data
def dados():
    if not CLEAN_PATH.exists():
        salvar(preparar())
    return carregar()


df = dados()

st.sidebar.title("📊 Data Pilot")
menu = st.sidebar.radio("Menu", ["Painel", "Conversar com os dados"])
st.sidebar.caption(f"{df['id_pedido'].nunique():,} pedidos · {df['data_pedido'].min():%m/%Y} a "
                   f"{df['data_pedido'].max():%m/%Y}".replace(",", "."))
st.sidebar.caption("Fonte: Superstore Sales. Valores em US$.")


def numero(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def pct(v: float) -> str:
    return f"{v:.2f}%".replace(".", ",")


def painel():
    st.title("Painel de vendas")
    f1, f2 = st.columns(2)
    categoria = f1.selectbox("Categoria", ["Todas", *m.categorias(df)])
    regiao = f2.selectbox("Região", ["Todas", *m.regioes(df)])
    recorte = m.filtrar(df, categoria, regiao)
    if recorte.empty:
        st.info("Nenhum pedido para esse filtro.")
        return
    r = m.resumo(recorte)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Receita total", m.moeda(r["receita_total"]))
    c2.metric("Pedidos", numero(r["total_pedidos"]))
    c3.metric("Ticket médio", m.moeda(r["ticket_medio"]))
    c4.metric("Clientes únicos", numero(r["clientes_unicos"]))
    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Lucro total", m.moeda(r["lucro_total"]))
    c6.metric("Margem de lucro", pct(r["margem_lucro_pct"]))
    c7.metric("Receita média por cliente", m.moeda(r["receita_media_por_cliente"]))
    c8.metric("Tempo médio de envio", f"{r['tempo_medio_envio_dias']:.1f} dias".replace(".", ","))

    visao = st.radio("Receita por", ["Mês", "Ano"], horizontal=True)
    if visao == "Mês":
        fig = px.line(m.receita_por_mes(recorte), x="mes", y="receita", markers=True, title="Receita por mês",
                      labels={"mes": "Mês", "receita": "Receita (US$)"})
    else:
        fig = px.bar(m.receita_por_ano(recorte), x="ano", y="receita", title="Receita por ano",
                     labels={"ano": "Ano", "receita": "Receita (US$)"})
    st.plotly_chart(fig, width="stretch")

    g1, g2 = st.columns(2)
    top = m.top_cidades(recorte, 5)
    g1.plotly_chart(px.bar(top.sort_values("receita"), x="receita", y="cidade", orientation="h",
                           title="Top 5 cidades por receita", labels={"receita": "Receita (US$)", "cidade": ""}),
                    width="stretch")
    sub = m.ranking_subcategorias(recorte, n=17, por="lucro")
    g2.plotly_chart(px.bar(sub.sort_values("lucro"), x="lucro", y="subcategoria", orientation="h",
                           color=sub.sort_values("lucro")["lucro"] > 0,
                           color_discrete_map={True: "#2a9d8f", False: "#e76f51"},
                           title="Lucro por subcategoria", labels={"lucro": "Lucro (US$)", "subcategoria": ""}
                           ).update_layout(showlegend=False),
                    width="stretch")


def conversa():
    from src.llm import responder

    st.title("Conversar com os dados")
    st.caption("Exemplos: Qual foi a receita total? · Qual o ticket médio de Tecnologia? · "
               "Quais as 3 cidades que mais vendem? · Quanto vendemos em 2016? · "
               "Quais subcategorias dão prejuízo?")

    if "historico" not in st.session_state:
        st.session_state.historico = []
    if st.sidebar.button("Limpar conversa"):
        st.session_state.historico = []

    for msg in st.session_state.historico:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    pergunta = st.chat_input("Pergunte sobre as vendas…")
    if not pergunta:
        return

    st.session_state.historico.append({"role": "user", "content": pergunta})
    with st.chat_message("user"):
        st.markdown(pergunta)

    with st.chat_message("assistant"):
        with st.spinner("Calculando…"):
            try:
                resposta, chamadas = responder(df, st.session_state.historico)
            except Exception as exc:
                resposta, chamadas = f"⚠️ Não foi possível falar com o modelo agora: {exc}", []
        st.markdown(resposta)
        if chamadas:
            with st.expander("Ferramentas usadas"):
                for c in chamadas:
                    st.code(json.dumps(json.loads(c["resultado"]), ensure_ascii=False, indent=2), language="json")
    st.session_state.historico.append({"role": "assistant", "content": resposta})


painel() if menu == "Painel" else conversa()
