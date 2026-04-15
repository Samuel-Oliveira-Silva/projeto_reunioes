"""
app.py - Fase 7: Dashboard Web Interativo com Streamlit.

Unifica todas as fases em um painel visual:
    Menu 1: Painel do Diretor (metricas + dados)
    Menu 2: Agente Autonomo (alertas visuais)
    Menu 3: TOTVS Copilot (chat com Groq)
"""

import os
import json
import subprocess
import sqlite3
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

# ---------------------------------------------------------------------------
# Configuracao
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database", "reunioes.db")

load_dotenv(os.path.join(BASE_DIR, ".env"))

st.set_page_config(
    page_title="Inteligencia Conversacional TOTVS",
    page_icon="📊",
    layout="wide",
)

VALORES_NULOS = (
    "", "vazio", "n/a", "none", "nao identificado",
    "false", "null", "nan", "nenhum", "nao", "indefinido",
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MODEL_NAME = "llama-3.3-70b-versatile"

# ---------------------------------------------------------------------------
# Banco de Dados
# ---------------------------------------------------------------------------

def carregar_dados():
    """Retorna DataFrame com JOIN entre reunioes e insights_reunioes."""
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("""
        SELECT
            r.id,
            r.cliente,
            r.transcricao,
            r.data_processamento,
            i.produtos,
            i.risco_churn,
            i.sinal_venda,
            i.persona,
            i.budget,
            i.sentimento
        FROM reunioes r
        INNER JOIN insights_reunioes i ON r.id = i.reuniao_id
        ORDER BY r.id
    """, conn)
    conn.close()
    return df


def eh_nulo(valor):
    """Retorna True se o valor for irrelevante para decisao."""
    if valor is None:
        return True
    return str(valor).strip().lower() in VALORES_NULOS


def montar_contexto(df):
    """Formata o DataFrame como string de contexto para o Copilot."""
    partes = []
    for _, row in df.iterrows():
        partes.append(
            f"Cliente: {row['cliente']} | ID: {row['id']}\n"
            f"  Produtos: {row['produtos']}\n"
            f"  Risco Churn: {row['risco_churn']}\n"
            f"  Sinal Venda: {row['sinal_venda']}\n"
            f"  Persona: {row['persona']}\n"
            f"  Budget: {row['budget']}\n"
            f"  Sentimento: {row['sentimento']}\n"
            f"  Transcricao: {row['transcricao']}\n"
        )
    return "\n".join(partes)


# ---------------------------------------------------------------------------
# Inicializacao da sessao
# ---------------------------------------------------------------------------
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# ---------------------------------------------------------------------------
# Layout Principal
# ---------------------------------------------------------------------------
st.title("📊 Inteligencia Conversacional TOTVS")
st.caption("Dashboard de Inteligencia Comercial baseado em analise de transcricoes de reunioes")
st.divider()

# Sidebar de navegacao
menu = st.sidebar.radio(
    "Navegacao",
    ["📊 Painel do Diretor", "🚨 Agente Autonomo", "🤖 TOTVS Copilot"],
)

# Botao de administracao na sidebar
st.sidebar.divider()
st.sidebar.markdown("### ⚙️ Administração")

# Seletor: Upload de arquivo ou colar transcricao
opcao_entrada = st.sidebar.radio(
    "Inserir nova reunião",
    ["📁 Arquivo (.txt)", "📝 Colar Texto"],
)

if opcao_entrada == "📁 Arquivo (.txt)":
    arquivo = st.sidebar.file_uploader("Envie o arquivo de transcricao", type=["txt"])
    if arquivo:
        os.makedirs("transcricoes", exist_ok=True)
        caminho_destino = os.path.join("transcricoes", arquivo.name)
        with open(caminho_destino, "wb") as f:
            f.write(arquivo.getvalue())
        st.sidebar.success(f"Arquivo '{arquivo.name}' salvo!")

elif opcao_entrada == "📝 Colar Texto":
    nome_cliente = st.sidebar.text_input("Nome do Cliente/Reunião (ex: Varejo Mais Brasil)")
    texto_colado = st.sidebar.text_area("Cole a transcrição aqui", height=200)

    if st.sidebar.button("📥 Salvar, Injetar e Analisar"):
        if nome_cliente and texto_colado:
            with st.spinner("Salvando arquivo, inserindo no banco e acionando a IA..."):
                try:
                    # 1. Salva arquivo .txt na pasta transcricoes/
                    nome_arquivo = f"{nome_cliente.strip().replace(' ', '_')}.txt"
                    os.makedirs("transcricoes", exist_ok=True)
                    caminho_arquivo = os.path.join("transcricoes", nome_arquivo)
                    with open(caminho_arquivo, "w", encoding="utf-8") as f:
                        f.write(texto_colado)

                    # 2. Injeta no banco de dados (tabela reunioes)
                    conn = sqlite3.connect(DB_PATH)
                    cursor = conn.cursor()
                    cursor.execute(
                        "INSERT OR IGNORE INTO reunioes (cliente, transcricao) VALUES (?, ?)",
                        (nome_cliente, texto_colado)
                    )
                    conn.commit()
                    conn.close()

                    # 3. Dispara o motor da IA para gerar insights
                    resultado = subprocess.run(
                        ["python", "scripts/analisador_ia.py"],
                        capture_output=True, text=True
                    )

                    if resultado.returncode == 0:
                        st.sidebar.success(
                            f"✅ '{nome_cliente}' salva e analisada! "
                            f"Arquivo: transcricoes/{nome_arquivo}"
                        )
                        # 4. Refresh completo do dashboard
                        st.rerun()
                    else:
                        st.sidebar.warning(
                            f"Arquivo salvo e inserido no banco, "
                            f"mas a IA retornou erro: {resultado.stderr}"
                        )

                except Exception as e:
                    st.sidebar.error(f"Erro no sistema: {e}")
        else:
            st.sidebar.warning("⚠️ Preencha o nome do cliente e a transcrição.")

# Botao principal para rodar a IA
st.sidebar.divider()
if st.sidebar.button("🚀 Processar Novas Reuniões"):
    with st.spinner("A IA está analisando os novos arquivos. Isso pode levar alguns segundos..."):
        try:
            resultado = subprocess.run(
                ["python", "scripts/analisador_ia.py"],
                capture_output=True, text=True
            )
            if resultado.returncode == 0:
                st.sidebar.success("✅ Análise concluída com sucesso!")
                st.rerun()
            else:
                st.sidebar.error("❌ Ocorreu um erro na análise.")
                st.sidebar.code(resultado.stderr)
        except Exception as e:
            st.sidebar.error(f"Erro ao executar o script: {e}")

# Carrega dados uma unica vez
df = carregar_dados()

if df.empty:
    st.warning("Nenhum dado encontrado no banco. Execute o pipeline de ingestao e o analisador IA primeiro.")
    st.stop()

# ===================================================================
# MENU 1: PAINEL DO DIRETOR
# ===================================================================
if menu == "📊 Painel do Diretor":
    st.header("📊 Painel do Diretor")

    # Metricas
    col1, col2, col3 = st.columns(3)

    total_reunioes = len(df)
    alertas_churn = df[~df["risco_churn"].apply(eh_nulo)].shape[0]
    oportunidades_upsell = df[
        (~df["budget"].apply(eh_nulo)) & (~df["sinal_venda"].apply(eh_nulo))
    ].shape[0]

    col1.metric(label="Total de Reunioes Analisadas", value=total_reunioes)
    col2.metric(label="Alertas de Churn", value=alertas_churn, delta="Risco Alto")
    col3.metric(label="Oportunidades de Upsell", value=oportunidades_upsell, delta="Budget + Sinal")

    st.divider()

    # Tabela de dados
    st.subheader("Base de Inteligencia")
    display_df = df[["id", "cliente", "produtos", "risco_churn", "sinal_venda", "persona", "budget", "sentimento", "data_processamento"]]
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.divider()

    # Resumo de sentimento
    st.subheader("Resumo de Sentimento")
    sent_map = {"positivo": "🟢 Positivo", "negativo": "🔴 Negativo", "neutro": "🟡 Neutro"}
    for sentiment_label in ["positivo", "negativo", "neutro"]:
        count = df[df["sentimento"].str.lower().str.strip() == sentiment_label].shape[0]
        pct = (count / total_reunioes * 100) if total_reunioes > 0 else 0
        st.metric(label=sent_map[sentiment_label], value=count, delta=f"{pct:.1f}%")

    # Transcricoes
    st.divider()
    st.subheader("Transcricoes Completas")
    for _, row in df.iterrows():
        with st.expander(f"Reuniao {row['id']} - {row['cliente']}"):
            st.write(row["transcricao"])

# ===================================================================
# MENU 2: AGENTE AUTONOMO
# ===================================================================
elif menu == "🚨 Agente Autonomo":
    st.header("🚨 Agente Autonomo de Decisao")
    st.caption("Varredura automatica de todos os clientes com regras de negocio")

    st.divider()

    for _, row in df.iterrows():
        cliente = row["cliente"]
        risco = row["risco_churn"]
        budget = row["budget"]
        sinal = row["sinal_venda"]

        with st.container(border=True):
            # REGRA 1 - Churn (prioridade maxima)
            if not eh_nulo(risco):
                st.error(
                    f"🚨 **ALERTA DE CHURN → {cliente}**\n\n"
                    f"**Motivo:** {risco}\n\n"
                    f"_Acao: Disparar email para time de retencao._"
                )

            # REGRA 2 - Upsell
            elif not eh_nulo(budget) and not eh_nulo(sinal):
                st.success(
                    f"💸 **OPORTUNIDADE DE UPSELL → {cliente}**\n\n"
                    f"**Orcamento:** {budget}\n\n"
                    f"**Sinal:** {sinal}\n\n"
                    f"_Acao: Enviar Slack para time comercial._"
                )

            # Sem acao
            else:
                st.info(
                    f"✅ **{cliente}** — Sem acoes criticas necessarias."
                )

    # Resumo
    st.divider()
    col_a, col_b, col_c = st.columns(3)
    churn_count = df[~df["risco_churn"].apply(eh_nulo)].shape[0]
    upsell_count = df[(~df["budget"].apply(eh_nulo)) & (~df["sinal_venda"].apply(eh_nulo)) & df["risco_churn"].apply(eh_nulo)].shape[0]
    ok_count = len(df) - churn_count - upsell_count

    col_a.metric("Alertas Churn", churn_count)
    col_b.metric("Upsell Detectado", upsell_count)
    col_c.metric("Sem Acoes", ok_count)

# ===================================================================
# MENU 3: TOTVS COPILOT (Chat)
# ===================================================================
elif menu == "🤖 TOTVS Copilot":
    st.header("🤖 TOTVS Copilot")
    st.caption("Assistente de Inteligencia Comercial — responda perguntas sobre seus clientes")

    if not GROQ_API_KEY:
        st.error("GROQ_API_KEY nao configurada no arquivo .env")
        st.stop()

    # Contexto oculto
    contexto = montar_contexto(df)

    # Mensagens salvas na sessao
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    # Input do usuario
    if prompt := st.chat_input("Pergunte sobre seus clientes..."):
        # Adiciona mensagem do usuario
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)

        # Monta system prompt com contexto
        system_prompt = (
            "Voce e o TOTVS Copilot, um assistente de inteligencia comercial senior. "
            "Use EXCLUSIVAMENTE o contexto de dados fornecido para responder as perguntas "
            "do diretor de vendas. Seja direto, estrategico e mencione os valores e clientes "
            "corretos. Se a informacao nao estiver no contexto, diga que nao ha dados suficientes."
        )

        messages = [{"role": "system", "content": system_prompt + "\n\nCONTEXTO:\n" + contexto}]
        messages.extend(st.session_state.chat_history)

        # Chama a Groq
        with st.chat_message("assistant"):
            with st.spinner("TOTVS Copilot analisando dados..."):
                try:
                    client = Groq(api_key=GROQ_API_KEY)
                    chat_completion = client.chat.completions.create(
                        messages=messages,
                        model=MODEL_NAME,
                        temperature=0.3,
                    )
                    resposta = chat_completion.choices[0].message.content
                    st.write(resposta)
                    st.session_state.chat_history.append({"role": "assistant", "content": resposta})
                except Exception as e:
                    st.error(f"Erro na API: {e}")

        # Botao para limpar historico
        st.divider()
        if st.button("🗑️ Limpar historico do chat"):
            st.session_state.chat_history = []
            st.rerun()
