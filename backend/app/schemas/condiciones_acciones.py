from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


# Valores observados en dbo.condicion_regla / dbo.accion_regla.
TipoCondicion = Literal[
    "CONGELADA", "DESVIACION", "ESTABILIDAD", "FLUCTUACION",
    "PCT_SETPOINT", "SIN_DATOS", "TASA_CAMBIO", "UMBRAL",
]
Direccion = Literal[
    "BAJA", "BAJA/ESTABLE", "CUALQUIERA", "ESTABLE",
    "FLUCTUA", "SUBE", "SUBE/ESTABLE",
]
Operador = Literal["<", "<=", ">", ">=", "==", "< O >"]
TipoVentana = Literal["DENTRO_DE", "INSTANTANEA", "SOSTENIDA"]
OperadorLogico = Literal["Y", "O"]
Severidad = Literal["ALTA", "MEDIA", "BAJA"]
TipoAccion = Literal["ALERTA"]


class CondicionBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    orden: int = Field(ge=1)
    # id de dbo.variable o el comodin "TODAS"
    id_variable: str = Field(min_length=1, max_length=100)
    tipo_condicion: TipoCondicion
    direccion: Direccion
    operador: Optional[Operador] = None
    ventana_min: Optional[float] = Field(default=None, ge=0)
    tipo_ventana: TipoVentana
    operador_logico: Optional[OperadorLogico] = None
    valor_umbral: Optional[float] = None
    pct_cambio: Optional[float] = None
    pct_setpoint: Optional[float] = None
    pct_tolerancia: Optional[float] = None
    id_variable_setpoint: Optional[str] = Field(default=None, max_length=100)
    ventana_referencia_min: Optional[float] = Field(default=None, ge=0)
    ventana_texto: Optional[str] = Field(default=None, max_length=800)

    @field_validator("id_variable_setpoint", "ventana_texto")
    @classmethod
    def vacio_a_none(cls, v):
        return v or None


class CondicionCreate(CondicionBase):
    pass


class CondicionUpdate(CondicionBase):
    pass


class CondicionOut(CondicionBase):
    id_cond: int
    id_regla: str
    nombre_variable: Optional[str] = None
    activo: bool = True


class AccionBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    tipo_accion: TipoAccion
    severidad: Severidad
    canal_notificacion: str = Field(min_length=1, max_length=200)
    destinatario: Optional[str] = None

    @field_validator("destinatario")
    @classmethod
    def vacio_a_none(cls, v):
        return v or None


class AccionCreate(AccionBase):
    pass


class AccionUpdate(AccionBase):
    pass


class AccionOut(AccionBase):
    id_accion: str
    id_regla: str
    activo: bool = True
