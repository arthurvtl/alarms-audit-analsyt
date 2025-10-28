# graficos.py
"""
Geração de gráficos estáticos (matplotlib) para incluir no PDF.
Cores: layout azul e branco.
"""

import matplotlib
matplotlib.use("Agg")  # Backend para salvar sem janela
import matplotlib.pyplot as plt
from io import BytesIO
import pandas as pd

PALETA_AZUL = {
    "fundo": "#FFFFFF",
    "azul": "#1f77b4",
    "azul_escuro": "#0b4f6c",
    "cinza": "#6c757d",
}

def _estilo_padrao():
    plt.style.use("default")
    plt.rcParams.update({
        "figure.facecolor": PALETA_AZUL["fundo"],
        "axes.facecolor": PALETA_AZUL["fundo"],
        "axes.edgecolor": PALETA_AZUL["azul_escuro"],
        "axes.labelcolor": PALETA_AZUL["azul_escuro"],
        "xtick.color": PALETA_AZUL["azul_escuro"],
        "ytick.color": PALETA_AZUL["azul_escuro"],
        "text.color": PALETA_AZUL["azul_escuro"],
        "axes.titleweight": "bold",
    })

def _fig_to_png_bytes() -> bytes:
    buf = BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=160, bbox_inches="tight")
    plt.close()
    buf.seek(0)
    return buf.read()

def grafico_tempo_por_dia(serie: pd.DataFrame, titulo: str = "Tempo por dia (h)"):
    _estilo_padrao()
    if serie is None or serie.empty:
        return None
    fig, ax = plt.subplots(figsize=(9, 3))
    ax.bar(serie["data"].dt.strftime("%Y-%m-%d"), serie["duracao_horas"], color=PALETA_AZUL["azul"])
    ax.set_title(titulo)
    ax.set_xlabel("Dia")
    ax.set_ylabel("Horas")
    ax.tick_params(axis='x', rotation=60)
    return _fig_to_png_bytes()

def grafico_severidade(dist: pd.DataFrame, titulo: str = "Duração por severidade (h)"):
    _estilo_padrao()
    if dist is None or dist.empty:
        return None
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(dist["severity_name"], dist["duracao_horas"], color=PALETA_AZUL["azul"])
    ax.set_title(titulo)
    ax.set_xlabel("Severidade")
    ax.set_ylabel("Horas")
    ax.tick_params(axis='x', rotation=30)
    return _fig_to_png_bytes()

def grafico_top_series(df: pd.DataFrame, coluna: str, label: str, titulo: str):
    _estilo_padrao()
    if df is None or df.empty:
        return None
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(df[coluna].astype(str), df["duracao_horas"], color=PALETA_AZUL["azul"])
    ax.set_title(titulo)
    ax.set_xlabel(label)
    ax.set_ylabel("Horas")
    ax.tick_params(axis='x', rotation=45)
    return _fig_to_png_bytes()

def grafico_distribuicao_horaria(df: pd.DataFrame, titulo: str = "Distribuição por hora do dia (h)"):
    _estilo_padrao()
    if df is None or df.empty:
        return None
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.plot(df["hora"], df["duracao_horas"], color=PALETA_AZUL["azul"], marker="o")
    ax.set_xticks(range(0, 24, 1))
    ax.set_title(titulo)
    ax.set_xlabel("Hora")
    ax.set_ylabel("Horas")
    return _fig_to_png_bytes()