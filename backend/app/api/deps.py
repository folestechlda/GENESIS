from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_auth_db, get_master_db
from app.core.security import decode_token
from app.models.utilizador import Perfil, Utilizador
from app.models.utilizador_emitente import UtilizadorEmitente

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(
    request: Request,
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_auth_db),
    master: Session = Depends(get_master_db),
) -> Utilizador:
    try:
        payload = decode_token(token)
    except ValueError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token inválido")
    sub = payload.get("sub")
    if not sub:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token inválido")
    user = db.query(Utilizador).filter(Utilizador.username == sub).first()
    if not user or not user.ativo:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Utilizador inválido")

    # Admin vê todos os emitentes. Não-admin só os que lhe foram atribuídos.
    tenant_header = request.headers.get("X-Emitente-ID")
    if tenant_header and user.perfil != Perfil.ADMINISTRADOR:
        try:
            eid = int(tenant_header)
        except ValueError:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Header X-Emitente-ID inválido")
        assoc = (
            master.query(UtilizadorEmitente)
            .filter(
                UtilizadorEmitente.utilizador_id == user.id,
                UtilizadorEmitente.emitente_id == eid,
            )
            .first()
        )
        if not assoc:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                "Sem acesso a este emitente",
            )

    return user


def require_perfis(*perfis: Perfil):
    def checker(user: Utilizador = Depends(get_current_user)) -> Utilizador:
        if user.perfil not in perfis:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Sem permissão")
        return user

    return checker