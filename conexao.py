# conexao.py
"""
Criação e teste da conexão com PostgreSQL via SQLAlchemy e .env.
"""

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

def criar_conexao():
    """
    Cria e testa a conexão com o banco PostgreSQL a partir da variável DB_URL no .env.
    Retorna o engine SQLAlchemy.
    """
    load_dotenv()
    db_url = os.getenv("DB_URL")
    if not db_url:
        raise RuntimeError("Variável DB_URL não encontrada no .env")

    engine = create_engine(db_url, pool_pre_ping=True)
    # Teste simples
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return engine