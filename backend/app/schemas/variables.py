from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


# AIB existe en los datos actuales de dbo.variable (12 filas), por eso se acepta
# ademas de PCP y BES.
Sistema = Literal["PCP", "BES", "AIB"]


class VariableBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    sistema: Sistema
    prioridad: int = Field(ge=1, le=3)
    nombre_variable: str = Field(min_length=1, max_length=400)
    unidad: str = Field(min_length=1, max_length=100)
    tipo_dato: str = Field(min_length=1, max_length=100)
    fuente: str = Field(min_length=1, max_length=400)
    valor_maximo: float
    valor_minimo: float
    frecuencia: str = Field(min_length=1, max_length=100)
    agrupacion: str = Field(min_length=1, max_length=100)
    detalle: str = Field(min_length=1)
    disponible: bool
    disponibilidad: str = Field(min_length=1)

class VariableCreate(VariableBase):
    pass


class VariableUpdate(VariableBase):
    pass


class VariableOut(VariableBase):
    # Permite seguir mostrando datos históricos que todavía tengan unidad NULL.
    unidad: Optional[str] = None
    valor_maximo: Optional[float] = None
    valor_minimo: Optional[float] = None
    frecuencia: Optional[str] = None
    agrupacion: Optional[str] = None
    detalle: Optional[str] = None
    disponible: Optional[bool] = None
    disponibilidad: Optional[str] = None
    id_variable: str
    activo: bool
