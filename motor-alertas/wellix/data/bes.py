"""Origen de telemetria BES en Azure SQL (tabla tipada dbo.telemetria_bes).

La tabla guarda un registro por cambio: valor constante entre inicio y fin. Se lleva a
la grilla del motor con promedio ponderado por tiempo (muestreo a 1 min + media por
intervalo (t - paso, t]). Ver config/origen_bes.yaml y sql/crear_telemetria_bes.sql.

OrigenCompuesto une los pozos PCP (Databricks / AVEVA) con los BES (SQL Server).
"""
from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Optional

import numpy as np
import pandas as pd
import yaml

from ..config import RAIZ, ParametrosReglas, Settings
from ..models import Pozo
from .base import normalizar_telemetria
from .databricks import _ident

log = logging.getLogger(__name__)

RUTA_CONFIG = RAIZ / "config" / "origen_bes.yaml"
RUTA_MAESTRO = RAIZ / "sql" / "origen_pozos_bes.sql"


def cargar_config_bes(ruta: Path = RUTA_CONFIG) -> dict[str, Any]:
    data = yaml.safe_load(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    data = data or {}
    data["variables"] = {str(k): str(v) for k, v in (data.get("variables") or {}).items()}
    return data


def _serie_minutal(g: pd.DataFrame, minutos: pd.DatetimeIndex) -> pd.Series:
    """Valor vigente en cada minuto. g: registros (valor, inicio, fin) de una variable."""
    g = g.sort_values("inicio")
    sig = g["inicio"].shift(-1)
    # Hueco: el registro termina antes de que empiece el siguiente -> sin dato desde fin.
    huecos = g.loc[g["fin"].notna() & (sig.isna() | (g["fin"] < sig)), "fin"]
    marcas = pd.Series(np.inf, index=pd.DatetimeIndex(huecos.values))
    valores = pd.Series(g["valor"].to_numpy(dtype=float), index=pd.DatetimeIndex(g["inicio"].values))
    # Un inicio en el mismo instante que una marca de hueco gana (va despues: keep="last").
    s = pd.concat([marcas, valores]).sort_index(kind="mergesort")
    s = s[~s.index.duplicated(keep="last")]
    v = s.reindex(minutos, method="ffill")
    return v.replace(np.inf, np.nan)


def a_grilla(registros: pd.DataFrame, desde, hasta, paso_seg: int, cfg: dict[str, Any]) -> pd.DataFrame:
    """Registros (pozo, variable, valor, inicio, fin) -> formato largo del motor en la grilla."""
    if registros is None or registros.empty:
        return normalizar_telemetria(None)
    mapa = cfg["variables"]
    desde, hasta = pd.Timestamp(desde), pd.Timestamp(hasta)
    # Minuto (m, m+1]: se muestrea el valor vigente en m y se etiqueta por su fin.
    minutos = pd.date_range(desde.floor("min"), hasta.floor("min") - pd.Timedelta(minutes=1), freq="1min")
    if len(minutos) == 0:
        return normalizar_telemetria(None)
    reg = registros.copy()
    reg["inicio"] = pd.to_datetime(reg["inicio"])
    reg["fin"] = pd.to_datetime(reg["fin"])
    reg = reg.dropna(subset=["valor", "inicio"]).drop_duplicates(["pozo", "variable", "inicio"], keep="last")
    var_marcha = cfg.get("variable_marcha")
    umbral = float(cfg.get("umbral_marcha", 0.5))
    paso = f"{int(paso_seg)}s"
    salida = []
    for pozo, gp in reg.groupby("pozo"):
        cols: dict[str, list[pd.Series]] = {}
        for var, g in gp.groupby("variable"):
            idv = mapa.get(var)
            if idv:
                cols.setdefault(idv, []).append(_serie_minutal(g, minutos))
        if not cols:
            continue
        # Fuentes con el mismo id (fases) se promedian minuto a minuto.
        m = pd.DataFrame({idv: pd.concat(ss, axis=1).mean(axis=1) for idv, ss in cols.items()})
        m.index = m.index + pd.Timedelta(minutes=1)
        if var_marcha in m:
            m["MARCHA"] = (m[var_marcha] > umbral).astype(float).where(m[var_marcha].notna())
        g10 = m.resample(paso, closed="right", label="right").mean()
        g10 = g10[(g10.index > desde) & (g10.index <= hasta)]
        largo = g10.rename_axis("timestamp").reset_index().melt(
            id_vars="timestamp", var_name="id_variable", value_name="valor").dropna(subset=["valor"])
        largo["id_pozo"] = str(pozo)
        salida.append(largo)
    if not salida:
        return normalizar_telemetria(None)
    return normalizar_telemetria(pd.concat(salida, ignore_index=True))


class OrigenBesSqlServer:
    """Pozos y telemetria BES desde Azure SQL (mismo servidor/credenciales que la salida)."""

    def __init__(self, settings: Settings, maestro=None):
        self.s = settings
        self.cfg = cargar_config_bes()
        self.tabla = _ident(settings.bes_tabla)
        self.maestro = maestro  # RepositorioDatabricks opcional para atributos (oro.activo.pozo)

    def _conectar(self):
        import pyodbc

        s = self.s
        pwd = s.sql_password.replace("}", "}}")
        cad = (f"DRIVER={{{s.sql_driver}}};SERVER={s.sql_server};DATABASE={s.bes_sql_database};"
               f"UID={s.sql_user};PWD={{{pwd}}};Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30")
        return pyodbc.connect(cad)

    def _df(self, sql: str, params: Iterable[Any] = ()) -> pd.DataFrame:
        cn = self._conectar()
        try:
            cur = cn.cursor()
            cur.execute(sql, list(params))
            cols = [d[0] for d in cur.description]
            return pd.DataFrame.from_records(cur.fetchall(), columns=cols)
        finally:
            cn.close()

    def _paso_seg(self) -> int:
        f = ParametrosReglas.cargar(self.s.ruta_parametros).frecuencia_grilla("BES")
        return 600 if f == "auto" else max(60, int(pd.Timedelta(f).total_seconds()))

    # ------------------------------------------------------------------ pozos
    def obtener_pozos(self) -> list[Pozo]:
        # Distinct con busquedas puntuales sobre el indice clustered (pozo, variable, inicio):
        # una busqueda por pozo, sin recorrer la tabla. ultimo_dato = fin del ultimo registro
        # de alguna senal de la bomba (variables_bomba).
        bomba = [str(v) for v in (self.cfg.get("variables_bomba") or ["IRMSA", "Frecuencia"])]
        vals = ", ".join("('" + v.replace("'", "''") + "')" for v in bomba)
        df = self._df(
            f"SET NOCOUNT ON; "
            f"DECLARE @p varchar(30) = (SELECT TOP 1 pozo FROM {self.tabla} ORDER BY pozo); "
            f"DECLARE @r TABLE (pozo varchar(30)); "
            f"WHILE @p IS NOT NULL BEGIN INSERT @r VALUES (@p); "
            f"SET @p = (SELECT TOP 1 pozo FROM {self.tabla} WHERE pozo > @p ORDER BY pozo); END; "
            f"SELECT r.pozo, u.ultimo_dato FROM @r r "
            f"OUTER APPLY (SELECT MAX(z.fin) AS ultimo_dato FROM (VALUES {vals}) b(variable) "
            f"CROSS APPLY (SELECT TOP 1 t.fin FROM {self.tabla} t WHERE t.pozo = r.pozo "
            f"AND t.variable = CAST(b.variable AS varchar(60)) ORDER BY t.inicio DESC) z) u ORDER BY r.pozo")
        df = self._filtrar_existentes(df)
        atributos = self._atributos_maestro(df["pozo"].tolist())
        out = []
        for f in df.to_dict("records"):
            a = dict(atributos.get(str(f["pozo"]).upper(), {}))
            nombre = a.pop("nombre", None) or f["pozo"]
            a.pop("clave", None)
            a["fuente_telemetria"] = "SQL BES"
            a["ultimo_dato"] = f["ultimo_dato"]
            out.append(Pozo(id_pozo=str(f["pozo"]), sistema="BES", nombre=str(nombre), atributos=a))
        return out

    def _filtrar_existentes(self, df: pd.DataFrame) -> pd.DataFrame:
        """Saca del proyecto los pozos que no existen en la telemetria de la bomba: sin
        ninguna senal de variables_bomba (solo sensores de boca de pozo) o con su ultimo
        dato mas de max_antiguedad_dias anterior al dato mas reciente de la fuente."""
        df = df.copy()
        df["ultimo_dato"] = pd.to_datetime(df["ultimo_dato"])
        sin_bomba = df[df["ultimo_dato"].isna()]["pozo"].tolist()
        df = df[df["ultimo_dato"].notna()]
        viejos: list[str] = []
        dias = self.cfg.get("max_antiguedad_dias")
        if dias is not None and not df.empty:
            limite = df["ultimo_dato"].max() - pd.Timedelta(days=float(dias))
            viejos = df[df["ultimo_dato"] < limite]["pozo"].tolist()
            df = df[df["ultimo_dato"] >= limite]
        if sin_bomba or viejos:
            log.info("Pozos BES excluidos - sin senales de bomba: %s; sin datos hace mas de %s dias: %s",
                     sin_bomba, dias, viejos)
        return df.reset_index(drop=True)

    def _atributos_maestro(self, nombres: list[str]) -> dict[str, dict]:
        if not self.maestro or not nombres or not RUTA_MAESTRO.exists():
            return {}
        try:
            params = {f"n{i}": str(n).upper() for i, n in enumerate(nombres)}
            q = RUTA_MAESTRO.read_text(encoding="utf-8").replace("{nombres}", ", ".join(":" + k for k in params))
            df = self.maestro._query_df(q, params)
            df = df.astype(object).where(df.notna(), None)
            return {str(f["clave"]): f for f in df.to_dict("records")}
        except Exception:  # el maestro es opcional: sin el, se evalua igual
            log.exception("No se pudieron leer atributos del maestro para pozos BES")
            return {}

    # -------------------------------------------------------------- telemetria
    MAX_PARAMETROS = 2000  # SQL Server admite 2100 por consulta

    def leer_registros(self, ids: list[str], desde, hasta) -> pd.DataFrame:
        variables = list(self.cfg["variables"])
        desde, hasta = pd.Timestamp(desde).to_pydatetime(), pd.Timestamp(hasta).to_pydatetime()
        min_vig = desde - pd.Timedelta(days=float(self.cfg.get("max_vigencia_dias", 7)))
        por_bloque = max(1, (self.MAX_PARAMETROS - 4) // (2 * max(1, len(variables))))
        partes = []
        for i in range(0, len(ids), por_bloque):
            pares = [(p, v) for p in ids[i:i + por_bloque] for v in variables]
            # Pares (pozo, variable) explicitos: cada uno es una busqueda por (pozo, variable,
            # rango de inicio) en el indice clustered. CAST a varchar: un parametro nvarchar
            # contra columna varchar impide el seek.
            vals = ", ".join("(CAST(? AS varchar(30)), CAST(? AS varchar(60)))" for _ in pares)
            sql = (
                f"WITH k AS (SELECT pozo, variable FROM (VALUES {vals}) a(pozo, variable)) "
                # valor vigente al inicio de la ventana (ultimo cambio anterior a desde)
                f"SELECT x.pozo, x.variable, x.valor, x.inicio, x.fin FROM k CROSS APPLY ("
                f"SELECT TOP 1 t.pozo, t.variable, t.valor, t.inicio, t.fin FROM {self.tabla} t "
                f"WHERE t.pozo = k.pozo AND t.variable = k.variable AND t.inicio <= ? AND t.inicio >= ? "
                f"ORDER BY t.inicio DESC) x "
                f"UNION ALL "
                f"SELECT y.pozo, y.variable, y.valor, y.inicio, y.fin FROM k CROSS APPLY ("
                f"SELECT t.pozo, t.variable, t.valor, t.inicio, t.fin FROM {self.tabla} t "
                f"WHERE t.pozo = k.pozo AND t.variable = k.variable AND t.inicio > ? AND t.inicio <= ?) y"
            )
            partes.append(self._df(sql, [x for pv in pares for x in pv] + [desde, min_vig, desde, hasta]))
        return pd.concat(partes, ignore_index=True) if partes else pd.DataFrame()

    def leer_telemetria(self, ids_pozos, desde, hasta, variables=None) -> pd.DataFrame:
        ids = [str(i) for i in ids_pozos]
        if not ids:
            return normalizar_telemetria(None)
        reg = self.leer_registros(ids, desde, hasta)
        df = a_grilla(reg, desde, hasta, self._paso_seg(), self.cfg)
        if variables:
            df = df[df["id_variable"].isin(set(variables))]
        return df


class OrigenCompuesto:
    """Pozos PCP del origen principal (Databricks) + pozos BES de SQL Server."""

    def __init__(self, principal, bes: OrigenBesSqlServer):
        self.principal = principal
        self.bes = bes
        self._de_bes: set[str] = set()

    def obtener_pozos(self) -> list[Pozo]:
        pozos = list(self.principal.obtener_pozos())
        ids = {p.id_pozo for p in pozos}
        bes = [p for p in self.bes.obtener_pozos()]
        repetidos = [p.id_pozo for p in bes if p.id_pozo in ids]
        if repetidos:
            log.warning("Pozos con telemetria en ambos origenes (se usa el principal): %s", repetidos)
        bes = [p for p in bes if p.id_pozo not in ids]
        self._de_bes = {p.id_pozo for p in bes}
        return pozos + bes

    def leer_telemetria(self, ids_pozos, desde, hasta, variables=None) -> pd.DataFrame:
        ids = [str(i) for i in ids_pozos]
        if not self._de_bes:
            self.obtener_pozos()
        de_bes = [i for i in ids if i in self._de_bes]
        resto = [i for i in ids if i not in self._de_bes]
        partes = []
        if resto:
            partes.append(self.principal.leer_telemetria(resto, desde, hasta, variables))
        if de_bes:
            partes.append(self.bes.leer_telemetria(de_bes, desde, hasta, variables))
        partes = [p for p in partes if p is not None and not p.empty]
        return normalizar_telemetria(pd.concat(partes, ignore_index=True) if partes else None)
