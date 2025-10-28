# main.py
"""
Ponto de entrada do sistema de relatórios de alarmes.
Inicializa a conexão e abre a interface gráfica.
"""

from conexao import criar_conexao
from interface import iniciar_interface
import os

def garantir_pastas():
    """Garante a existência da pasta outputs/."""
    os.makedirs("outputs", exist_ok=True)

def main():
    garantir_pastas()
    engine = criar_conexao()
    iniciar_interface(engine)

if __name__ == "__main__":
    main()