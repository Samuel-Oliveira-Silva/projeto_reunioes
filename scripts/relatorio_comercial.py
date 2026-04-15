"""
relatorio_comercial.py - Fase 4: Painel de Inteligencia Comercial TOTVS.

Fluxo:
    1. Conecta ao banco SQLite
    2. Faz JOIN entre reunioes e insights_reunioes
    3. Imprime relatorio executivo formatado no terminal:
       - Alerta de Churn (concorrentes / insatisfacao)
       - Oportunidades de Cross-Sell / Upsell
       - Budget Identificado
       - Resumo de Sentimento
"""

import os
import sys
import sqlite3

# Adiciona diretorio local ao path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------------------
# Configuracao
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "reunioes.db")

NULO = ("nao identificado", "vazio", "n/a", "none", "")

SEPARADOR = "=" * 70


def conectar():
    """Retorna conexao com o banco."""
    return sqlite3.connect(DB_PATH)


def buscar_dados(conn):
    """Busca reunioes com insights via JOIN."""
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
    return cursor.fetchall()


def eh_valido(valor):
    """Retorna True se o valor for significativo (ignora 'nao identificado', vazio)."""
    if valor is None:
        return False
    return valor.strip().lower() not in NULO


def gerar_relatorio(dados):
    """Imprime o relatorio executivo formatado."""
    print()
    print(SEPARADOR)
    print("  PAINEL DE INTELIGENCIA COMERCIAL TOTVS")
    print(SEPARADOR)
    print(f"  Total de reunioes analisadas: {len(dados)}")
    print(SEPARADOR)
    print()

    # ------------------------------------------------------------------
    # 1. ALERTA DE CHURN
    # ------------------------------------------------------------------
    print(SEPARADOR)
    print("  RISCO DE CHURN (Concorrencia / Insatisfacao)")
    print(SEPARADOR)

    churn = [(id_, cliente, risco_churn, sentimento)
             for id_, cliente, _, _, _, risco_churn, _, _, _, sentimento in dados
             if eh_valido(risco_churn)]

    if churn:
        for id_, cliente, risco, sentimento in churn:
            emoji = {"negativo": "🔴", "neutro": "🟡"}.get(sentimento.lower().strip(), "🟠")
            print(f"  {emoji} {cliente}")
            print(f"     Risco: {risco}")
            print(f"     Sentimento: {sentimento}")
            print()
    else:
        print("  Nenhum risco de churn identificado.")
        print()

    # ------------------------------------------------------------------
    # 2. OPORTUNIDADES DE CROSS-SELL / UPSELL
    # ------------------------------------------------------------------
    print(SEPARADOR)
    print("  OPORTUNIDADES DE CROSS-SELL / UPSELL")
    print(SEPARADOR)

    vendas = [(id_, cliente, sinal_venda)
              for id_, cliente, _, _, _, _, sinal_venda, _, _, _ in dados
              if eh_valido(sinal_venda)]

    if vendas:
        for id_, cliente, sinal in vendas:
            print(f"  💡 {cliente}")
            print(f"     Sinal: {sinal}")
            print()
    else:
        print("  Nenhuma oportunidade identificada.")
        print()

    # ------------------------------------------------------------------
    # 3. BUDGET IDENTIFICADO
    # ------------------------------------------------------------------
    print(SEPARADOR)
    print("  BUDGET IDENTIFICADO (Orcamentos na mesa)")
    print(SEPARADOR)

    budgets = [(id_, cliente, budget)
               for id_, cliente, _, _, _, _, _, _, budget, _ in dados
               if eh_valido(budget)]

    if budgets:
        for id_, cliente, orcamento in budgets:
            print(f"  💰 {cliente}")
            print(f"     Orcamento: {orcamento}")
            print()
    else:
        print("  Nenhum orcamento identificado.")
        print()

    # ------------------------------------------------------------------
    # 4. RESUMO DE SENTIMENTO
    # ------------------------------------------------------------------
    print(SEPARADOR)
    print("  RESUMO DE SENTIMENTO")
    print(SEPARADOR)

    contagem = {"positivo": 0, "negativo": 0, "neutro": 0}
    for _, _, _, _, _, _, _, _, _, sentimento in dados:
        if eh_valido(sentimento):
            chave = sentimento.strip().lower()
            contagem[chave] = contagem.get(chave, 0) + 1

    total = sum(contagem.values())
    for label, emoji in [("positivo", "🟢"), ("negativo", "🔴"), ("neutro", "🟡")]:
        qtde = contagem[label]
        pct = (qtde / total * 100) if total > 0 else 0
        barra = "#" * int(pct / 5)
        print(f"  {emoji} {label.capitalize():10s} : {qtde:2d} ({pct:5.1f}%) {barra}")

    print()
    print(SEPARADOR)
    print(f"  Total analisados: {total} / {len(dados)} reunioes")
    print(SEPARADOR)
    print()


def executar_relatorio():
    """Ponto de entrada principal."""
    conn = conectar()
    dados = buscar_dados(conn)

    if not dados:
        print("Nenhum dado encontrado. Execute o analisador IA primeiro.")
        conn.close()
        return

    gerar_relatorio(dados)
    conn.close()


if __name__ == "__main__":
    executar_relatorio()
