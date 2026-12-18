"""Repositorio Databricks via databricks-sql-connector (SQL Warehouse)."""
from __future__ import annotations

import json
import logging
import re
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Optional

import pandas as pd

from ..config import RAIZ, Settings
from ..models import AlertaGenerada, EjecucionBatch, Pozo, Regla, Variable
from .base import ESTADOS_ALERTA, Repositorio, normalizar_telemetria
from .serializacion import (alerta_a_fila, batch_a_fila, fila_a_variable, filas_a_reglas,
                            regla_a_filas, serializar, variable_a_fila)

log = logging.getLogger(__name__)
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*){0,2}$|^`[^`]+`$")

TIPOS = {
    "variable": {
        "id_variable": "STRING", "sistema": "STRING", "nombre_variable": "STRING", "unidad": "STRING",
        "prioridad": "INT", "valor_maximo": "DOUBLE", "valor_minimo": "DOUBLE", "tipo_dato": "STRING",
        "fuente": "STRING", "disponible": "BOOLEAN", "frecuencia": "STRING", "agrupacion": "STRING",
        "detalle": "STRING", "disponibilidad": "STRING",
    },
    "regla": {
        "id_regla": "STRING", "codigo_regla": "STRING", "nombre": "STRING", "descripcion": "STRING",
        "sistema": "STRING", "categoria": "STRING", "tipo_regla": "STRING", "condicion_texto": "STRING",
        "ventana_texto": "STRING", "accion_recomendada": "STRING", "estado": "STRING", "id_version_regla": "STRING",
    },
    "condicion_regla": {
        "id_cond": "INT", "id_regla": "STRING", "orden": "INT", "id_variable": "STRING",
        "nombre_variable": "STRING", "tipo_condicion": "STRING", "direccion": "STRING", "operador": "STRING",
        "ventana_min": "DOUBLE", "tipo_ventana": "STRING", "operador_logico": "STRING", "valor_umbral": "DOUBLE",
        "pct_cambio": "DOUBLE", "pct_setpoint": "DOUBLE", "pct_tolerancia": "DOUBLE",
        "id_variable_setpoint": "STRING", "ventana_referencia_min": "DOUBLE", "ventana_texto": "STRING",
    },
    "accion_regla": {
        "id_accion": "STRING", "id_regla": "STRING", "tipo_accion": "STRING", "severidad": "STRING",
        "canal_notificacion": "STRING", "destinatario": "STRING",
    },
    "ejecucion_batch": {
        "id_ejecucion_batch": "STRING", "fecha_inicio": "TIMESTAMP", "fecha_fin": "TIMESTAMP", "estado": "STRING",
        "total_reglas": "INT", "total_pozos": "INT", "alertas_generadas": "INT", "ref_snapshot_reglas": "STRING",
        "ventana_datos_desde": "TIMESTAMP", "ventana_datos_hasta": "TIMESTAMP", "ejecutado_por": "STRING",
        "log_errores": "STRING",
    },
    "alerta_generada": {
        "id_alerta": "STRING", "id_regla": "STRING", "id_version_regla": "STRING", "id_ejecucion_batch": "STRING",
        "id_pozo": "STRING", "id_variable": "STRING", "severidad": "STRING", "condiciones_disparadas": "STRING",
        "fecha_generacion": "TIMESTAMP", "fecha_inicio_evento": "TIMESTAMP", "fecha_fin_evento": "TIMESTAMP",
        "estado": "STRING", "reconocida_por": "STRING", "fecha_reconocimiento": "TIMESTAMP",
        "fecha_resolucion": "TIMESTAMP", "notas_resolucion": "STRING",
    },
    "regla_snapshot": {"ref_snapshot": "STRING", "fecha": "TIMESTAMP", "contenido": "STRING"},
}


def _ident(nombre: str) -> str:
    if not _IDENT.match(nombre or ""):
        raise ValueError(f"Identificador SQL inválido: {nombre!r}")
    return nombre


class RepositorioDatabricks(Repositorio):
    LOTE = 200  # filas por INSERT/MERGE

    def __init__(self, settings: Settings):
        self.s = settings
        self._tags: dict[str, str] = {}
        requeridos = ["databricks_host", "databricks_http_path"]
        if self._auth() == "token":
            requeridos.append("databricks_token")
        faltan = [k for k in requeridos if not getattr(settings, k)]
        if faltan:
            raise RuntimeError(f"Faltan credenciales Databricks en .env: {', '.join(faltan)}")

    def _auth(self) -> str:
        modo = (self.s.databricks_auth or "").lower()
        return modo or ("token" if self.s.databricks_token else "oauth")

    def _parametros_conexion(self) -> dict:
        base = {"server_hostname": self.s.databricks_host, "http_path": self.s.databricks_http_path}
        if self._auth() == "token":
            return {**base, "access_token": self.s.databricks_token}
        # OAuth U2M: login interactivo en el navegador la primera vez; el token
        # (con refresh) queda cacheado en disco para las siguientes conexiones.
        from databricks.sql.experimental.oauth_persistence import DevOnlyFilePersistence

        cache = Path(self.s.databricks_oauth_cache)
        cache.parent.mkdir(parents=True, exist_ok=True)
        return {**base, "auth_type": "databricks-oauth",
                "experimental_oauth_persistence": DevOnlyFilePersistence(str(cache))}

    # -------------------------------------------------------------- conexion
    @contextmanager
    def _cursor(self):
        from databricks import sql  # import diferido: dependencia opcional

        with sql.connect(**self._parametros_conexion()) as conn:
            with conn.cursor() as cur:
                yield cur

    def _t(self, nombre: str) -> str:
        return _ident(self.s.tabla(nombre))

    def _query_df(self, sql_txt: str, params: Optional[dict] = None) -> pd.DataFrame:
        with self._cursor() as cur:
            cur.execute(sql_txt, params or {})
            try:
                return cur.fetchall_arrow().to_pandas()
            except AttributeError:
                cols = [d[0] for d in cur.description]
                return pd.DataFrame(cur.fetchall(), columns=cols)

    def _exec(self, sql_txt: str, params: Optional[dict] = None, cur=None) -> None:
        if cur is not None:
            cur.execute(sql_txt, params or {})
            return
        with self._cursor() as c:
            c.execute(sql_txt, params or {})

    def _valores(self, tabla: str, filas: list[dict]) -> tuple[str, dict, list[str]]:
        tipos = TIPOS[tabla]
        cols = list(tipos)
        params, renglones = {}, []
        for i, f in enumerate(filas):
            celdas = []
            for c in cols:
                clave = f"p{i}_{c}"
                v = f.get(c)
                if isinstance(v, float) and v != v:  # NaN
                    v = None
                params[clave] = v
                celdas.append(f"CAST(:{clave} AS {tipos[c]})")
            renglones.append("(" + ", ".join(celdas) + ")")
        return ",\n".join(renglones), params, cols

    def _insertar(self, tabla: str, filas: list[dict], cur) -> None:
        for i in range(0, len(filas), self.LOTE):
            valores, params, cols = self._valores(tabla, filas[i:i + self.LOTE])
            self._exec(f"INSERT INTO {self._t(tabla)} ({', '.join(cols)}) VALUES {valores}", params, cur)

    # ---------------------------------------------------------------- setup
    def inicializar(self) -> None:
        ddl = (RAIZ / "sql" / "ddl_databricks.sql").read_text(encoding="utf-8")
        ddl = ddl.replace("${catalogo}", _ident(self.s.catalogo)).replace("${esquema}", _ident(self.s.esquema))
        sentencias = [x.strip() for x in re.sub(r"--[^\n]*", "", ddl).split(";") if x.strip()]
        with self._cursor() as cur:
            for st in sentencias:
                cur.execute(st)

    # --------------------------------------------------------------- origen
    def obtener_pozos(self) -> list[Pozo]:
        s = self.s
        if s.pozos_sql:
            df = self._query_df(Path(s.pozos_sql).read_text(encoding="utf-8"))
            col_id, col_sis, col_nom = "id_pozo", "sistema", "nombre"
        else:
            df = self._query_df(f"SELECT * FROM {_ident(s.tabla_pozos)}")
            col_id, col_sis, col_nom = s.col_pozo_id, s.col_pozo_sistema, s.col_pozo_nombre
        df = df.astype(object).where(df.notna(), None)
        out = []
        for f in df.to_dict("records"):
            out.append(Pozo(
                id_pozo=str(f[col_id]),
                sistema=str(f.get(col_sis) or ""),
                nombre=str(f.get(col_nom) or f[col_id]),
                atributos={k: v for k, v in f.items() if k not in (col_id, col_sis, col_nom)},
            ))
        self._tags = {p.id_pozo: str(p.atributos["tag"]) for p in out if p.atributos.get("tag")}
        self._sistemas = {p.id_pozo: p.sistema for p in out}
        return out

    # ---------------------------------------------------- helpers de tiempo
    def _a_origen(self, t) -> datetime:
        """Fecha naive (hora local de planta) -> datetime con zona para el warehouse."""
        ts = pd.Timestamp(t)
        if ts.tzinfo is None:
            ts = ts.tz_localize(self.s.zona_horaria)
        return ts.to_pydatetime()

    def _a_local(self, df: pd.DataFrame) -> pd.DataFrame:
        if not df.empty and "timestamp" in df:
            ts = pd.to_datetime(df["timestamp"])
            if ts.dt.tz is not None:
                df = df.assign(timestamp=ts.dt.tz_convert(self.s.zona_horaria).dt.tz_localize(None))
        return df

    def _paso_seg(self, ids: Optional[list[str]] = None) -> int:
        """Paso de agregacion en origen: el menor de la grilla de los sistemas pedidos."""
        from ..config import ParametrosReglas
        from ..models import normalizar_sistema

        params = ParametrosReglas.cargar(self.s.ruta_parametros)
        sistemas = {normalizar_sistema(getattr(self, "_sistemas", {}).get(i, "")) for i in (ids or [])} or {None}
        pasos = []
        for sis in sistemas:
            f = params.frecuencia_grilla(sis or None)
            pasos.append(60 if f == "auto" else max(60, int(pd.Timedelta(f).total_seconds())))
        return min(pasos)

    def _telemetria_plantilla(self, ids: list[str], desde, hasta, variables) -> pd.DataFrame:
        if not getattr(self, "_tags", None) or any(i not in self._tags for i in ids):
            self.obtener_pozos()
        claves = {self._tags.get(i, i): i for i in ids}
        params: dict[str, Any] = {"desde": self._a_origen(desde), "hasta": self._a_origen(hasta)}
        marcas = []
        for n, c in enumerate(claves):
            params[f"tg{n}"] = c
            marcas.append(f":tg{n}")
        q = (Path(self.s.telemetria_sql).read_text(encoding="utf-8")
             .replace("{tags}", ", ".join(marcas)).replace("{paso_seg}", str(self._paso_seg(ids))))
        df = self._query_df(q, params)
        if "id_pozo" not in df.columns:
            df["id_pozo"] = df["tag"].map(claves)
        df = normalizar_telemetria(self._a_local(df))
        if variables:
            df = df[df["id_variable"].isin(set(variables))]
        return df

    def leer_telemetria(self, ids_pozos, desde, hasta, variables=None) -> pd.DataFrame:
        s = self.s
        ids = [str(i) for i in ids_pozos]
        if not ids:
            return normalizar_telemetria(None)
        if s.telemetria_sql:
            return self._telemetria_plantilla(ids, desde, hasta, variables)
        params: dict[str, Any] = {"desde": pd.Timestamp(desde).to_pydatetime(), "hasta": pd.Timestamp(hasta).to_pydatetime()}
        marcas = []
        for i, v in enumerate(ids):
            params[f"pz{i}"] = v
            marcas.append(f":pz{i}")
        filtro_var = ""
        if variables:
            mv = []
            for i, v in enumerate(sorted(set(variables))):
                params[f"vr{i}"] = v
                mv.append(f":vr{i}")
            filtro_var = f" AND {_ident(s.col_tel_variable)} IN ({', '.join(mv)})"
        q = (
            f"SELECT CAST({_ident(s.col_tel_pozo)} AS STRING) AS id_pozo, "
            f"CAST({_ident(s.col_tel_ts)} AS TIMESTAMP) AS timestamp, "
            f"CAST({_ident(s.col_tel_variable)} AS STRING) AS id_variable, "
            f"CAST({_ident(s.col_tel_valor)} AS DOUBLE) AS valor "
            f"FROM {_ident(s.tabla_telemetria)} "
            f"WHERE CAST({_ident(s.col_tel_pozo)} AS STRING) IN ({', '.join(marcas)}) "
            f"AND {_ident(s.col_tel_ts)} BETWEEN :desde AND :hasta{filtro_var}"
        )
        return normalizar_telemetria(self._a_local(self._query_df(q, params)))

    # -------------------------------------------------------------- catalogo
    def guardar_catalogo(self, variables: dict[str, Variable], reglas: dict[str, Regla]) -> None:
        rs, cs, acs = [], [], []
        for r in reglas.values():
            a, b, c = regla_a_filas(r)
            rs.append(a); cs.extend(b); acs.extend(c)
        with self._cursor() as cur:
            for tabla, filas in (("variable", [variable_a_fila(v) for v in variables.values()]),
                                 ("regla", rs), ("condicion_regla", cs), ("accion_regla", acs)):
                self._exec(f"DELETE FROM {self._t(tabla)}", cur=cur)
                self._insertar(tabla, filas, cur)

    def cargar_catalogo(self):
        vs = self._query_df(f"SELECT * FROM {self._t('variable')}").to_dict("records")
        rs = self._query_df(f"SELECT * FROM {self._t('regla')}").to_dict("records")
        cs = self._query_df(f"SELECT * FROM {self._t('condicion_regla')}").to_dict("records")
        acs = self._query_df(f"SELECT * FROM {self._t('accion_regla')}").to_dict("records")
        limpiar = lambda filas: [{k: (None if isinstance(v, float) and v != v else v) for k, v in f.items()} for f in filas]
        variables = {f["id_variable"]: fila_a_variable(f) for f in limpiar(vs)}
        return variables, filas_a_reglas(limpiar(rs), limpiar(cs), limpiar(acs))

    def guardar_snapshot(self, ref: str, contenido: dict) -> None:
        with self._cursor() as cur:
            self._insertar("regla_snapshot", [{"ref_snapshot": ref, "fecha": datetime.now(),
                                                "contenido": json.dumps(serializar(contenido), ensure_ascii=False)}], cur)

    # ------------------------------------------------------------ resultados
    def guardar_batch(self, batch: EjecucionBatch) -> None:
        valores, params, cols = self._valores("ejecucion_batch", [batch_a_fila(batch)])
        set_cols = ", ".join(f"t.{c} = s.{c}" for c in cols if c != "id_ejecucion_batch")
        self._exec(
            f"MERGE INTO {self._t('ejecucion_batch')} t USING (SELECT * FROM VALUES {valores} AS s({', '.join(cols)})) s "
            f"ON t.id_ejecucion_batch = s.id_ejecucion_batch "
            f"WHEN MATCHED THEN UPDATE SET {set_cols} WHEN NOT MATCHED THEN INSERT *",
            params,
        )

    def guardar_alertas(self, alertas: list[AlertaGenerada]) -> int:
        if not alertas:
            return 0
        filas = [alerta_a_fila(a) for a in alertas]
        nuevas = 0
        with self._cursor() as cur:
            for i in range(0, len(filas), self.LOTE):
                lote = filas[i:i + self.LOTE]
                ids = {f"id{j}": f["id_alerta"] for j, f in enumerate(lote)}
                cur.execute(f"SELECT id_alerta FROM {self._t('alerta_generada')} WHERE id_alerta IN "
                            f"({', '.join(':' + k for k in ids)})", ids)
                existentes = {r[0] for r in cur.fetchall()}
                nuevas += sum(1 for f in lote if f["id_alerta"] not in existentes)
                valores, params, cols = self._valores("alerta_generada", lote)
                cur.execute(
                    f"MERGE INTO {self._t('alerta_generada')} t USING (SELECT * FROM VALUES {valores} AS s({', '.join(cols)})) s "
                    f"ON t.id_alerta = s.id_alerta "
                    f"WHEN MATCHED THEN UPDATE SET t.fecha_fin_evento = s.fecha_fin_evento "
                    f"WHEN NOT MATCHED THEN INSERT *",
                    params,
                )
        return nuevas

    def claves_alertas_activas(self) -> dict[tuple[str, str, str], set[str]]:
        df = self._query_df(
            f"SELECT id_pozo, id_regla, COALESCE(id_variable, '') AS id_variable, id_alerta "
            f"FROM {self._t('alerta_generada')} WHERE estado IN ('ACTIVA', 'RECONOCIDA')"
        )
        out: dict[tuple[str, str, str], set[str]] = {}
        for p, r, v, i in df.itertuples(index=False):
            out.setdefault((str(p), str(r), str(v)), set()).add(str(i))
        return out

    def listar_alertas(self, filtros: dict[str, Any], limite: int = 500) -> list[dict[str, Any]]:
        permitidos = {"estado", "severidad", "id_regla", "id_pozo", "id_ejecucion_batch"}
        where, params = [], {"limite": int(limite)}
        for k, v in filtros.items():
            if k == "fecha_desde" and v is not None:
                where.append("fecha_inicio_evento >= :fecha_desde")
                params[k] = v
                continue
            if k == "fecha_hasta" and v is not None:
                where.append("fecha_inicio_evento <= :fecha_hasta")
                params[k] = v
                continue
            if k in permitidos and v not in (None, "", "TODOS", "TODAS"):
                where.append(f"{k} = :{k}")
                params[k] = v
        q = f"SELECT * FROM {self._t('alerta_generada')}"
        if where:
            q += " WHERE " + " AND ".join(where)
        q += " ORDER BY fecha_inicio_evento DESC LIMIT :limite"
        df = self._query_df(q, params)
        return serializar(df.astype(object).where(df.notna(), None).to_dict("records"))

    def obtener_alerta(self, id_alerta: str) -> Optional[dict[str, Any]]:
        df = self._query_df(f"SELECT * FROM {self._t('alerta_generada')} WHERE id_alerta = :id", {"id": id_alerta})
        if df.empty:
            return None
        return serializar(df.astype(object).where(df.notna(), None).to_dict("records")[0])

    def actualizar_estado_alerta(self, id_alerta, estado, usuario, notas) -> bool:
        if estado not in ESTADOS_ALERTA:
            raise ValueError(f"Estado inválido: {estado}")
        sets = ["estado = :estado"]
        params = {"id": id_alerta, "estado": estado}
        if estado == "RECONOCIDA":
            sets += ["reconocida_por = :usuario", "fecha_reconocimiento = current_timestamp()"]
            params["usuario"] = usuario
        if estado in ("RESUELTA", "FALSO_POSITIVO"):
            sets += ["fecha_resolucion = current_timestamp()", "notas_resolucion = :notas"]
            params["notas"] = notas
        with self._cursor() as cur:
            cur.execute(f"UPDATE {self._t('alerta_generada')} SET {', '.join(sets)} WHERE id_alerta = :id", params)
            cur.execute(f"SELECT COUNT(*) FROM {self._t('alerta_generada')} WHERE id_alerta = :id", {"id": id_alerta})
            return cur.fetchone()[0] > 0

    def listar_batches(self, limite: int = 50) -> list[dict[str, Any]]:
        df = self._query_df(
            f"SELECT * FROM {self._t('ejecucion_batch')} ORDER BY fecha_inicio DESC LIMIT :limite", {"limite": int(limite)}
        )
        return serializar(df.astype(object).where(df.notna(), None).to_dict("records"))
