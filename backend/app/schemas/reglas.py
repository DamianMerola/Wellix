from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


Sistema = Literal["PCP", "BES", "AIB", "TODOS"]
TipoRegla = Literal["Simple", "Compuesta"]
EstadoRegla = Literal["BORRADOR", "ACTIVA", "INACTIVA"]


class ReglaBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    codigo_regla: Optional[str] = Field(default=None, max_length=100)
    nombre: str = Field(min_length=1, max_length=800)
    descripcion: Optional[str] = None
    sistema: Sistema
    categoria: str = Field(min_length=1, max_length=200)
    tipo_regla: TipoRegla
    condicion_texto: Optional[str] = None
    ventana_texto: Optional[str] = Field(default=None, max_length=800)
    accion_recomendada: Optional[str] = None

    @field_validator(
        "codigo_regla", "descripcion", "condicion_texto",
        "ventana_texto", "accion_recomendada",
    )
    @classmethod
    def vacio_a_none(cls, v):
        return v or None


class ReglaCreate(ReglaBase):
    pass


class ReglaUpdate(ReglaBase):
    pass


class ReglaOut(ReglaBase):
    id_regla: str
    estado: str
