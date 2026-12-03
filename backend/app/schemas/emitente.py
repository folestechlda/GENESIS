from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EmitenteBase(BaseModel):
    nome: str = Field(min_length=1, max_length=200)
    nuit: str = Field(min_length=3, max_length=20)


class EmitenteCreate(EmitenteBase):
    pass


class EmitenteUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=200)
    nuit: str | None = Field(default=None, min_length=3, max_length=20)
    ativo: bool | None = None


class EmitenteRead(EmitenteBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    db_filename: str
    ativo: bool
    criado_em: datetime