"""
ingestao.py - Modulo responsavel pela leitura e movimentacao de arquivos JSON.

Funcoes:
    - listar_arquivos: varre a pasta data/raw e retorna caminhos de JSON
    - ler_json: abre e parseia um arquivo JSON
    - mover_arquivo: move arquivo de raw para processed apos processamento
"""

import json
import os
import shutil
import logging

# Configuracao basica de logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

# Caminhos relativos ao root do projeto
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")


def listar_arquivos():
    """
    Lista todos os arquivos .json na pasta data/raw.

    Retorna:
        list: caminho completo de cada arquivo JSON encontrado
    """
    if not os.path.exists(RAW_DIR):
        logging.warning(f"Pasta raw nao encontrada: {RAW_DIR}")
        return []

    arquivos = [
        os.path.join(RAW_DIR, f)
        for f in os.listdir(RAW_DIR)
        if f.lower().endswith(".json")
    ]
    arquivos.sort()  # ordem alfabetica para processamento deterministico
    logging.info(f"Encontrados {len(arquivos)} arquivo(s) JSON em data/raw")
    return arquivos


def ler_json(caminho):
    """
    Le e parseia um arquivo JSON.

    Args:
        caminho (str): caminho completo do arquivo

    Retorna:
        dict: conteudo do JSON parseado

    Raises:
        ValueError: se o JSON estiver malformado
        FileNotFoundError: se o arquivo nao existir
    """
    with open(caminho, "r", encoding="utf-8") as f:
        dados = json.load(f)

    # Validacao basica dos campos obrigatorios
    campos_obrigatorios = ["id", "cliente", "transcricao"]
    for campo in campos_obrigatorios:
        if campo not in dados:
            raise ValueError(
                f"Campo obrigatorio ausente no arquivo {caminho}: '{campo}'"
            )

    logging.info(f"Arquivo lido com sucesso: {os.path.basename(caminho)}")
    return dados


def mover_arquivo(caminho_origem):
    """
    Move arquivo da pasta raw para processed apos processamento bem-sucedido.

    Args:
        caminho_origem (str): caminho completo do arquivo de origem
    """
    nome_arquivo = os.path.basename(caminho_origem)
    caminho_destino = os.path.join(PROCESSED_DIR, nome_arquivo)

    # Se arquivo ja existe em processed, sobrescreve com aviso
    if os.path.exists(caminho_destino):
        logging.warning(f"Arquivo ja existe em processed, sobrescrevendo: {nome_arquivo}")

    shutil.move(caminho_origem, caminho_destino)
    logging.info(f"Arquivo movido para processed: {nome_arquivo}")
