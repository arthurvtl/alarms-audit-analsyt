# consultas.py
"""
Consultas ao banco: listar usinas, listar meses disponíveis (tabelas alarm_<id>_<ano>_<mes>),
e buscar dados de alarmes por usina e período (com filtro de severidade).
"""

from sqlalchemy import text
import pandas as pd
from typing import List, Tuple, Optional

PUBLIC_SCHEMA = "public"

def listar_usinas(engine) -> pd.DataFrame:
    """
    Retorna DataFrame com colunas: id, name da tabela power_station.
    """
    sql = text('SELECT id, name FROM "power_station" ORDER BY name ASC')
    with engine.connect() as conn:
        df = pd.read_sql(sql, conn)
    return df

def listar_tabelas_alarm_por_usina(engine, usina_id: int, schema: str = PUBLIC_SCHEMA) -> pd.DataFrame:
    """
    Lista tabelas public.alarm_<USINAID>_<ANO>_<MES> para a usina.
    Retorna colunas: tabela, ano, mes, ym (YYYY-MM), ym_ord (int YYYYMM), deduplicadas por ym.
    """
    like_pat = f"alarm_{usina_id}_%"
    sql = text(
        """
        SELECT DISTINCT table_name
        FROM information_schema.tables
        WHERE table_schema = :schema AND table_name LIKE :like_pat
        ORDER BY table_name
        """
    )
    with engine.connect() as conn:
        raw = pd.read_sql(sql, conn, params={"schema": schema, "like_pat": like_pat})

    if raw.empty:
        return pd.DataFrame(columns=["tabela", "ano", "mes", "ym", "ym_ord"])

    def extrair(nome: str) -> Tuple[Optional[int], Optional[int]]:
        partes = nome.split("_")
        if len(partes) != 4:
            return None, None
        try:
            ano = int(partes[2]); mes = int(partes[3])
            if 1 <= mes <= 12 and 2000 <= ano <= 2099:
                return ano, mes
            return None, None
        except Exception:
            return None, None

    raw["ano"], raw["mes"] = zip(*raw["table_name"].apply(extrair))
    df = raw.dropna(subset=["ano", "mes"]).copy()
    if df.empty:
        return pd.DataFrame(columns=["tabela", "ano", "mes", "ym", "ym_ord"])

    df["tabela"] = df["table_name"]
    df["ym"] = df.apply(lambda r: f"{int(r['ano']):04d}-{int(r['mes']):02d}", axis=1)
    df["ym_ord"] = df.apply(lambda r: int(f"{int(r['ano']):04d}{int(r['mes']):02d}"), axis=1)

    # Remover duplicados de ym e ordenar
    df = df.sort_values("ym_ord").drop_duplicates(subset=["ym"], keep="first")

    return df[["tabela", "ano", "mes", "ym", "ym_ord"]]

def meses_disponiveis(engine, usina_id: int) -> pd.DataFrame:
    """
    Retorna DataFrame com colunas: ym (YYYY-MM), ano, mes, tabela, ym_ord para a usina.
    """
    return listar_tabelas_alarm_por_usina(engine, usina_id)

def tabelas_por_mes_labels(engine, usina_id: int, labels_ym: List[str]) -> List[str]:
    """
    Recebe labels 'YYYY-MM' e retorna os nomes das tabelas existentes correspondentes.
    """
    disp = meses_disponiveis(engine, usina_id)
    if disp.empty:
        return []
    alvo = disp[disp["ym"].isin(sorted(set(labels_ym)))]
    return alvo.sort_values("ym_ord")["tabela"].tolist()

def tabelas_por_intervalo_labels(engine, usina_id: int, ym_ini: str, ym_fim: str) -> List[str]:
    """
    Recebe um intervalo por labels 'YYYY-MM' e retorna somente as tabelas dentro
    do intervalo que EXISTEM no banco (meses faltantes são automaticamente ignorados).
    """
    disp = meses_disponiveis(engine, usina_id)
    if disp.empty:
        return []
    def ym_to_ord(ym: str) -> int:
        a, m = ym.split("-")
        return int(f"{int(a):04d}{int(m):02d}")
    o0, o1 = ym_to_ord(ym_ini), ym_to_ord(ym_fim)
    if o1 < o0:
        o0, o1 = o1, o0
    dentro = disp[(disp["ym_ord"] >= o0) & (disp["ym_ord"] <= o1)].sort_values("ym_ord")
    return dentro["tabela"].tolist()

def buscar_alarmes(engine, usina_id: int, tabelas: List[str], severidades_ids: Optional[List[int]] = None) -> pd.DataFrame:
    """
    Busca os alarmes nas tabelas listadas para a usina.
    Aplica filtro de severidades (lista de IDs) se fornecido.
    Retorna DataFrame unificado com colunas padronizadas.
    """
    frames = []
    if not tabelas:
        return pd.DataFrame(columns=[
            "id","tele_object_id","alarm_severity_id","date_time","clear_date",
            "description","power_station_id","equipment_id","__tabela_origem"
        ])

    with engine.connect() as conn:
        for tabela in tabelas:
            where = "power_station_id = :usina_id"
            params = {"usina_id": usina_id}
            if severidades_ids and len(severidades_ids) > 0:
                where += " AND alarm_severity_id = ANY(:sev)"
                params["sev"] = severidades_ids

            sql = text(f"""
                SELECT id, tele_object_id, alarm_severity_id, date_time, clear_date,
                       description, power_station_id, equipment_id
                FROM "{PUBLIC_SCHEMA}"."{tabela}"
                WHERE {where}
            """)
            df = pd.read_sql(sql, conn, params=params)
            df["__tabela_origem"] = tabela
            frames.append(df)

    if not frames:
        return pd.DataFrame(columns=[
            "id","tele_object_id","alarm_severity_id","date_time","clear_date",
            "description","power_station_id","equipment_id","__tabela_origem"
        ])

    return pd.concat(frames, ignore_index=True)

def carregar_severidades(engine) -> pd.DataFrame:
    """
    Carrega a tabela alarm_severity com colunas: id, name, color, level.
    """
    sql = text('SELECT id, name, color, level FROM "alarm_severity" ORDER BY level DESC')
    with engine.connect() as conn:
        df = pd.read_sql(sql, conn)
    return df

def listar_tabelas_alarm_por_usina(engine, usina_id: int, schema: str = PUBLIC_SCHEMA) -> pd.DataFrame:
    like_pat = f"alarm_{usina_id}_%"
    sql = text(
        """
        SELECT DISTINCT table_name
        FROM information_schema.tables
        WHERE table_schema = :schema AND table_name LIKE :like_pat
        ORDER BY table_name
        """
    )
    with engine.connect() as conn:
        raw = pd.read_sql(sql, conn, params={"schema": schema, "like_pat": like_pat})

    if raw.empty:
        return pd.DataFrame(columns=["tabela", "ano", "mes", "ym", "ym_ord"])

    def extrair(nome: str):
        partes = nome.split("_")
        if len(partes) != 4:
            return None, None
        try:
            ano = int(partes[2]); mes = int(partes[3])
            if 1 <= mes <= 12 and 2000 <= ano <= 2099:
                return ano, mes
            return None, None
        except Exception:
            return None, None

    raw["ano"], raw["mes"] = zip(*raw["table_name"].apply(extrair))
    df = raw.dropna(subset=["ano", "mes"]).copy()
    if df.empty:
        return pd.DataFrame(columns=["tabela", "ano", "mes", "ym", "ym_ord"])

    df["tabela"] = df["table_name"]
    df["ym"] = df.apply(lambda r: f"{int(r['ano']):04d}-{int(r['mes']):02d}", axis=1)
    df["ym_ord"] = df.apply(lambda r: int(f"{int(r['ano']):04d}{int(r['mes']):02d}"), axis=1)

    # Remover meses repetidos
    df = df.sort_values("ym_ord").drop_duplicates(subset=["ym"], keep="first")
    return df[["tabela", "ano", "mes", "ym", "ym_ord"]]

def buscar_alarmes(engine, usina_id: int, tabelas: List[str], severidades_ids: Optional[List[int]] = None) -> pd.DataFrame:
    """
    Busca nas tabelas alarm_<usina_id>_<ano>_<mes>.
    IMPORTANTE: não filtra por power_station_id; a usina já é definida pelo nome da tabela.
    """
    frames = []
    if not tabelas:
        return pd.DataFrame(columns=[
            "id","tele_object_id","alarm_severity_id","date_time","clear_date",
            "description","power_station_id","equipment_id","__tabela_origem"
        ])

    with engine.connect() as conn:
        for tabela in tabelas:
            where = "1=1"
            params = {}
            if severidades_ids and len(severidades_ids) > 0:
                where += " AND alarm_severity_id = ANY(:sev)"
                params["sev"] = severidades_ids

            sql = text(f"""
                SELECT id, tele_object_id, alarm_severity_id, date_time, clear_date,
                       description, power_station_id, equipment_id
                FROM "{PUBLIC_SCHEMA}"."{tabela}"
                WHERE {where}
            """)
            df = pd.read_sql(sql, conn, params=params)
            df["__tabela_origem"] = tabela
            frames.append(df)

    if not frames:
        return pd.DataFrame(columns=[
            "id","tele_object_id","alarm_severity_id","date_time","clear_date",
            "description","power_station_id","equipment_id","__tabela_origem"
        ])
    return pd.concat(frames, ignore_index=True)