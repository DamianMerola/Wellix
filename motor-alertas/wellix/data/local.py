"""Repositorio local (CSV/Parquet + JSON) para desarrollo y pruebas sin Databricks.

Estructura de la carpeta:
    pozos.csv               id_pozo, sistema, nombre, [otras columnas]
    telemetria*.csv|parquet id_pozo, timestamp, id_variable, valor
    salida/                 catalogo.json, alertas.json, batches.json (generados)
"""
from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Optional

import pandas as pd

from ..config import Settings
from ..models import AlertaGenerada, EjecucionBatch, Pozo, Regla, Variable
from .base import ESTADOS_ALERTA, Repositorio, normalizar_telemetria
from .serializacion import (alerta_a_fila, batch_a_fila, fila_a_variable, filas_a_reglas,
                            regla_a_filas, serializar, variable_a_fila)

_lock = threading.Lock()


class RepositorioLocal(Repositorio):
    def __init__(self, settings: Settings):
        self.s = settings
        self.carpeta = Path(settings.carpeta_local)
        self.salida = self.carpeta / "salida"

    def inicializar(self) -> None:
        self.salida.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------- helpers
    def _leer_json(self, nombre: str, defecto):
        p = self.salida / nombre
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else defecto

    def _escribir_json(self, nombre: str, data) -> None:
        self.salida.mkdir(parents=True, exist_ok=True)
        tmp = self.salida / (nombre + ".tmp")
        tmp.write_text(json.dumps(serializar(data), ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.salida / nombre)

    # --------------------------------------------------------------- origen
    def obtener_pozos(self) -> list[Pozo]:
        p = self.carpeta / "pozos.csv"
        if not p.exists():
            return []
        df = pd.read_csv(p, dtype=str).fillna("")
        s = self.s
        out = []
        for f in df.to_dict("records"):
            out.append(Pozo(
                id_pozo=f[s.col_pozo_id],
                sistema=f.get(s.col_pozo_sistema, ""),
                nombre=f.get(s.col_pozo_nombre) or f[s.col_pozo_id],
                atributos={k: v for k, v in f.items() if k not in (s.col_pozo_id, s.col_pozo_sistema, s.col_pozo_nombre)},
            ))
        return out

    def leer_telemetria(self, ids_pozos, desde, hasta, variables=None) -> pd.DataFrame:
        partes = []
        for f in sorted(self.carpeta.glob("telemetria*")):
            if f.suffix == ".csv":
                partes.append(pd.read_csv(f))
            elif f.suffix == ".parquet":
                partes.append(pd.read_parquet(f))
        if not partes:
            return normalizar_telemetria(None)
        df = pd.concat(partes, ignore_index=True)
        s = self.s
        df = df.rename(columns={s.col_tel_pozo: "id_pozo", s.col_tel_ts: "timestamp",
                                s.col_tel_variable: "id_variable", s.col_tel_valor: "valor"})
        df = normalizar_telemetria(df)
        ids = {str(i) for i in ids_pozos}
        m = df["id_pozo"].isin(ids) & (df["timestamp"] >= pd.Timestamp(desde)) & (df["timestamp"] <= pd.Timestamp(hasta))
        if variables:
            m &= df["id_variable"].isin(set(variables))
        return df[m].reset_index(drop=True)

    # -------------------------------------------------------------- catalogo
    def guardar_catalogo(self, variables: dict[str, Variable], reglas: dict[str, Regla]) -> None:
        rs, cs, acs = [], [], []
        for r in reglas.values():
            a, b, c = regla_a_filas(r)
            rs.append(a); cs.extend(b); acs.extend(c)
        self._escribir_json("catalogo.json", {
            "variables": [variable_a_fila(v) for v in variables.values()],
            "reglas": rs, "condiciones": cs, "acciones": acs,
        })

    def cargar_catalogo(self):
        d = self._leer_json("catalogo.json", None)
        if d is None:
            raise FileNotFoundError("Catálogo no inicializado: ejecutar 'wellix cargar-catalogo'")
        variables = {f["id_variable"]: fila_a_variable(f) for f in d["variables"]}
        return variables, filas_a_reglas(d["reglas"], d["condiciones"], d["acciones"])

    # ------------------------------------------------------------- resultados
    def guardar_batch(self, batch: EjecucionBatch) -> None:
        with _lock:
            data = [b for b in self._leer_json("batches.json", []) if b["id_ejecucion_batch"] != batch.id_ejecucion_batch]
            data.append(batch_a_fila(batch))
            self._escribir_json("batches.json", data)

    def guardar_alertas(self, alertas: list[AlertaGenerada]) -> int:
        with _lock:
            data = {a["id_alerta"]: a for a in self._leer_json("alertas.json", [])}
            nuevas = 0
            for a in alertas:
                fila = serializar(alerta_a_fila(a))
                if a.id_alerta in data:
                    data[a.id_alerta]["fecha_fin_evento"] = fila["fecha_fin_evento"]
                else:
                    data[a.id_alerta] = fila
                    nuevas += 1
            self._escribir_json("alertas.json", list(data.values()))
            return nuevas

    def claves_alertas_activas(self) -> dict[tuple[str, str, str], set[str]]:
        out: dict[tuple[str, str, str], set[str]] = {}
        for a in self._leer_json("alertas.json", []):
            if a.get("estado") in ("ACTIVA", "RECONOCIDA"):
                out.setdefault((a["id_pozo"], a["id_regla"], a.get("id_variable") or ""), set()).add(a["id_alerta"])
        return out

    def guardar_snapshot(self, ref: str, contenido: dict) -> None:
        carpeta = self.salida / "snapshots"
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / f"{ref.split(':')[-1]}.json").write_text(
            json.dumps(serializar(contenido), ensure_ascii=False, indent=1), encoding="utf-8")

    def listar_alertas(self, filtros: dict[str, Any], limite: int = 500) -> list[dict[str, Any]]:
        def fecha_local(valor):
            timestamp = pd.Timestamp(valor)
            if timestamp.tz is not None:
                timestamp = timestamp.tz_convert(self.s.zona_horaria).tz_localize(None)
            return timestamp

        out = []
        for a in self._leer_json("alertas.json", []):
            coincide = True
            for k, v in filtros.items():
                if v in (None, "", "TODOS", "TODAS"):
                    continue
                if k == "fecha_desde":
                    coincide = bool(a.get("fecha_inicio_evento")) and fecha_local(a["fecha_inicio_evento"]) >= fecha_local(v)
                elif k == "fecha_hasta":
                    coincide = bool(a.get("fecha_inicio_evento")) and fecha_local(a["fecha_inicio_evento"]) <= fecha_local(v)
                else:
                    coincide = str(a.get(k)) == str(v)
                if not coincide:
                    break
            if coincide:
                out.append(a)
        out.sort(key=lambda a: a.get("fecha_inicio_evento") or "", reverse=True)
        return serializar(out[:limite])

    def obtener_alerta(self, id_alerta: str) -> Optional[dict[str, Any]]:
        return next((serializar(a) for a in self._leer_json("alertas.json", []) if a["id_alerta"] == id_alerta), None)

    def actualizar_estado_alerta(self, id_alerta, estado, usuario, notas) -> bool:
        if estado not in ESTADOS_ALERTA:
            raise ValueError(f"Estado inválido: {estado}")
        with _lock:
            data = self._leer_json("alertas.json", [])
            for a in data:
                if a["id_alerta"] == id_alerta:
                    ahora = datetime.now().isoformat()
                    a["estado"] = estado
                    if estado == "RECONOCIDA":
                        a["reconocida_por"], a["fecha_reconocimiento"] = usuario, ahora
                    if estado in ("RESUELTA", "FALSO_POSITIVO"):
                        a["fecha_resolucion"], a["notas_resolucion"] = ahora, notas
                    self._escribir_json("alertas.json", data)
                    return True
        return False

    def listar_batches(self, limite: int = 50) -> list[dict[str, Any]]:
        data = self._leer_json("batches.json", [])
        data.sort(key=lambda b: b.get("fecha_inicio") or "", reverse=True)
        return data[:limite]
