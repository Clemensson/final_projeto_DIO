# Data Pilot: análise de vendas com um agente de IA

Painel de vendas em Python que também conversa: você pergunta em português e um modelo de linguagem responde usando as métricas que o código calculou.

> **Regra do projeto:** o Python calcula, a IA só explica. O modelo nunca faz contas; ele escolhe qual função chamar e redige a resposta com o número que a função devolveu. Por isso dá para usar um modelo gratuito sem que ele invente valores.

Projeto final da trilha **Santander – Dados com Python e IA** (DIO).

## O que o app faz

O app tem dois menus na barra lateral:

1. **Painel**: oito cards (receita total, pedidos, ticket médio, clientes únicos, lucro total, margem de lucro, receita média por cliente e tempo médio de envio). Mostra também um gráfico de receita por mês ou por ano, o top 5 cidades por receita e o lucro por subcategoria, com as que dão prejuízo em vermelho. Tudo é filtrável por categoria e por região.
2. **Conversar com os dados**: um chat no qual o modelo, via OpenRouter, decide sozinho qual ferramenta chamar para responder. As ferramentas usadas aparecem num painel expansível abaixo de cada resposta, para conferir de onde saiu o número.

## De onde vêm os dados

`data/raw/sales.csv` é a base **Superstore Sales**, um dataset público muito usado para estudo. São vendas de uma loja de varejo nos Estados Unidos (móveis, material de escritório e tecnologia), de janeiro de 2014 a dezembro de 2017: 9.994 linhas, 5.009 pedidos e 793 clientes, com valores em dólar.

Cada linha é **um item de um pedido**, e um pedido pode ter vários itens. As colunas são:

`Row ID`, `Order ID`, `Order Date`, `Ship Date`, `Ship Mode`, `Customer ID`, `Customer Name`, `Segment`, `Country`, `City`, `State`, `Postal Code`, `Region`, `Product ID`, `Category`, `Sub-Category`, `Product Name`, `Sales`, `Quantity`, `Discount`, `Profit`.

### Adaptação ao desafio

O enunciado do desafio fala em status de pedido, mas esta base não tem essa coluna:

| Pedido no desafio | Neste projeto | Motivo |
|---|---|---|
| Padronizar o status | Padronizar e traduzir **categoria, subcategoria, região, segmento e modo de envio** | Não há coluna de status |
| Métricas sobre pedidos concluídos | Todos os pedidos contam | Não há pedidos cancelados ou pendentes |
| Taxa de cancelamento | **Margem de lucro** | A base traz o lucro de cada item |

## Estrutura

```
data-pilot/
├── app.py                  # app Streamlit (painel + chat)
├── src/
│   ├── prepare_data.py     # etapa 1: limpeza e arquivo limpo
│   ├── metrics.py          # etapa 2: uma função por métrica
│   ├── llm.py              # etapa 4: conversa com o OpenRouter
│   └── tools.py            # etapa 5: ferramentas descritas para o modelo
├── data/
│   ├── raw/sales.csv
│   └── processed/sales_clean.csv
├── requirements.txt
└── .env.example
```

## Como instalar e rodar

```bash
git clone https://github.com/<seu-usuario>/data-pilot.git
cd data-pilot
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Configure a chave do OpenRouter. Crie uma conta grátis em https://openrouter.ai e gere uma chave em https://openrouter.ai/keys. Depois:

```bash
cp .env.example .env               # Windows: copy .env.example .env
# edite o .env e troque "sua-chave-aqui" pela sua chave
```

(Opcional) Refaça a limpeza dos dados:

```bash
python -m src.prepare_data
```

Rode o app com o Streamlit (não com `python app.py`):

```bash
streamlit run app.py
```

O painel funciona sem chave. Só o menu de conversa precisa do `.env`.

## Etapas

1. **Preparação** (`src/prepare_data.py`): o pandas lê o CSV. O arquivo original vem em latin-1, então o código tenta UTF-8 e cai para latin-1 se for preciso. Depois renomeia as colunas para português, converte as datas (formato `DD-MM-AAAA`), tira espaços dos textos, traduz os valores categóricos e remove duplicados: há uma linha repetida, que difere só no `Row ID`. Por fim cria `receita` (a coluna `Sales`, já com desconto) e `dias_envio`. O arquivo limpo é salvo com `;` como separador e `,` como decimal, e lido do mesmo jeito.
2. **Métricas** (`src/metrics.py`): uma função por pergunta de negócio. Elas aceitam filtro por categoria, região e período. "Pedidos" conta `id_pedido` distintos, e não linhas.
3. **Painel** (`app.py`): cards e filtros no Streamlit, gráficos no Plotly.
4. **Chat** (`src/llm.py`): cliente `openai` apontado para `https://openrouter.ai/api/v1`, usando o modelo `openrouter/free`.
5. **Ferramentas** (`src/tools.py`): em vez de colar os dados no prompt, cada função vira uma ferramenta com nome, descrição e parâmetros. O modelo pede uma ferramenta pelo nome, o Python executa e devolve o resultado em JSON, e o modelo redige a resposta.

## Ferramentas que o modelo pode chamar

Todas aceitam os filtros opcionais `categoria` (`Móveis`, `Material de escritório`, `Tecnologia`) e `regiao` (`Central`, `Leste`, `Oeste`, `Sul`).

| Ferramenta | O que responde | Parâmetros extras |
|---|---|---|
| `resumo_vendas` | todas as métricas principais de uma vez | — |
| `receita_total` | faturamento | — |
| `total_pedidos` | número de pedidos | — |
| `ticket_medio` | receita ÷ pedidos | — |
| `clientes_unicos` | clientes diferentes | — |
| `lucro_e_margem` ⭐ | lucro total e margem % | — |
| `receita_por_ano` | receita, lucro e pedidos de cada ano | — |
| `receita_por_mes` | receita de cada mês | — |
| `receita_media_por_cliente` ⭐ | receita ÷ clientes | — |
| `top_cidades` ⭐ | cidades que mais vendem | `n` |
| `top_clientes` ⭐ | clientes que mais compraram | `n` |
| `ranking_subcategorias` ⭐ | subcategorias por receita ou lucro, incluindo as com prejuízo | `n`, `por` (`receita`/`lucro`), `ordem` (`maiores`/`menores`) |
| `receita_por_segmento` ⭐ | Consumidor x Corporativo x Home office | — |
| `desconto_e_envio` ⭐ | desconto médio e tempo médio de envio | — |
| `receita_por_periodo` ⭐ | receita, pedidos, ticket, clientes e lucro entre duas datas | `data_inicio`, `data_fim` (obrigatórios) |

## Melhorias escolhidas (⭐)

Fiz as quatro sugeridas:

- **Métrica nova:** receita média por cliente, além de lucro, margem, desconto médio e tempo de envio.
- **Gráfico novo:** top 5 cidades por receita, lucro por subcategoria (com prejuízo em destaque) e alternância entre receita mensal e anual.
- **Intenção nova com parâmetro:** `receita_por_periodo` (intervalo de datas), mais os rankings com `n`, `por` e `ordem`. Todas as ferramentas aceitam ainda filtro por categoria e região.
- **Portfólio:** este README.

## Valores de referência

Base completa, sem filtros. São os mesmos números no painel e no chat:

| Métrica | Valor |
|---|---|
| Receita total | US$ 2.296.919,28 |
| Pedidos | 5.009 |
| Ticket médio | US$ 458,56 |
| Clientes únicos | 793 |
| Lucro total | US$ 286.408,60 |
| Margem de lucro | 12,47% |
| Receita média por cliente | US$ 2.896,49 |
| Tempo médio de envio | 4,0 dias |

Alguns achados:

- A receita cresceu de US$ 483.966,10 em 2014 para US$ 733.215,05 em 2017.
- New York City é a cidade que mais vende (US$ 256.368,12).
- **Mesas** é a subcategoria com maior prejuízo (US$ −17.725,57).
- Móveis tem margem de só 2,49%.

## Exemplos de perguntas

- Qual foi a receita total?
- Qual o ticket médio de Tecnologia?
- Quais as 3 cidades que mais vendem na região Oeste?
- Quanto vendemos em 2016?
- Quais subcategorias dão prejuízo?
- Qual segmento de cliente compra mais?
- Quem são os 5 maiores clientes?

## Observações

- O modelo gratuito (`openrouter/free`) tem limite de uso e a velocidade varia, então às vezes uma resposta falha. Basta perguntar de novo.
- Se trocar o modelo no `.env`, confira no OpenRouter se ele suporta *tool calling*.
- O `.env` está no `.gitignore`; só o `.env.example` é versionado.
