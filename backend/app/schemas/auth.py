from pydantic import BaseModel

from app.schemas.emitente import EmitenteRead
from app.schemas.utilizador import UtilizadorRead


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    utilizador: UtilizadorRead
    emitentes: list[EmitenteRead]


class MeResponse(BaseModel):
    utilizador: UtilizadorRead
    emitentes: list[EmitenteRead]