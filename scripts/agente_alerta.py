"""
agente_alerta.py - Fase 6: Agente Autonomo de Decisao.

Fluxo:
    1. Conecta ao banco e faz JOIN entre reunioes e insights_reunioes
    2. Avalia cada cliente com regras de negocio:
       - REGRA 1: Risco de Churn (concorrente / insatisfacao)
       - REGRA 2: Oportunidade de Upsell (budget + sinal de venda)
    3. Simula disparo de alertas (email para retencao, slack para vendas)
    4. Encerra apos varrer todos os clientes
"""

import os
import sys
import sqlite3
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------------------
# Configuracao
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "reunioes.db")

SEPARADOR = "=" * 70

VALORES_NULOS = (
    "", "vazio", "n/a", "none", "nao identificado",
    "false", "null", "nan", "nenhum", "nao", "indefinido",
)


# ---------------------------------------------------------------------------
# Banco de dados
# ---------------------------------------------------------------------------

def carregar_clientes():
    """Busca todos os clientes com insights via JOIN."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            r.id,
            r.cliente,
            i.risco_churn,
            i.sinal_venda,
            i.budget,
            i.sentimento
        FROM reunioes r
        INNER JOIN insights_reunioes i ON r.id = i.reuniao_id
        ORDER BY r.id
    """)
    linhas = cursor.fetchall()
    conn.close()
    return linhas


# ---------------------------------------------------------------------------
# Regras do Agente
# ---------------------------------------------------------------------------

def eh_nulo(valor):
    """Retorna True se o valor for irrelevante para decisao."""
    if valor is None:
        return True
    return valor.strip().lower() in VALORES_NULOS


def avaliar_cliente(id_, cliente, risco_churn, sinal_venda, budget, sentimento):
    """
    Aplica as regras de negocio e retorna a acao recomendada.

    Retorna:
        str: 'churn', 'upsell' ou 'ok'
    """
    # REGRA 1 - Alerta de Churn (prioridade maxima)
    if not eh_nulo(risco_churn):
        return "churn"

    # REGRA 2 - Alerta de Upsell (budget + sinal de venda)
    if not eh_nulo(budget) and not eh_nulo(sinal_venda):
        return "upsell"

    return "ok"


# ---------------------------------------------------------------------------
# Simulacao de Acoes
# ---------------------------------------------------------------------------

def alertar_churn(cliente, risco_churn):
    """Simula disparo de email urgente para time de retencao."""
    print(f"  ZHRR [AGENTE AUTONOMO] DISPARANDO EMAIL PARA RETENCAO")
    print(f"         Cliente: {cliente}")
    print(f"         Motivo:  {risco_churn}")
    print()


def alertar_upsell(cliente, budget, sinal_venda):
    """Simula envio de mensagem no Slack para time comercial."""
    print(f"  $DOLLAR [AGENTE AUTONOMO] ENVIANDO SLACK PARA COMERCIAL")
    print(f"         Cliente: {cliente}")
    print(f"         Orcamento: {budget}")
    print(f"         Oportunidade: {sinal_venda}")
    print()


def registrar_sem_acao(cliente):
    """Registra que nenhuma acao critica foi necessaria."""
    print(f"  OK Cliente {cliente}: Sem acoes criticas necessarias.")
    print()


# ---------------------------------------------------------------------------
# Loop do Agente
# ---------------------------------------------------------------------------

def executar_agente():
    """Ponto de entrada do agente autonomo."""
    print()
    print(SEPARADOR)
    print("  AGENTE AUTONOMO DE DECISAO - TOTVS")
    print(SEPARADOR)
    print()

    clientes = carregar_clientes()

    if not clientes:
        print("Nenhum dado encontrado. Execute o analisador IA primeiro.")
        return

    resumo = {"churn": 0, "upsell": 0, "ok": 0}

    for row in clientes:
        id_, cliente, risco_churn, sinal_venda, budget, sentimento = row

        acao = avaliar_cliente(id_, cliente, risco_churn, sinal_venda, budget, sentimento)

        if acao == "churn":
            alertar_churn(cliente, risco_churn)
            resumo["churn"] += 1

        elif acao == "upsell":
            alertar_upsell(cliente, budget, sinal_venda)
            resumo["upsell"] += 1

        else:
            registrar_sem_acao(cliente)
            resumo["ok"] += 1

        # Pequena pausa para simular processamento sequencial
        time.sleep(0.5)

    # ------------------------------------------------------------------
    # Resumo final do Agente
    # ------------------------------------------------------------------
    print(SEPARADOR)
    print("  RESUMO DO AGENTE")
    print(SEPARADOR)
    print(f"  Clientes analisados:     {len(clientes)}")
    print(f"  Alertas de Churn:        {resumo['churn']}")
    print(f"  Oportunidades Upsell:    {resumo['upsell']}")
    print(f"  Sem acoes criticas:      {resumo['ok']}")
    print(SEPARADOR)
    print()


if __name__ == "__main__":
    executar_agente()
