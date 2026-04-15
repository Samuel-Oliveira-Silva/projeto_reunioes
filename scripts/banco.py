"""
banco.py - Modulo responsavel pela criacao e operacoes no banco SQLite.

Funcoes:
    - criar_conexao: abre conexao com o banco
    - criar_tabela: cria a tabela reunioes se nao existir
    - inserir_reuniao: insere um registro de reuniao com protecao contra duplicatas
"""

import sqlite3
import os
import logging

# Caminho do banco dentro da pasta database/
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "reunioes.db")


def criar_conexao():
    """
    Cria e retorna uma conexao com o banco SQLite.

    Retorna:
        sqlite3.Connection: conexao ativa com o banco
    """
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    logging.info(f"Conexao estabelecida com o banco: {DB_PATH}")
    return conn


def criar_tabela(conn):
    """
    Cria a tabela 'reunioes' se ela ainda nao existir.

    Estrutura:
        id (INTEGER PRIMARY KEY)   - identificador unico da reuniao
        cliente (TEXT)             - nome da empresa
        transcricao (TEXT)         - texto completo da transcricao
        data_processamento (TIMESTAMP) - momento da ingestao

    Args:
        conn (sqlite3.Connection): conexao ativa com o banco
    """
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reunioes (
            id INTEGER PRIMARY KEY,
            cliente TEXT NOT NULL,
            transcricao TEXT NOT NULL,
            data_processamento TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    logging.info("Tabela 'reunioes' verificada/criada com sucesso")


def inserir_reuniao(conn, dados):
    """
    Insere uma reuniao no banco. Se o id ja existir, ignora silenciosamente
    para evitar duplicacao (INSERT OR IGNORE com PRIMARY KEY).

    Args:
        conn (sqlite3.Connection): conexao ativa com o banco
        dados (dict): dicionario com chaves 'id', 'cliente', 'transcricao'

    Retorna:
        bool: True se inseriu, False se ja existia (duplicata)
    """
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR IGNORE INTO reunioes (id, cliente, transcricao, data_processamento)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
    """, (dados["id"], dados["cliente"], dados["transcricao"]))
    conn.commit()

    # cursor.rowcount == 1 significa que uma linha foi efetivamente inserida
    if cursor.rowcount > 0:
        logging.info(f"Reuniao inserida: id={dados['id']}, cliente={dados['cliente']}")
        return True
    else:
        logging.info(f"Reuniao ja existente, ignorada: id={dados['id']}")
        return False
