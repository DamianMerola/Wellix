"""Configuracion: variables de entorno (.env) + parametros de reglas (YAML)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import yaml

RAIZ = Path(__file__).resolve().parent.parent


def cargar_env(ruta: Path | None = None) -> None:
    """Carga un archivo .env simple (CLAVE=valor) sin pisar variables ya definidas."""
    ruta = ruta or RAIZ / ".env"
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


def _env(clave: str, defecto: Optional[str] = None) -> Optional[str]:
    v = os.environ.get(clave)
    return v if v not in (None, "") else defecto


def _env_bool(clave: str, defecto: bool) -> bool:
    valor = _env(clave)
    if valor is None:
        return defecto
    valor = valor.strip().lower()
    if valor in {"1", "true", "yes", "si", "sí"}:
        return True
    if valor in {"0", "false", "no"}:
        return False
    raise ValueError(f"{clave} debe ser true o false")


@dataclass
class Settings:
    # Conexion Databricks SQL Warehouse
    databricks_host: Optional[str] = None
    databricks_http_path: Optional[str] = None
    databricks_token: Optional[str] = None
    # token | oauth (login en navegador, sin token). Vacio: token si hay, si no oauth.
    databricks_auth: Optional[str] = None
    databricks_oauth_cache: Path = Path.home() / ".wellix" / "databricks_oauth.json"
    # Esquema donde viven las tablas del motor (catalogo.esquema)
    catalogo: str = "main"
    esquema: str = "wellix"
    # Origen de telemetria (formato largo: pozo, timestamp, variable, valor)
    tabla_telemetria: str = "main.wellix.telemetria"
    col_tel_pozo: str = "id_pozo"
    col_tel_ts: str = "timestamp"
    col_tel_variable: str = "id_variable"
    col_tel_valor: str = "valor"
    # Maestro de pozos (externo al motor)
    tabla_pozos: str = "main.wellix.pozo"
    col_pozo_id: str = "id_pozo"
    col_pozo_sistema: str = "sistema"
    col_pozo_nombre: str = "nombre"
    # Backend de datos: "databricks", "local" (CSV/JSON) o "hibrido"
    # (lee pozos/telemetria de Databricks y guarda alertas/batches en local).
    # "sqlserver": origen en Databricks y resultados (alertas, batches, catalogo) en Azure SQL.
    backend: str = "databricks"
    sql_server: Optional[str] = None
    sql_database: Optional[str] = None
    sql_driver: str = "ODBC Driver 17 for SQL Server"
    sql_user: Optional[str] = None
    sql_password: Optional[str] = None
    sql_esquema: str = "dbo"
    # Telemetria BES en Azure SQL (mismo servidor/usuario). Vacio = sin pozos BES.
    bes_sql_database: Optional[str] = None
    bes_tabla: str = "dbo.telemetria_bes"
    # SQL personalizados de origen (opcionales). Si se definen, reemplazan
    # a tabla_telemetria/tabla_pozos. Ver sql/origen_*.sql.
    telemetria_sql: Optional[Path] = None
    pozos_sql: Optional[Path] = None
    zona_horaria: str = "America/Argentina/Buenos_Aires"
    # Latencia del origen (min): el "hasta" por defecto de un batch es ahora - retraso,
    # para no evaluar minutos que todavia no llegaron (R03 dispararia en falso).
    retraso_origen_min: int = 0
    fecha_simulada: Optional[str] = None
    carpeta_local: Path = RAIZ / "datos"
    ruta_excel: Path = RAIZ / "catalogo" / "Modelo_Datos_Motor_Reglas.xlsx"
    ruta_parametros: Path = RAIZ / "config" / "parametros_reglas.yaml"
    origen_catalogo: str = "excel"  # "excel" o "db"
    smtp_host: Optional[str] = None
    smtp_port: int = 587
    smtp_starttls: bool = True
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    email_from: Optional[str] = None
    email_to: Optional[str] = None
    web_url: str = "http://vlargis03.grupocapsa.net/Wellix/"

    def tabla(self, nombre: str) -> str:
        return f"{self.catalogo}.{self.esquema}.{nombre}"

    def ahora(self):
        from datetime import datetime

        if not self.fecha_simulada:
            return datetime.now()
        try:
            fecha = datetime.fromisoformat(self.fecha_simulada)
        except ValueError as exc:
            raise ValueError(
                "WELLIX_FECHA_SIMULADA debe usar formato ISO local, por ejemplo 2026-12-01T00:00:00"
            ) from exc
        if fecha.tzinfo is not None:
            raise ValueError("WELLIX_FECHA_SIMULADA debe ser una fecha local sin zona horaria")
        return fecha

    def hasta_por_defecto(self):
        from datetime import timedelta

        return (self.ahora() - timedelta(minutes=int(self.retraso_origen_min or 0))).replace(second=0, microsecond=0)

    @classmethod
    def desde_env(cls) -> "Settings":
        cargar_env()
        s = cls()
        mapa = {
            "databricks_host": "DATABRICKS_SERVER_HOSTNAME",
            "databricks_http_path": "DATABRICKS_HTTP_PATH",
            "databricks_token": "DATABRICKS_TOKEN",
            "databricks_auth": "DATABRICKS_AUTH",
            "catalogo": "WELLIX_CATALOGO",
            "esquema": "WELLIX_ESQUEMA",
            "tabla_telemetria": "WELLIX_TABLA_TELEMETRIA",
            "col_tel_pozo": "WELLIX_COL_TEL_POZO",
            "col_tel_ts": "WELLIX_COL_TEL_TS",
            "col_tel_variable": "WELLIX_COL_TEL_VARIABLE",
            "col_tel_valor": "WELLIX_COL_TEL_VALOR",
            "tabla_pozos": "WELLIX_TABLA_POZOS",
            "col_pozo_id": "WELLIX_COL_POZO_ID",
            "col_pozo_sistema": "WELLIX_COL_POZO_SISTEMA",
            "col_pozo_nombre": "WELLIX_COL_POZO_NOMBRE",
            "backend": "WELLIX_BACKEND",
            "origen_catalogo": "WELLIX_ORIGEN_CATALOGO",
            "zona_horaria": "WELLIX_ZONA_HORARIA",
            "fecha_simulada": "WELLIX_FECHA_SIMULADA",
            "sql_server": "WELLIX_SQL_SERVER",
            "sql_database": "WELLIX_SQL_DATABASE",
            "sql_driver": "WELLIX_SQL_DRIVER",
            "sql_user": "WELLIX_SQL_USER",
            "sql_password": "WELLIX_SQL_PASSWORD",
            "sql_esquema": "WELLIX_SQL_ESQUEMA",
            "bes_sql_database": "WELLIX_BES_SQL_DATABASE",
            "bes_tabla": "WELLIX_BES_TABLA",
            "smtp_host": "WELLIX_SMTP_HOST",
            "smtp_user": "WELLIX_SMTP_USER",
            "smtp_password": "WELLIX_SMTP_PASSWORD",
            "email_from": "WELLIX_EMAIL_FROM",
            "email_to": "WELLIX_EMAIL_TO",
            "web_url": "WELLIX_WEB_URL",
        }
        for attr, clave in mapa.items():
            setattr(s, attr, _env(clave, getattr(s, attr)))
        try:
            s.smtp_port = int(_env("WELLIX_SMTP_PORT", str(s.smtp_port)))
        except ValueError as exc:
            raise ValueError("WELLIX_SMTP_PORT debe ser un entero") from exc
        if not 1 <= s.smtp_port <= 65535:
            raise ValueError("WELLIX_SMTP_PORT debe estar entre 1 y 65535")
        s.smtp_starttls = _env_bool("WELLIX_SMTP_STARTTLS", s.smtp_starttls)
        if s.fecha_simulada:
            if s.backend == "sqlserver" and not (s.sql_database or "").lower().endswith("_dv"):
                raise ValueError("WELLIX_FECHA_SIMULADA solo se permite con una base SQL Server de desarrollo (*_dv)")
            s.ahora()
        for attr, clave in {
            "carpeta_local": "WELLIX_CARPETA_LOCAL",
            "ruta_excel": "WELLIX_RUTA_EXCEL",
            "ruta_parametros": "WELLIX_RUTA_PARAMETROS",
            "telemetria_sql": "WELLIX_TELEMETRIA_SQL",
            "pozos_sql": "WELLIX_POZOS_SQL",
        }.items():
            v = _env(clave)
            if v:
                p = Path(v)
                setattr(s, attr, p if p.is_absolute() else RAIZ / p)
        s.retraso_origen_min = int(_env("WELLIX_RETRASO_ORIGEN_MIN", str(s.retraso_origen_min)))
        return s


@dataclass
class ParametrosReglas:
    """Valores para los [X] del Excel. Ver config/parametros_reglas.yaml."""

    defaults: dict[str, Any] = field(default_factory=dict)
    evaluacion: dict[str, Any] = field(default_factory=dict)
    reglas: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def cargar(cls, ruta: Path) -> "ParametrosReglas":
        if not ruta.exists():
            return cls()
        data = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
        return cls(
            defaults=data.get("defaults", {}) or {},
            evaluacion=data.get("evaluacion", {}) or {},
            reglas=data.get("reglas", {}) or {},
        )

    def regla(self, id_regla: str) -> dict[str, Any]:
        return self.reglas.get(id_regla, {}) or {}

    def condicion(self, id_regla: str, orden: int) -> dict[str, Any]:
        conds = self.regla(id_regla).get("condiciones", {}) or {}
        return conds.get(orden, conds.get(str(orden), {})) or {}

    def eval(self, clave: str, defecto: Any) -> Any:
        return self.evaluacion.get(clave, defecto)

    def frecuencia_grilla(self, sistema: Optional[str] = None) -> str:
        """evaluacion.frecuencia_grilla: '10min' | 'auto' | {PCP: 60min, BES: 10min, default: 10min}."""
        f = self.evaluacion.get("frecuencia_grilla", "auto")
        if isinstance(f, dict):
            f = f.get(sistema) if sistema in f else f.get("default", "auto")
        return str(f or "auto")
