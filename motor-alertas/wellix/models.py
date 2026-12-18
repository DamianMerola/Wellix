"""Entidades del modelo de datos (ver hoja DER del Excel)."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Optional

# BM (Bombeo Mecanico) en reglas == AIB en variables. BME/ECS: codigos SGO (oro.activo.pozo).
SISTEMA_ALIAS = {"BM": "AIB", "AIB": "AIB", "BME": "AIB", "PCP": "PCP", "BES": "BES", "ECS": "BES",
                 "TODOS": "TODOS"}


def normalizar_sistema(valor: Optional[str]) -> str:
    v = (valor or "TODOS").strip().upper()
    return SISTEMA_ALIAS.get(v, v)


@dataclass
class Variable:
    id_variable: str
    sistema: str
    nombre_variable: str
    unidad: Optional[str] = None
    prioridad: Optional[int] = None
    valor_maximo: Optional[float] = None
    valor_minimo: Optional[float] = None
    tipo_dato: Optional[str] = None
    fuente: Optional[str] = None
    disponible: bool = False
    frecuencia: Optional[str] = None
    agrupacion: Optional[str] = None
    detalle: Optional[str] = None
    # Disponibilidad por area (DA = Diadema, PDC = Pampa del Castillo)
    disponibilidad: dict[str, bool] = field(default_factory=dict)

    @property
    def es_telemetria(self) -> bool:
        return (self.fuente or "").lower().startswith("telemetr")


@dataclass
class CondicionRegla:
    id_cond: int
    id_regla: str
    orden: int
    id_variable: str
    nombre_variable: str
    tipo_condicion: str
    direccion: str
    operador: Optional[str]
    ventana_min: Optional[float]
    tipo_ventana: str
    operador_logico: Optional[str] = None
    valor_umbral: Optional[float] = None
    pct_cambio: Optional[float] = None
    pct_setpoint: Optional[float] = None
    pct_tolerancia: Optional[float] = None
    id_variable_setpoint: Optional[str] = None
    ventana_referencia_min: Optional[float] = None
    # Texto original del Excel, util para trazabilidad y UI.
    ventana_texto: Optional[str] = None


@dataclass
class AccionRegla:
    id_accion: str
    id_regla: str
    tipo_accion: str
    severidad: str
    canal_notificacion: Optional[str] = None
    destinatario: Optional[str] = None


@dataclass
class Regla:
    id_regla: str
    codigo_regla: str
    nombre: str
    descripcion: str
    sistema: str
    categoria: str
    tipo_regla: str
    condicion_texto: str
    ventana_texto: Optional[str]
    accion_recomendada: str
    estado: str
    condiciones: list[CondicionRegla] = field(default_factory=list)
    acciones: list[AccionRegla] = field(default_factory=list)

    @property
    def severidad(self) -> str:
        orden = ["BAJA", "MEDIA", "ALTA", "CRITICA"]
        sev = [a.severidad for a in self.acciones if a.severidad in orden]
        return max(sev, key=orden.index) if sev else "MEDIA"

    @property
    def aplica_todas_variables(self) -> bool:
        return any(c.id_variable.upper() == "TODAS" for c in self.condiciones)

    def version_hash(self) -> str:
        """SHA-256 de la definicion efectiva de la regla (id_version_regla)."""
        payload = asdict(self)
        payload.pop("acciones", None)
        return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


@dataclass
class Pozo:
    id_pozo: str
    sistema: str
    nombre: Optional[str] = None
    atributos: dict[str, Any] = field(default_factory=dict)


@dataclass
class AlertaGenerada:
    id_alerta: str
    id_regla: str
    id_version_regla: str
    id_ejecucion_batch: str
    id_pozo: str
    severidad: str
    condiciones_disparadas: dict[str, Any]
    fecha_generacion: datetime
    fecha_inicio_evento: datetime
    fecha_fin_evento: datetime
    id_variable: Optional[str] = None
    estado: str = "ACTIVA"
    reconocida_por: Optional[str] = None
    fecha_reconocimiento: Optional[datetime] = None
    fecha_resolucion: Optional[datetime] = None
    notas_resolucion: Optional[str] = None


@dataclass
class EjecucionBatch:
    id_ejecucion_batch: str
    fecha_inicio: datetime
    estado: str
    ventana_datos_desde: datetime
    ventana_datos_hasta: datetime
    ejecutado_por: str
    fecha_fin: Optional[datetime] = None
    total_reglas: int = 0
    total_pozos: int = 0
    alertas_generadas: int = 0
    ref_snapshot_reglas: Optional[str] = None
    log_errores: Optional[str] = None
