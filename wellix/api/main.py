"""API REST de Wellix + servidor de la web estatica."""
from __future__ import annotations

import json
import logging
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from ..batch import aplicar_mapeo, cargar_catalogo, cargar_mapeo_variables, ejecutar_batch
from ..config import RAIZ, ParametrosReglas, Settings
from ..data import crear_repositorio
from ..data.aib import RepositorioAIB
from ..data.well_summary import RepositorioDatosPozo
from ..data.serializacion import serializar
from ..engine.condiciones import resolver_parametros
from ..engine.motor import MotorReglas
from ..models import normalizar_sistema

log = logging.getLogger(__name__)
settings = Settings.desde_env()
repo = crear_repositorio(settings)
aib_repo: Optional[RepositorioAIB] = None
datos_pozo_repo: Optional[RepositorioDatosPozo] = None
app = FastAPI(title="Wellix - Motor de reglas", version="0.1.0")

RANGOS = {"2h": 2, "12h": 12, "24h": 24, "48h": 48, "7d": 168, "30d": 720}


class _Cache:
    def __init__(self, ttl: int = 300):
        self.ttl, self._d, self._lock = ttl, {}, threading.Lock()
        self._key_locks: dict[str, Any] = {}

    def get(self, clave, fn):
        with self._lock:
            hit = self._d.get(clave)
            if hit and time.time() - hit[0] < self.ttl:
                return hit[1]
            key_lock = self._key_locks.setdefault(clave, threading.Lock())
        with key_lock:
            try:
                with self._lock:
                    hit = self._d.get(clave)
                    if hit and time.time() - hit[0] < self.ttl:
                        return hit[1]
                val = fn()
                with self._lock:
                    self._d[clave] = (time.time(), val)
                return val
            finally:
                with self._lock:
                    if self._key_locks.get(clave) is key_lock:
                        del self._key_locks[clave]

    def limpiar(self):
        with self._lock:
            self._d.clear()


cache = _Cache()


def _catalogo():
    return cache.get("catalogo", lambda: cargar_catalogo(settings, repo))


def _sistemas_habilitados() -> Optional[set[str]]:
    hab = ParametrosReglas.cargar(settings.ruta_parametros).eval("sistemas_habilitados", None)
    return {normalizar_sistema(x) for x in hab} if hab else None


def _pozos() -> dict[str, Any]:
    """Pozos del proyecto: solo los de sistemas habilitados (evaluacion.sistemas_habilitados)."""
    def cargar():
        hab = _sistemas_habilitados()
        inicio = time.perf_counter()
        origen = repo.obtener_pozos()
        log.info("Origen de pozos: %d registros en %.2f s", len(origen), time.perf_counter() - inicio)
        return {p.id_pozo: p for p in origen
                if hab is None or normalizar_sistema(p.sistema) in hab}
    return cache.get("pozos", cargar)


def _pozo_dict(id_pozo: str) -> dict[str, Any]:
    p = _pozos().get(id_pozo)
    if not p:
        return {"id_pozo": id_pozo, "nombre": id_pozo, "sistema": None, "atributos": {}}
    return {"id_pozo": p.id_pozo, "nombre": p.nombre, "sistema": normalizar_sistema(p.sistema),
            "atributos": serializar(p.atributos)}


def _enriquecer(a: dict[str, Any]) -> dict[str, Any]:
    _, reglas = _catalogo()
    r = reglas.get(a["id_regla"])
    a = dict(a)
    a["pozo"] = _pozo_dict(a["id_pozo"])
    cd = a.get("condiciones_disparadas") or {}
    a["sistema"] = a["pozo"]["sistema"] or (cd.get("sistema") if isinstance(cd, dict) else None)
    if r:
        a["regla"] = {"id_regla": r.id_regla, "nombre": r.nombre, "descripcion": r.descripcion,
                      "categoria": r.categoria, "ventana": r.ventana_texto,
                      "accion_recomendada": r.accion_recomendada,
                      "variables": [c.id_variable for c in r.condiciones if c.id_variable != "TODAS"]}
    return a


# ----------------------------------------------------------------- endpoints

@app.get("/api/salud")
def salud():
    return {"ok": True, "backend": settings.backend, "origen_catalogo": settings.origen_catalogo,
            "hora": datetime.now().isoformat(),
            "fecha_referencia": settings.hasta_por_defecto().isoformat(),
            "simulacion_activa": bool(settings.fecha_simulada)}


@app.get("/api/alertas")
def listar_alertas(
    estado: Optional[str] = None,
    severidad: Optional[str] = None,
    sistema: Optional[str] = None,
    id_regla: Optional[str] = None,
    id_pozo: Optional[str] = None,
    desde: Optional[datetime] = None,
    hasta: Optional[datetime] = None,
    ultimas_horas: Optional[int] = Query(None, ge=1, le=720),
    limite: int = Query(500, le=5000),
):
    def fecha_local(valor: datetime) -> datetime:
        timestamp = pd.Timestamp(valor)
        if timestamp.tz is not None:
            timestamp = timestamp.tz_convert(settings.zona_horaria).tz_localize(None)
        return timestamp.to_pydatetime()

    desde_local = fecha_local(desde) if desde else None
    hasta_local = fecha_local(hasta) if hasta else None
    if desde_local and hasta_local and desde_local > hasta_local:
        raise HTTPException(400, "El inicio del período debe ser anterior al final.")
    filas = repo.listar_alertas({
        "estado": estado,
        "severidad": severidad,
        "id_regla": id_regla,
        "id_pozo": id_pozo,
        "fecha_desde": desde_local,
        "fecha_hasta": hasta_local,
    }, limite)
    if ultimas_horas is not None:
        desde = pd.Timestamp(settings.hasta_por_defecto()) - pd.Timedelta(hours=ultimas_horas)
        filas = [fila for fila in filas if pd.Timestamp(fila["fecha_inicio_evento"]) >= desde]
    out = [_enriquecer(a) for a in filas]
    hab = _sistemas_habilitados()
    if hab is not None:
        out = [a for a in out if a.get("sistema") in hab]
    if sistema and sistema not in ("TODOS", "TODAS"):
        s = normalizar_sistema(sistema)
        out = [a for a in out if a.get("sistema") == s]
    return out


@app.get("/api/alertas/{id_alerta}")
def obtener_alerta(id_alerta: str):
    a = repo.obtener_alerta(id_alerta)
    if not a:
        raise HTTPException(404, "Alerta inexistente")
    return _enriquecer(a)


class CambioEstado(BaseModel):
    estado: str
    usuario: Optional[str] = None
    notas: Optional[str] = None


@app.post("/api/alertas/{id_alerta}/estado")
def cambiar_estado(id_alerta: str, body: CambioEstado):
    try:
        ok = repo.actualizar_estado_alerta(id_alerta, body.estado.upper(), body.usuario, body.notas)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    if not ok:
        raise HTTPException(404, "Alerta inexistente")
    return obtener_alerta(id_alerta)


@app.get("/api/alertas/{id_alerta}/telemetria")
def telemetria_alerta(
    id_alerta: str, rango: str = "24h", modo: str = "actual", variables: Optional[str] = None
):
    if modo not in {"evento", "actual"}:
        raise HTTPException(400, "Modo de telemetria invalido")
    a = repo.obtener_alerta(id_alerta)
    if not a:
        raise HTTPException(404, "Alerta inexistente")
    a = _enriquecer(a)
    cd = a.get("condiciones_disparadas") or {}
    if isinstance(cd, str):
        try:
            cd = json.loads(cd)
        except ValueError:
            cd = {}
    vars_ = variables.split(",") if variables else (
        [a["id_variable"]] if a.get("id_variable") and a["id_variable"] != "TODAS"
        else cd.get("variables_afectadas") or (a.get("regla") or {}).get("variables", [])
    )
    horas = RANGOS.get(rango, 24)
    if modo == "actual":
        hasta = pd.Timestamp(settings.hasta_por_defecto())
        desde = hasta - pd.Timedelta(hours=horas)
        ventana = None
    else:
        hasta = pd.Timestamp(settings.hasta_por_defecto())
        instante = cd.get("instante_deteccion") or a["fecha_inicio_evento"]
        desde = pd.Timestamp(instante) - pd.Timedelta(hours=2)
        ventana = (a["fecha_inicio_evento"], a["fecha_fin_evento"])
    return _series(a["id_pozo"], a.get("sistema") or "", vars_, desde, hasta,
                   ventana=ventana)


@app.get("/api/pozos/{id_pozo}/telemetria")
def telemetria_pozo(id_pozo: str, variables: str, desde: datetime, hasta: datetime):
    return _series(id_pozo, _pozo_dict(id_pozo)["sistema"] or "", variables.split(","), desde, hasta)


def _series(id_pozo, sistema, vars_, desde, hasta, ventana=None):
    variables, _ = _catalogo()
    tel = repo.leer_telemetria([id_pozo], desde, hasta)
    tel = aplicar_mapeo(tel, sistema, cargar_mapeo_variables())
    tel = tel[tel["id_variable"].isin(vars_)] if vars_ else tel
    series = []
    for vid in vars_ or sorted(tel["id_variable"].unique()):
        d = tel[tel["id_variable"] == vid].sort_values("timestamp")
        v = variables.get(vid)
        esperados = max(1, len(d))
        series.append({
            "id_variable": vid,
            "nombre": v.nombre_variable if v else vid,
            "unidad": v.unidad if v else None,
            "limite_min": v.valor_minimo if v else None,
            "limite_max": v.valor_maximo if v else None,
            "puntos": [[t.isoformat(), None if pd.isna(x) else float(x)] for t, x in zip(d["timestamp"], d["valor"])],
            "calidad_pct": round(100.0 * d["valor"].notna().sum() / esperados, 1) if len(d) else 0.0,
        })
    return {"id_pozo": id_pozo, "desde": pd.Timestamp(desde).isoformat(), "hasta": pd.Timestamp(hasta).isoformat(),
            "ventana_alerta": ventana, "series": series}


@app.get("/api/pozos")
def listar_pozos():
    return [_pozo_dict(i) for i in _pozos()]


def _repositorio_datos_pozo() -> RepositorioDatosPozo:
    global datos_pozo_repo
    if datos_pozo_repo is None:
        try:
            datos_pozo_repo = RepositorioDatosPozo(settings)
        except RuntimeError as exc:
            raise HTTPException(503, f"Databricks para el resumen del pozo no esta configurado: {exc}") from exc
    return datos_pozo_repo


@app.get("/api/pozos/{id_pozo}/resumen")
def resumen_pozo(id_pozo: str):
    nombre = id_pozo.strip()
    if not nombre:
        raise HTTPException(404, "Pozo no encontrado.")
    resumen = cache.get(
        f"resumen_pozo:{nombre.upper()}",
        lambda: _repositorio_datos_pozo().resumen_pozo(nombre),
    )
    if resumen is None:
        raise HTTPException(404, f"No se encontro informacion para el pozo {nombre}.")
    return serializar(resumen)


def _repositorio_aib() -> RepositorioAIB:
    global aib_repo
    if aib_repo is None:
        try:
            aib_repo = RepositorioAIB(settings)
        except RuntimeError as exc:
            raise HTTPException(503, f"Databricks para el panel AIB no esta configurado: {exc}") from exc
    return aib_repo


def _aib_records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    filas = frame.astype(object).where(pd.notna(frame), None).to_dict(orient="records")
    return serializar(filas)


@app.get("/api/aib")
def listar_pozos_aib():
    return cache.get("aib_pozos", lambda: _aib_records(_repositorio_aib().listar_pozos()))


@app.get("/api/aib/{cod_pozo}/mediciones")
def listar_mediciones_aib(
    cod_pozo: int,
    limite: int = Query(30, ge=1, le=200),
):
    mediciones = _repositorio_aib().listar_mediciones(cod_pozo, limite)
    return _aib_records(mediciones)


@app.get("/api/variables")
def listar_variables():
    variables, _ = _catalogo()
    return serializar([v.__dict__ for v in variables.values()])


@app.get("/api/reglas")
def listar_reglas():
    variables, reglas = _catalogo()
    params = ParametrosReglas.cargar(settings.ruta_parametros)
    motor = MotorReglas(variables, reglas, params)
    configurados = params.eval("sistemas_habilitados", None)
    sistemas = (
        {normalizar_sistema(s) for s in configurados}
        if configurados else {"PCP", "BES", "AIB"}
    )
    reglas_por_sistema = {
        sistema: {r.id_regla for r in motor.reglas_para(sistema)}
        for sistema in sistemas
    }
    out = []
    for r in reglas.values():
        d = {k: v for k, v in r.__dict__.items() if k not in ("condiciones", "acciones")}
        d["severidad"] = r.severidad
        d["id_version_regla"] = r.version_hash()
        d["acciones"] = [x.__dict__ for x in r.acciones]
        d["condiciones"] = [{**c.__dict__, "efectivo": resolver_parametros(c, params).__dict__} for c in r.condiciones]
        d["sistemas_activos"] = sorted(s for s, ids in reglas_por_sistema.items() if r.id_regla in ids)
        d["activa"] = bool(d["sistemas_activos"])
        out.append(d)
    return serializar(out)


@app.get("/api/batches")
def listar_batches(limite: int = 50):
    return serializar(repo.listar_batches(limite))


class PedidoBatch(BaseModel):
    desde: Optional[datetime] = None
    hasta: Optional[datetime] = None
    pozos: Optional[list[str]] = None
    usuario: str = "web"


_batch_lock = threading.Lock()


@app.post("/api/batches", status_code=202)
def lanzar_batch(p: PedidoBatch):
    if not _batch_lock.acquire(blocking=False):
        raise HTTPException(409, "Ya hay un batch en ejecución")
    hasta = p.hasta or settings.hasta_por_defecto()
    desde = p.desde or hasta - timedelta(hours=24)

    def correr():
        try:
            ejecutar_batch(settings, repo, desde, hasta, p.usuario, p.pozos)
        finally:
            cache.limpiar()
            _batch_lock.release()

    threading.Thread(target=correr, daemon=True).start()
    return {"aceptado": True, "desde": desde.isoformat(), "hasta": hasta.isoformat()}


@app.post("/api/cache/limpiar")
def limpiar_cache():
    cache.limpiar()
    return {"ok": True}


# -------------------------------------------------------------------- web
WEB = RAIZ / "web"
if WEB.exists():
    app.mount("/static", StaticFiles(directory=WEB), name="static")

    @app.get("/")
    def index():
        return FileResponse(WEB / "index.html")

    @app.get("/{archivo}")
    def estatico(archivo: str):
        ruta = (WEB / archivo).resolve()
        if ruta.parent != WEB.resolve() or not ruta.is_file():
            raise HTTPException(404)
        return FileResponse(ruta)
