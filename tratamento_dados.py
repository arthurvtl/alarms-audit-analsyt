# tratamento_dados.py
"""
Funções de normalização e transformação de dados de alarmes:
- Conversão de datas
- Cálculo de duração
- Enriquecimento com severidade e nomes de usina
"""

import pandas as pd
from datetime import datetime
from typing import Optional

def parse_datas(df: pd.DataFrame) -> pd.DataFrame:
    """
    Garante que date_time e clear_date sejam datetime (timezone-naive).
    """
    for col in ["date_time", "clear_date"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df

def calcular_duracao(df: pd.DataFrame, agora: Optional[datetime] = None) -> pd.DataFrame:
    """
    Calcula a duração do alarme em horas (float), considerando clear_date nulo como 'agora'.
    """
    if agora is None:
        agora = datetime.now()
    df = df.copy()
    fim = df["clear_date"].fillna(agora)
    df["duracao_horas"] = (fim - df["date_time"]).dt.total_seconds() / 3600.0
    df["duracao_horas"] = df["duracao_horas"].clip(lower=0)
    return df

def enriquecer_severidade(df: pd.DataFrame, severidades: pd.DataFrame) -> pd.DataFrame:
    """
    Faz join para adicionar colunas de severidade: severity_name, severity_color, severity_level.
    """
    mapa = severidades.rename(columns={
        "id": "alarm_severity_id",
        "name": "severity_name",
        "color": "severity_color",
        "level": "severity_level"
    })
    out = df.merge(mapa, on="alarm_severity_id", how="left")
    return out

def adicionar_nome_usina(df: pd.DataFrame, usina_id: int, usina_nome: str) -> pd.DataFrame:
    df = df.copy()
    df["usina_id"] = usina_id
    df["usina_nome"] = usina_nome
    # Se a coluna power_station_id existir mas vier nula ou diferente, padroniza para usina_id informado
    if "power_station_id" in df.columns:
        df["power_station_id"] = usina_id
    return df