"""
pipeline.py - Orquestrador principal do pipeline de ingestao de reunioes.

Fluxo:
    1. Cria/conecta ao banco SQLite
    2. Cria a tabela se nao existir
    3. Lista arquivos JSON em data/raw
    4. Para cada arquivo:
        - le o conteudo JSON
        - insere no banco (com protecao contra duplicatas)
        - move o arquivo para data/processed
    5. Exibe resumo do processamento

Este modulo e projetado para ser executado via linha de comando
ou importado como parte de um sistema maior (ex: integracao com IA futura).
"""

import sys
import os
import logging

# Adiciona o diretorio dos scripts ao path para importar os modulos locais
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ingestao import listar_arquivos, ler_json, mover_arquivo
from banco import criar_conexao, criar_tabela, inserir_reuniao

# Configuracao de logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)


def executar_pipeline():
    """
    Executa o pipeline completo de ingestao de reunioes.

    Retorna:
        dict: resumo com contadores de sucesso, falha e duplicatas
    """
    resumo = {
        "total": 0,
        "inseridos": 0,
        "duplicatas": 0,
        "erros": 0,
    }

    logging.info("=" * 60)
    logging.info("Pipeline de ingestao de reunioes - INICIO")
    logging.info("=" * 60)

    # Passo 1: criar/conectar ao banco e garantir que a tabela existe
    logging.info("Passo 1: Conectando ao banco de dados...")
    conn = criar_conexao()
    criar_tabela(conn)

    # Passo 2: listar arquivos JSON disponiveis
    logging.info("Passo 2: Listando arquivos JSON...")
    arquivos = listar_arquivos()
    resumo["total"] = len(arquivos)

    if not arquivos:
        logging.info("Nenhum arquivo JSON encontrado. Pipeline encerrado.")
        conn.close()
        return resumo

    # Passo 3: processar cada arquivo
    logging.info("Passo 3: Processando arquivos...")
    for caminho in arquivos:
        try:
            # Ler dados do JSON
            dados = ler_json(caminho)

            # Inserir no banco (protecao contra duplicatas via PRIMARY KEY)
            inserido = inserir_reuniao(conn, dados)

            if inserido:
                resumo["inseridos"] += 1
            else:
                resumo["duplicatas"] += 1

            # Mover arquivo para processed apos sucesso
            mover_arquivo(caminho)

        except (ValueError, json.JSONDecodeError) as e:
            logging.error(f"Erro ao processar {caminho}: {e}")
            resumo["erros"] += 1

        except Exception as e:
            logging.error(f"Erro inesperado ao processar {caminho}: {e}")
            resumo["erros"] += 1

    # Passo 4: encerrar conexao e exibir resumo
    conn.close()
    logging.info("=" * 60)
    logging.info("Pipeline de ingestao de reunioes - FIM")
    logging.info(f"Total de arquivos encontrados: {resumo['total']}")
    logging.info(f"Reunioes inseridas no banco:  {resumo['inseridos']}")
    logging.info(f"Duplicatas ignoradas:         {resumo['duplicatas']}")
    logging.info(f"Erros de processamento:       {resumo['erros']}")
    logging.info("=" * 60)

    return resumo


if __name__ == "__main__":
    executar_pipeline()
