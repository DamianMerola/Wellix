"""Orquestacion de una ejecucion batch del motor de reglas."""
from __future__ import annotations

import hashlib
import json
import logging
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterable, Optional

import pandas as pd
import yaml

from .catalogo import cargar_catalogo_excel
from .config import RAIZ, ParametrosReglas, Settings
from .data.base import Repositorio
from .data.serializacion import regla_a_filas
from .engine.motor import MotorReglas
from .models import EjecucionBatch, Regla, Variable, normalizar_sistema

log = logging.getLogger(__name__)


def cargar_catalogo(settings: Settings, repo: Repositorio) -> tuple[dict[str, Variable], dict[str, Regla]]:
    if settings.origen_catalogo == "db":
        return repo.cargar_catalogo()
    return cargar_catalogo_excel(settings.ruta_excel)


def cargar_mapeo_variables(ruta: Path = RAIZ / "config" / "mapeo_variables.yaml") -> dict[str, dict[str, str]]:
    if not ruta.exists():
        return {}
    data = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
    return {normalizar_sistema(s): {str(k).lower(): str(v) for k, v in (m or {}).items()} for s, m in data.items()}


def aplicar_mapeo(tel: pd.DataFrame, sistema: str, mapeo: dict[str, dict[str, str]]) -> pd.DataFrame:
    m = mapeo.get(normalizar_sistema(sistema))
    if not m or tel.empty:
        return tel
    tel = tel.copy()
    tel["id_variable"] = tel["id_variable"].map(lambda v: m.get(str(v).lower(), v))
    return tel


def _snapshot(reglas: list[Regla], params: ParametrosReglas) -> tuple[str, dict]:
    contenido = {
        "reglas": [dict(zip(("regla", "condiciones", "acciones"), regla_a_filas(r))) for r in reglas],
        "parametros": {"defaults": params.defaults, "evaluacion": params.evaluacion, "reglas": params.reglas},
    }
    h = hashlib.sha256(json.dumps(contenido, sort_keys=True, default=str).encode()).hexdigest()[:16]
    return f"snapshot:{h}", contenido


def filtrar_telemetria_sistema(
    tp: pd.DataFrame, sistema: str, variables: dict[str, Variable]
) -> pd.DataFrame:
    """Conserva las senales del sistema vigente y los auxiliares que le corresponden."""
    sistema_actual = normalizar_sistema(sistema)
    ids_proceso = {
        id_variable
        for id_variable, variable in variables.items()
        if variable.es_telemetria
        and normalizar_sistema(variable.sistema) in {"TODOS", sistema_actual}
    }
    auxiliares = {"CALIDAD"}
    if sistema_actual in {"PCP", "BES"}:
        auxiliares.add("MARCHA")
    if sistema_actual == "PCP":
        auxiliares.add("RPM")
    return tp[tp["id_variable"].isin(ids_proceso | auxiliares)].copy()


def _tiene_valores(tp: pd.DataFrame, sistema: str, variables: dict[str, Variable]) -> bool:
    """Valor valido de proceso del sistema actual, no solo calidad OPC / marcha."""
    sistema_actual = normalizar_sistema(sistema)
    ids_proceso = {
        id_variable
        for id_variable, variable in variables.items()
        if variable.es_telemetria
        and normalizar_sistema(variable.sistema) in {"TODOS", sistema_actual}
    }
    v = tp[tp["id_variable"].isin(ids_proceso)]["valor"]
    return bool(pd.to_numeric(v, errors="coerce").notna().any())


def ejecutar_batch(
    settings: Settings,
    repo: Repositorio,
    desde: datetime,
    hasta: datetime,
    ejecutado_por: str = "manual",
    pozos: Optional[Iterable[str]] = None,
    tam_lote: int = 50,
) -> EjecucionBatch:
    params = ParametrosReglas.cargar(settings.ruta_parametros)
    variables, reglas = cargar_catalogo(settings, repo)
    motor = MotorReglas(variables, reglas, params)
    mapeo = cargar_mapeo_variables()

    ahora = datetime.now()
    fecha_referencia = settings.ahora()
    resolver_episodios_r03 = hasta >= settings.hasta_por_defecto() - timedelta(hours=1)
    batch = EjecucionBatch(
        id_ejecucion_batch=f"BATCH-{ahora:%Y%m%d%H%M%S}",
        fecha_inicio=ahora,
        estado="EN_EJECUCION",
        ventana_datos_desde=desde,
        ventana_datos_hasta=hasta,
        ejecutado_por=ejecutado_por,
        total_reglas=len(motor.reglas),
    )
    ref, contenido = _snapshot(motor.reglas, params)
    batch.ref_snapshot_reglas = ref
    repo.guardar_snapshot(ref, contenido)
    repo.guardar_batch(batch)

    errores: list[str] = []
    no_eval: Counter = Counter()
    sin_telemetria: list[str] = []
    total_nuevas = 0
    try:
        lista = repo.obtener_pozos()
        if pozos:
            filtro = {str(p) for p in pozos}
            lista = [p for p in lista if p.id_pozo in filtro]
        excluir_estados = {str(e).strip().lower() for e in (params.eval("excluir_estados_pozo", []) or [])}
        if excluir_estados:
            lista = [p for p in lista
                     if str((p.atributos or {}).get("estado") or "").strip().lower() not in excluir_estados]
        lista = [p for p in lista if motor.reglas_para(p.sistema)]
        batch.total_pozos = len(lista)

        omitir_sin_datos = bool(params.eval("omitir_pozos_sin_datos", True))
        dedup = bool(params.eval("deduplicar_activas", True))
        activas = repo.claves_alertas_activas()
        alertas_r03_resolver: set[str] = set()
        desde_datos = pd.Timestamp(desde) - pd.Timedelta(minutes=motor.lookback_min())

        for i in range(0, len(lista), tam_lote):
            lote = lista[i:i + tam_lote]
            try:
                tel = repo.leer_telemetria([p.id_pozo for p in lote], desde_datos, hasta)
            except Exception as exc:
                log.exception("Error leyendo telemetría del lote %s", i)
                errores.append(f"Lote {i}: lectura telemetría: {exc}")
                continue
            grupos = dict(tuple(tel.groupby("id_pozo"))) if not tel.empty else {}
            alertas_lote = []
            for pozo in lote:
                tp = grupos.get(pozo.id_pozo)
                if tp is None or tp.empty:
                    sin_telemetria.append(pozo.id_pozo)
                    continue
                tp = aplicar_mapeo(tp, pozo.sistema, mapeo)
                tp = filtrar_telemetria_sistema(tp, pozo.sistema, variables)
                if omitir_sin_datos and not _tiene_valores(tp, pozo.sistema, variables):
                    # Ignora señales del sistema anterior si el maestro ya cambio la bomba.
                    sin_telemetria.append(f"{pozo.id_pozo} ({normalizar_sistema(pozo.sistema)})")
                    continue
                reglas_pozo = motor.reglas_para(pozo.sistema)
                r03_activas = {
                    id_alerta
                    for (id_pozo, id_regla, _), ids in activas.items()
                    if id_pozo == pozo.id_pozo and id_regla == "R03"
                    for id_alerta in ids
                }
                r = motor.evaluar_pozo(
                    pozo, tp, desde, hasta, batch.id_ejecucion_batch, fecha_referencia
                )
                r03_evaluable = (
                    any(regla.id_regla == "R03" for regla in reglas_pozo)
                    and not any(ne.id_regla == "R03" for ne in r.no_evaluables)
                )
                if r03_evaluable and resolver_episodios_r03:
                    r03_actuales = {a.id_alerta for a in r.alertas if a.id_regla == "R03"}
                    alertas_r03_resolver.update(r03_activas - r03_actuales)
                for ne in r.no_evaluables:
                    if ne.motivo.startswith("ERROR"):
                        errores.append(f"{ne.id_pozo}/{ne.id_regla}: {ne.motivo}")
                    else:
                        no_eval[(ne.id_regla, ne.motivo)] += 1
                for a in r.alertas:
                    clave = (a.id_pozo, a.id_regla, a.id_variable or "")
                    ids = activas.get(clave)
                    if dedup and ids and a.id_alerta not in ids and a.id_regla != "R03":
                        continue  # no duplicar alertas, salvo un nuevo episodio R03
                    activas.setdefault(clave, set()).add(a.id_alerta)
                    alertas_lote.append(a)
            total_nuevas += repo.guardar_alertas(alertas_lote)
            for id_alerta in sorted(alertas_r03_resolver):
                if not repo.actualizar_estado_alerta(
                    id_alerta,
                    "RESUELTA",
                    "motor",
                    "Telemetría válida recibida; el episodio de falta de datos dejó de estar vigente.",
                ):
                    raise RuntimeError(f"No se pudo resolver la alerta R03 {id_alerta}")
            if alertas_r03_resolver:
                log.info("Se resolvieron %d episodios R03", len(alertas_r03_resolver))
                alertas_r03_resolver.clear()
            log.info("Lote %d-%d: %d alertas", i, i + len(lote), len(alertas_lote))

        batch.estado = "COMPLETADA"  # errores parciales quedan en log_errores
    except Exception as exc:
        log.exception("Batch fallido")
        batch.estado = "FALLIDA"
        errores.append(f"FATAL: {exc}")
    finally:
        batch.fecha_fin = datetime.now()
        batch.alertas_generadas = total_nuevas
        if sin_telemetria:
            batch.total_pozos = max(0, (batch.total_pozos or 0) - len(sin_telemetria))
            log.info("Pozos sin telemetria valida para su sistema actual (no evaluados): %s",
                     ", ".join(sin_telemetria))
        # Reglas sin datos para evaluar: no se informan (solo log de depuracion)
        for (rid, mot), n in no_eval.most_common():
            log.debug("No evaluable x%d: %s - %s", n, rid, mot)
        log_txt = "\n".join(errores[:200])
        batch.log_errores = log_txt[:20000] or None
        repo.guardar_batch(batch)
    return batch
