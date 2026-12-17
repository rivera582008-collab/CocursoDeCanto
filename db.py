import os
import re

def _traducir_sql_a_postgres(sql):
    s = sql.replace("dbo.", "")
    s = re.sub(r"\bISNULL\s*\(", "COALESCE(", s, flags=re.IGNORECASE)
    s = re.sub(r"\bSYSDATETIME\s*\(\s*\)", "CURRENT_TIMESTAMP", s, flags=re.IGNORECASE)
    s = s.replace("?", "%s")

    match_top = re.search(r"\bSELECT\s+TOP\s+(\d+)\s+", s, flags=re.IGNORECASE)
    if match_top:
        limite = match_top.group(1)
        s = re.sub(r"\bSELECT\s+TOP\s+\d+\s+", "SELECT ", s, count=1, flags=re.IGNORECASE)
        s = s.rstrip().rstrip(";") + f" LIMIT {limite}"

    return s

class _CursorPostgres:
    def __init__(self, cur):
        self._cur = cur

    def execute(self, sql, params=None):
        sql_pg = _traducir_sql_a_postgres(sql)
        if params is None:
            self._cur.execute(sql_pg)
        else:
            self._cur.execute(sql_pg, params)
        return self

    def fetchone(self):
        return self._cur.fetchone()

    def fetchall(self):
        return self._cur.fetchall()

    @property
    def rowcount(self):
        return self._cur.rowcount

class _ConexionPostgres:
    def __init__(self, conn):
        self._conn = conn

    def cursor(self):
        return _CursorPostgres(self._conn.cursor())

    def commit(self):
        self._conn.commit()

    def close(self):
        self._conn.close()

def conectar_bd():
    url_pg = os.environ.get("DATABASE_URL")
    if url_pg:
        import psycopg
        return _ConexionPostgres(psycopg.connect(url_pg))

    import pyodbc
    return pyodbc.connect(
        "DRIVER={ODBC Driver 17 for SQL Server};"
        "SERVER=.\\SQLEXPRESS;"
        "DATABASE=ConcursoDeanto;"
        "Trusted_Connection=yes;"
    )
