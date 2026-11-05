from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


# AIB existe en los datos actuales de dbo.variable (12 filas), por eso se acepta
# ademas de PCP y BES.
Sistema = Literal["PCP", "BES", "AIB"]


class VariableBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    sistema: Sistema
    prioridad: int = Field(ge=1, le=3)
    nombre_variable: str = Field(min_length=1, max_length=400)
    unidad: Optional[str] = Field(default=None, max_length=100)
    tipo_dato: str = Field(min_length=1, max_length=100)
    fuente: str = Field(min_length=1, max_length=400)

    @field_validator("unidad")
    @classmethod
    def unidad_vacia_a_none(cls, v):
        return v or None


class VariableCreate(VariableBase):
    pass


class VariableUpdate(VariableBase):
    pass


class VariableOut(VariableBase):
    id_variable: str
    activo: bool
