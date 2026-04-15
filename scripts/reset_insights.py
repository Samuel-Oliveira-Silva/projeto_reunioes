"""Script temporario para limpar a tabela insights_reunioes e permitir reanalise."""
import sqlite3, os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "reunioes.db")

conn = sqlite3.connect(DB_PATH)
conn.execute("DROP TABLE IF EXISTS insights_reunioes;")
conn.commit()
conn.close()
print("Tabela 'insights_reunioes' removida com sucesso.")
