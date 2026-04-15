"""
chat_comercial.py - Fase 5: Chat Conversacional com dados comerciais.

Fluxo:
    1. Conecta ao banco e carrega todos os insights + reunioes
    2. Monta uma string de contexto com todos os dados
    3. Abre um loop interativo onde o diretor de vendas pode
       fazer perguntas em linguagem natural
    4. Cada resposta usa apenas os dados do contexto fornecido
"""

import os
import sys
import sqlite3

from dotenv import load_dotenv
from groq import Groq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------------------
# Configuracao
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "reunioes.db")

load_dotenv(os.path.join(BASE_DIR, ".env"))

API_KEY = os.getenv("GROQ_API_KEY")
if not API_KEY:
    print("ERRO: GROQ_API_KEY nao encontrada no .env")
    sys.exit(1)

client = Groq(api_key=API_KEY)
MODEL_NAME = "llama-3.3-70b-versatile"

SEPARADOR = "=" * 70


# ---------------------------------------------------------------------------
# Banco de dados
# ---------------------------------------------------------------------------

def carregar_contexto():
    """Busca todos os dados e retorna uma string de contexto formatada."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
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
    """)
    linhas = cursor.fetchall()
    conn.close()

    if not linhas:
        print("Nenhum dado encontrado. Execute o analisador IA primeiro.")
        sys.exit(1)

    partes = []
    for row in linhas:
        id_, cliente, transcricao, data, produtos, risco, sinal, persona, budget, sentimento = row
        partes.append(
            f"Reuniao ID {id_} | Cliente: {cliente}\n"
            f"  Data Processamento: {data}\n"
            f"  Produtos: {produtos}\n"
            f"  Risco Churn: {risco}\n"
            f"  Sinal Venda: {sinal}\n"
            f"  Persona: {persona}\n"
            f"  Budget: {budget}\n"
            f"  Sentimento: {sentimento}\n"
            f"  Transcricao: {transcricao}\n"
        )

    return "\n".join(partes)


# ---------------------------------------------------------------------------
# Chat com Groq
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = (
    "Voce e o TOTVS Copilot, um assistente de inteligencia comercial senior. "
    "Use EXCLUSIVAMENTE o contexto de dados fornecido para responder as perguntas "
    "do diretor de vendas. Seja direto, estrategico e mencione os valores e clientes "
    "corretos. Se a informacao nao estiver no contexto, diga que nao ha dados suficientes."
)

historico_conversa = []


def perguntar(pergunta, contexto):
    """Envia a pergunta + contexto para o Llama 3 e retorna a resposta."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + "\n\nCONTEXTO:\n" + contexto},
    ]

    # Inclui historico da conversa para contexto continuo
    messages.extend(historico_conversa)
    messages.append({"role": "user", "content": pergunta})

    chat_completion = client.chat.completions.create(
        messages=messages,
        model=MODEL_NAME,
        temperature=0.3,
    )

    return chat_completion.choices[0].message.content


# ---------------------------------------------------------------------------
# Loop principal
# ---------------------------------------------------------------------------

def executar_chat():
    """Inicia o chat interativo no terminal."""
    print()
    print(SEPARADOR)
    print("  TOTVS COPILOT - Assistente de Inteligencia Comercial")
    print(SEPARADOR)
    print("  Digite suas perguntas ou 'sair' para encerrar.")
    print(SEPARADOR)
    print()

    contexto = carregar_contexto()

    while True:
        try:
            pergunta = input("Diretor Comercial: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nChat encerrado.")
            break

        if not pergunta:
            continue

        if pergunta.lower() in ("sair", "exit", "quit"):
            print("TOTVS Copilot: Ate mais! Sucesso nas vendas.")
            print()
            break

        # Exibe indicador de processamento
        print("\n  TOTVS Copilot: Analisando dados...")

        try:
            resposta = perguntar(pergunta, contexto)
            historico_conversa.append({"role": "user", "content": pergunta})
            historico_conversa.append({"role": "assistant", "content": resposta})

            print(f"\n  {resposta}\n")
            print("-" * 50)
            print()

        except Exception as e:
            print(f"\n  ERRO: {e}\n")
            print("-" * 50)
            print()


if __name__ == "__main__":
    executar_chat()
