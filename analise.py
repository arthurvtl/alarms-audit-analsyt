# analise.py
"""
Cálculos e métricas de análise:
- Tempo total
- Tempo médio diário
- Séries por dia
- Distribuições por severidade, equipamento, tele objeto, hora do dia
"""

import pandas as pd
from typing import Dict

def resumo_basico(df: pd.DataFrame) -> Dict[str, float]:
    """
    Retorna sumário com tempo total em horas e média diária (horas/dia).
    """
    if df.empty:
        return {"tempo_total_h": 0.0, "media_diaria_h": 0.0, "qtd_alarmes": 0}
    tempo_total_h = df["duracao_horas"].sum()
    dias = df["date_time"].dt.date.nunique() or 1
    media_diaria_h = tempo_total_h / dias
    return {
        "tempo_total_h": float(tempo_total_h),
        "media_diaria_h": float(media_diaria_h),
        "qtd_alarmes": int(len(df))
    }

def serie_por_dia(df: pd.DataFrame) -> pd.DataFrame:
    """
    Série de tempo por dia com soma das durações.
    """
    if df.empty:
        return pd.DataFrame(columns=["data", "duracao_horas"])
    g = df.groupby(df["date_time"].dt.date)["duracao_horas"].sum().reset_index()
    g = g.rename(columns={"date_time": "data"})
    g["data"] = pd.to_datetime(g["data"])
    return g

def distribuicao_por_severidade(df: pd.DataFrame) -> pd.DataFrame:
    """
    Soma de durações por severidade.
    """
    if df.empty:
        return pd.DataFrame(columns=["severity_name", "duracao_horas"])
    g = df.groupby("severity_name")["duracao_horas"].sum().reset_index()
    return g.sort_values(by="duracao_horas", ascending=False)

def top_equipamentos(df: pd.DataFrame, topn: int = 10) -> pd.DataFrame:
    """
    Top N equipamentos por tempo de alarme.
    """
    if df.empty or "equipment_id" not in df.columns:
        return pd.DataFrame(columns=["equipment_id", "duracao_horas"])
    g = df.groupby("equipment_id")["duracao_horas"].sum().reset_index()
    return g.sort_values(by="duracao_horas", ascending=False).head(topn)

def top_tele_objetos(df: pd.DataFrame, topn: int = 10) -> pd.DataFrame:
    """
    Top N tele objetos por tempo de alarme.
    """
    if df.empty or "tele_object_id" not in df.columns:
        return pd.DataFrame(columns=["tele_object_id", "duracao_horas"])
    g = df.groupby("tele_object_id")["duracao_horas"].sum().reset_index()
    return g.sort_values(by="duracao_horas", ascending=False).head(topn)

def distribuicao_horaria(df: pd.DataFrame) -> pd.DataFrame:
    """
    Distribuição de duração por hora do dia (da hora de início).
    """
    if df.empty:
        return pd.DataFrame(columns=["hora", "duracao_horas"])
    tmp = df.copy()
    tmp["hora"] = tmp["date_time"].dt.hour
    g = tmp.groupby("hora")["duracao_horas"].sum().reset_index()
    return g.sort_values("hora")