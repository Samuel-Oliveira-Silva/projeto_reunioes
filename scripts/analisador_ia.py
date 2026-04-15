"""
analisador_ia.py - Fase 2: Extracao de inteligencia acionavel via Groq (Llama 3).

Fluxo:
    1. Conecta ao banco SQLite e cria a tabela insights_reunioes
    2. Busca reunioes que ainda nao foram analisadas
    3. Envia a transcricao de cada uma para o Gemini 1.5 Flash
    4. Parseia o JSON retornado e salva na tabela insights_reunioes
    5. Exibe resumo final

Este script e idempotente: so processa reunioes sem insight registrado.
"""

import sys
import os
import json
import time
import sqlite3
import logging

# Carrega variaveis de ambiente do .env
from dotenv import load_dotenv
from groq import Groq

# Adiciona diretorio local ao path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------------------
# Configuracao de paths e logging
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "reunioes.db")

load_dotenv(os.path.join(BASE_DIR, ".env"))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

# ---------------------------------------------------------------------------
# Configuracao da Groq
# ---------------------------------------------------------------------------
API_KEY = os.getenv("GROQ_API_KEY")
if not API_KEY:
    logging.error("GROQ_API_KEY nao encontrada no .env")
    sys.exit(1)

client = Groq(api_key=API_KEY)
MODEL_NAME = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = (
    "Voce e um Analista Comercial Senior da TOTVS. "
    "Analise a transcricao e retorne EXCLUSIVAMENTE um JSON com as seguintes chaves e regras rigorosas:\n"
    "- 'produtos': Nomes dos sistemas citados.\n"
    "- 'risco_churn': Descreva em uma frase clara qual e a insatisfacao ou qual concorrente especifico foi citado. "
    "NUNCA responda apenas True, False, Alto ou Baixo. Se nao houver, escreva 'Sem risco'.\n"
    "- 'sinal_venda': Descreva em uma frase clara o que o cliente deseja comprar, automatizar ou melhorar. "
    "NUNCA responda apenas True ou Positivo. Se nao houver, escreva 'Sem oportunidade'.\n"
    "- 'persona': Cargo do interlocutor.\n"
    "- 'budget': Valores financeiros citados.\n"
    "- 'sentimento': Apenas 'Positivo', 'Negativo' ou 'Neutro'."
)


# ---------------------------------------------------------------------------
# Banco de dados
# ---------------------------------------------------------------------------

def criar_tabela_insights(conn):
    """Cria a tabela insights_reunioes com foreign key para reunioes."""
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS insights_reunioes (
            id INTEGER PRIMARY KEY,
            reuniao_id INTEGER UNIQUE NOT NULL,
            produtos TEXT,
            risco_churn TEXT,
            sinal_venda TEXT,
            persona TEXT,
            budget TEXT,
            sentimento TEXT,
            FOREIGN KEY (reuniao_id) REFERENCES reunioes(id)
        )
    """)
    conn.commit()
    logging.info("Tabela 'insights_reunioes' verificada/criada com sucesso")


def listar_reunioes_pendentes(conn):
    """Busca reunioes que ainda nao possuem registro em insights_reunioes."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT r.id, r.cliente, r.transcricao
        FROM reunioes r
        LEFT JOIN insights_reunioes i ON r.id = i.reuniao_id
        WHERE i.reuniao_id IS NULL
    """)
    pendentes = cursor.fetchall()
    logging.info(f"Encontradas {len(pendentes)} reuniao(oes) pendentes de analise")
    return pendentes


def salvar_insight(conn, reuniao_id, insight):
    """Insere um registro na tabela insights_reunioes."""
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR IGNORE INTO insights_reunioes
            (reuniao_id, produtos, risco_churn, sinal_venda, persona, budget, sentimento)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        reuniao_id,
        insight.get("produtos", "Nao identificado"),
        insight.get("risco_churn", "Nao identificado"),
        insight.get("sinal_venda", "Nao identificado"),
        insight.get("persona", "Nao identificado"),
        insight.get("budget", "Nao identificado"),
        insight.get("sentimento", "Nao identificado"),
    ))
    conn.commit()


# ---------------------------------------------------------------------------
# Analise com Groq (Llama 3)
# ---------------------------------------------------------------------------

def analisar_com_groq(transcricao):
    """
    Envia a transcricao para o Llama 3 via Groq e retorna o JSON parseado.

    Retorna:
        dict: chaves produtos, risco_churn, sinal_venda, persona, budget, sentimento

    Raises:
        Exception: se a API falhar ou o JSON for invalido
    """
    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": transcricao,
            },
        ],
        model=MODEL_NAME,
        temperature=0.1,
        response_format={"type": "json_object"},
    )

    resposta_texto = chat_completion.choices[0].message.content
    dados_json = json.loads(resposta_texto)

    # Higienizacao: garante que todos os valores sao strings (SQLite nao aceita listas)
    for key, value in dados_json.items():
        if isinstance(value, list):
            dados_json[key] = ", ".join(str(item) for item in value)
        elif isinstance(value, dict):
            dados_json[key] = json.dumps(value, ensure_ascii=False)
        else:
            dados_json[key] = str(value)

    return dados_json


# ---------------------------------------------------------------------------
# Pipeline principal
# ---------------------------------------------------------------------------

def executar_analise():
    """Orquestra a analise de todas as reunioes pendentes."""
    print()
    print("=" * 60)
    print("  Analisador IA - Fase 2")
    print("=" * 60)
    print()

    conn = sqlite3.connect(DB_PATH)
    criar_tabela_insights(conn)

    pendentes = listar_reunioes_pendentes(conn)

    if not pendentes:
        print("\nNenhuma reuniao pendente. Tudo em dia!")
        conn.close()
        return

    sucesso = 0
    falhas = 0

    for reuniao_id, cliente, transcricao in pendentes:
        print(f"\n[Reuniao ID {reuniao_id}] Cliente: {cliente}")
        print(f"  -> Enviando transcricao para o Groq ({MODEL_NAME})...")

        try:
            insight = analisar_com_groq(transcricao)
            salvar_insight(conn, reuniao_id, insight)
            print(f"  -> Produtos:      {insight.get('produtos', '-')}")
            print(f"  -> Risco Churn:   {insight.get('risco_churn', '-')}")
            print(f"  -> Sinal Venda:   {insight.get('sinal_venda', '-')}")
            print(f"  -> Persona:       {insight.get('persona', '-')}")
            print(f"  -> Budget:        {insight.get('budget', '-')}")
            print(f"  -> Sentimento:    {insight.get('sentimento', '-')}")
            print(f"  [OK] Salvo com sucesso!")
            sucesso += 1

            # Pausa para evitar rate limit (4 req/min no plano gratuito)
            print(f"  -> Aguardando 15s antes da proxima requisicao...")
            time.sleep(15)

        except json.JSONDecodeError as e:
            logging.error(f"JSON invalido na reuniao {reuniao_id}: {e}")
            falhas += 1
            time.sleep(15)

        except Exception as e:
            logging.error(f"Erro na reuniao {reuniao_id}: {e}")
            falhas += 1
            time.sleep(15)

    conn.close()

    print()
    print("=" * 60)
    print(f"  Resumo: {sucesso} analisada(s) | {falhas} falha(s)")
    print("=" * 60)
    print()


if __name__ == "__main__":
    executar_analise()
