"""Backend Azure SQL Server: resultados del motor (catalogo, batches, alertas, snapshots)
en SQL Server; pozos y telemetria se siguen leyendo del origen Databricks.

Escritura masiva: staging en tabla temporal (#s) con fast_executemany + MERGE T-SQL.
"""
from __future__ import annotations

import json
import math
import re
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Optional

import pandas as pd

from ..config import RAIZ, Settings
from ..models import AlertaGenerada, EjecucionBatch, Regla, Variable
from .base import ESTADOS_ALERTA, Repositorio
from .databricks import TIPOS, _ident
from .serializacion import (alerta_a_fila, batch_a_fila, fila_a_variable, filas_a_reglas,
                            regla_a_filas, serializar, variable_a_fila)

CLAVES = {
    "variable": ["id_variable"],
    "regla": ["id_regla"],
    "condicion_regla": ["id_regla", "id_cond"],
    "accion_regla": ["id_accion"],
    "ejecucion_batch": ["id_ejecucion_batch"],
    "alerta_generada": ["id_alerta"],
    "regla_snapshot": ["ref_snapshot"],
}


def _py(v: Any) -> Any:
    """Valor apto para pyodbc (sin NaN/NaT, sin tipos numpy/pandas)."""
    if v is None:
        return None
    if isinstance(v, float) and math.isnan(v):
        return None
    if isinstance(v, pd.Timestamp):
        return None if pd.isna(v) else v.to_pydatetime().replace(tzinfo=None)
    if v is pd.NaT:
        return None
    if hasattr(v, "item") and not isinstance(v, (str, bytes)):  # numpy escalares
        v = v.item()
        return None if isinstance(v, float) and math.isnan(v) else v
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False, default=str)
    return v


def sentencias_ddl(texto: str, esquema: str) -> list[str]:
    texto = texto.replace("${esquema}", _ident(esquema))
    bloques = re.split(r"^\s*GO\s*$", texto, flags=re.MULTILINE | re.IGNORECASE)
    out = []
    for b in bloques:
        b = "\n".join(l for l in b.splitlines() if not l.strip().startswith("--")).strip().rstrip(";")
        if b:
            out.append(b)
    return out


class RepositorioSqlServer(Repositorio):
    def __init__(self, settings: Settings, origen: Optional[Repositorio] = None):
        self.s = settings
        faltan = [k for k in ("sql_server", "sql_database", "sql_user", "sql_password") if not getattr(settings, k)]
        if faltan:
            raise RuntimeError(f"Faltan datos de SQL Server en .env: {', '.join('WELLIX_' + k.upper() for k in faltan)}")
        self._origen = origen

    # ------------------------------------------------------------- conexion
    @property
    def origen(self) -> Repositorio:
        if self._origen is None:
            from .databricks import RepositorioDatabricks
            self._origen = RepositorioDatabricks(self.s)
            if self.s.bes_sql_database:
                from .bes import OrigenBesSqlServer, OrigenCompuesto
                self._origen = OrigenCompuesto(self._origen, OrigenBesSqlServer(self.s, maestro=self._origen))
        return self._origen

    def _cadena(self) -> str:
        s = self.s
        pwd = s.sql_password.replace("}", "}}")
        return (f"DRIVER={{{s.sql_driver}}};SERVER={s.sql_server};DATABASE={s.sql_database};"
                f"UID={s.sql_user};PWD={{{pwd}}};Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30")

    @contextmanager
    def _cursor(self):
        import pyodbc  # dependencia opcional

        cn = pyodbc.connect(self._cadena(), autocommit=False)
        try:
            cur = cn.cursor()
            yield cur
            cn.commit()
        except Exception:
            cn.rollback()
            raise
        finally:
            cn.close()

    def _t(self, nombre: str) -> str:
        return f"{_ident(self.s.sql_esquema)}.{_ident(nombre)}"

    @staticmethod
    def _filas(cur) -> list[dict[str, Any]]:
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    def _consultar(self, sql: str, params: tuple = ()) -> list[dict[str, Any]]:
        with self._cursor() as cur:
            cur.execute(sql, params)
            return self._filas(cur)

    def _upsert(self, cur, tabla: str, filas: list[dict], actualizar: Optional[list[str]] = None) -> int:
        """MERGE por clave. actualizar=None: todas las columnas no clave. Devuelve filas insertadas."""
        if not filas:
            return 0
        cols, claves = list(TIPOS[tabla]), CLAVES[tabla]
        actualizar = [c for c in cols if c not in claves] if actualizar is None else actualizar
        lista = ", ".join(cols)
        cur.execute(f"IF OBJECT_ID('tempdb..#s') IS NOT NULL DROP TABLE #s; "
                    f"SELECT TOP 0 {lista} INTO #s FROM {self._t(tabla)}")
        valores = [tuple(_py(f.get(c)) for c in cols) for f in filas]
        import pyodbc

        # Texto siempre como NVARCHAR(MAX): sin esto se pierde Unicode (≥ -> =) y se trunca.
        cur.setinputsizes([(pyodbc.SQL_WVARCHAR, 0, 0) if TIPOS[tabla][c] == "STRING" else None for c in cols])
        # fast_executemany no soporta bien NVARCHAR(MAX) con textos largos.
        largo = any(isinstance(v, str) and len(v) > 1000 for fila in valores for v in fila)
        cur.fast_executemany = not largo
        cur.executemany(f"INSERT INTO #s ({lista}) VALUES ({', '.join('?' * len(cols))})", valores)
        cur.fast_executemany = False
        on = " AND ".join(f"t.{c} = s.{c}" for c in claves)
        upd = f"WHEN MATCHED THEN UPDATE SET {', '.join(f't.{c} = s.{c}' for c in actualizar)} " if actualizar else ""
        cur.execute(
            f"MERGE {self._t(tabla)} WITH (HOLDLOCK) AS t USING #s AS s ON {on} {upd}"
            f"WHEN NOT MATCHED THEN INSERT ({lista}) VALUES ({', '.join('s.' + c for c in cols)}) "
            f"OUTPUT $action;"
        )
        nuevas = sum(1 for (accion,) in cur.fetchall() if accion == "INSERT")
        cur.execute("DROP TABLE #s")
        return nuevas

    # ---------------------------------------------------------------- setup
    def inicializar(self) -> None:
        ddl = (RAIZ / "sql" / "ddl_sqlserver.sql").read_text(encoding="utf-8")
        with self._cursor() as cur:
            for st in sentencias_ddl(ddl, self.s.sql_esquema):
                cur.execute(st)

    # --------------------------------------------------------------- origen
    def obtener_pozos(self):
        return self.origen.obtener_pozos()

    def leer_telemetria(self, ids_pozos, desde, hasta, variables=None):
        return self.origen.leer_telemetria(ids_pozos, desde, hasta, variables)

    # -------------------------------------------------------------- catalogo
    def guardar_catalogo(self, variables: dict[str, Variable], reglas: dict[str, Regla]) -> None:
        rs, cs, acs = [], [], []
        for r in reglas.values():
            a, b, c = regla_a_filas(r)
            rs.append(a); cs.extend(b); acs.extend(c)
        # MERGE (no DELETE) en variable/regla/accion: las alertas y acciones tomadas las referencian.
        with self._cursor() as cur:
            self._upsert(cur, "variable", [variable_a_fila(v) for v in variables.values()])
            self._upsert(cur, "regla", rs)
            cur.execute(f"DELETE FROM {self._t('condicion_regla')}")
            self._upsert(cur, "condicion_regla", cs)
            self._upsert(cur, "accion_regla", acs)

    def cargar_catalogo(self):
        with self._cursor() as cur:
            datos = {}
            for t in ("variable", "regla", "condicion_regla", "accion_regla"):
                cur.execute(f"SELECT * FROM {self._t(t)}")
                datos[t] = self._filas(cur)
        if not datos["regla"]:
            raise FileNotFoundError("Catálogo no inicializado en SQL Server: ejecutar 'wellix cargar-catalogo'")
        variables = {f["id_variable"]: fila_a_variable(f) for f in datos["variable"]}
        return variables, filas_a_reglas(datos["regla"], datos["condicion_regla"], datos["accion_regla"])

    def guardar_snapshot(self, ref: str, contenido: dict) -> None:
        # Las reglas evaluadas deben existir en `regla` (FK de alerta_generada) aunque
        # el catalogo se lea del Excel: se sincronizan aca sin borrar nada.
        reglas = [x["regla"] for x in contenido.get("reglas", []) if isinstance(x, dict) and x.get("regla")]
        with self._cursor() as cur:
            self._upsert(cur, "regla", reglas)
            self._upsert(cur, "regla_snapshot", [{
                "ref_snapshot": ref, "fecha": datetime.now(),
                "contenido": json.dumps(serializar(contenido), ensure_ascii=False),
            }], actualizar=[])

    # ------------------------------------------------------------ resultados
    def guardar_batch(self, batch: EjecucionBatch) -> None:
        fila = batch_a_fila(batch)
        if fila.get("log_errores"):
            fila["log_errores"] = str(fila["log_errores"])[:20000]
        with self._cursor() as cur:
            self._upsert(cur, "ejecucion_batch", [fila])

    def guardar_alertas(self, alertas: list[AlertaGenerada]) -> int:
        if not alertas:
            return 0
        with self._cursor() as cur:
            return self._upsert(cur, "alerta_generada", [alerta_a_fila(a) for a in alertas],
                                actualizar=["fecha_fin_evento"])

    def claves_alertas_activas(self) -> dict[tuple[str, str, str], set[str]]:
        out: dict[tuple[str, str, str], set[str]] = {}
        for f in self._consultar(
            f"SELECT id_pozo, id_regla, COALESCE(id_variable, '') AS id_variable, id_alerta "
            f"FROM {self._t('alerta_generada')} WHERE estado IN ('ACTIVA', 'RECONOCIDA')"
        ):
            out.setdefault((str(f["id_pozo"]), str(f["id_regla"]), str(f["id_variable"])), set()).add(str(f["id_alerta"]))
        return out

    def listar_alertas(self, filtros: dict[str, Any], limite: int = 500) -> list[dict[str, Any]]:
        permitidos = {"estado", "severidad", "id_regla", "id_pozo", "id_ejecucion_batch", "id_variable"}
        where, params = [], [int(limite)]
        for k, v in filtros.items():
            if k == "fecha_desde" and v is not None:
                where.append("fecha_inicio_evento >= ?")
                params.append(v)
                continue
            if k == "fecha_hasta" and v is not None:
                where.append("fecha_inicio_evento <= ?")
                params.append(v)
                continue
            if k in permitidos and v not in (None, "", "TODOS", "TODAS"):
                where.append(f"{k} = ?")
                params.append(str(v))
        q = f"SELECT TOP (?) * FROM {self._t('alerta_generada')}"
        if where:
            q += " WHERE " + " AND ".join(where)
        q += " ORDER BY fecha_inicio_evento DESC"
        return serializar(self._consultar(q, tuple(params)))

    def obtener_alerta(self, id_alerta: str) -> Optional[dict[str, Any]]:
        filas = self._consultar(f"SELECT * FROM {self._t('alerta_generada')} WHERE id_alerta = ?", (id_alerta,))
        return serializar(filas[0]) if filas else None

    def actualizar_estado_alerta(self, id_alerta, estado, usuario, notas) -> bool:
        if estado not in ESTADOS_ALERTA:
            raise ValueError(f"Estado inválido: {estado}")
        ahora = datetime.now()  # hora local de planta (el servidor Azure esta en UTC)
        sets, params = ["estado = ?"], [estado]
        if estado == "RECONOCIDA":
            sets += ["reconocida_por = ?", "fecha_reconocimiento = ?"]
            params += [usuario, ahora]
        if estado in ("RESUELTA", "FALSO_POSITIVO"):
            sets += ["fecha_resolucion = ?", "notas_resolucion = ?"]
            params += [ahora, notas]
        with self._cursor() as cur:
            cur.execute(f"UPDATE {self._t('alerta_generada')} SET {', '.join(sets)} WHERE id_alerta = ?",
                        (*params, id_alerta))
            return cur.rowcount > 0

    def listar_batches(self, limite: int = 50) -> list[dict[str, Any]]:
        return serializar(self._consultar(
            f"SELECT TOP (?) * FROM {self._t('ejecucion_batch')} ORDER BY fecha_inicio DESC", (int(limite),)))
