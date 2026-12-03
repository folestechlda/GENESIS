from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ContaBancariaBase(BaseModel):
    banco: str = Field(min_length=1, max_length=100)
    titular: str = Field(min_length=1, max_length=200)
    conta: str = Field(min_length=1, max_length=50)
    nib: str | None = Field(default=None, max_length=30)
    swift: str | None = Field(default=None, max_length=11)
    principal: bool = False
    ativo: bool = True


class ContaBancariaCreate(ContaBancariaBase):
    pass


class ContaBancariaUpdate(BaseModel):
    banco: str | None = Field(default=None, max_length=100)
    titular: str | None = Field(default=None, max_length=200)
    conta: str | None = Field(default=None, max_length=50)
    nib: str | None = Field(default=None, max_length=30)
    swift: str | None = Field(default=None, max_length=11)
    principal: bool | None = None
    ativo: bool | None = None


class ContaBancariaRead(ContaBancariaBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    empresa_id: int
    criado_em: datetime