import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_auth_db, get_master_db
from app.core.paths import DATA_DIR
from app.core.security import create_access_token, hash_password, utcnow, verify_password
from app.models.emitente import Emitente
from app.models.utilizador import Perfil, Utilizador
from app.models.utilizador_emitente import UtilizadorEmitente
from app.schemas.auth import LoginResponse, MeResponse
from app.schemas.emitente import EmitenteRead
from app.schemas.utilizador import UtilizadorRead
from app.services import auditoria

router = APIRouter(prefix="/api/auth", tags=["auth"])

RECOVERY_FILE = DATA_DIR / "recovery_code.txt"


def gerar_codigo_recuperacao():
    if not RECOVERY_FILE.exists():
        codigo = secrets.token_hex(8).upper()
        RECOVERY_FILE.write_text(codigo)
        print(f"!!! CODIGO DE RECUPERACAO GERADO: {codigo} !!!")


class RecuperarSenha(BaseModel):
    codigo: str
    nova_password: str


@router.post("/recuperar-senha")
def recuperar_senha(
    payload: RecuperarSenha,
    db: Session = Depends(get_auth_db),
):
    if not RECOVERY_FILE.exists():
        raise HTTPException(500, "Sistema sem codigo de recuperacao.")
    codigo_real = RECOVERY_FILE.read_text().strip()
    if payload.codigo.strip().upper() != codigo_real:
        raise HTTPException(400, "Codigo de recuperacao incorreto.")
    admin = db.query(Utilizador).filter(Utilizador.username == "admin").first()
    if not admin:
        raise HTTPException(404, "Admin nao encontrado.")
    admin.password_hash = hash_password(payload.nova_password)
    admin.bloqueado_ate = None
    admin.tentativas_falhadas = 0
    db.commit()
    RECOVERY_FILE.unlink()
    gerar_codigo_recuperacao()
    return {
        "ok": True,
        "mensagem": (
            "Senha do admin redefinida. Guarde o novo codigo de "
            "recuperacao impresso no terminal."
        ),
    }


def _emitentes_do_utilizador(master: Session, user: Utilizador) -> list[Emitente]:
    if user.perfil == Perfil.ADMINISTRADOR:
        return (
            master.query(Emitente)
            .filter(Emitente.ativo.is_(True))
            .order_by(Emitente.nome)
            .all()
        )
    ids = [
        r[0]
        for r in master.query(UtilizadorEmitente.emitente_id)
        .filter(UtilizadorEmitente.utilizador_id == user.id)
        .all()
    ]
    if not ids:
        return []
    return (
        master.query(Emitente)
        .filter(Emitente.id.in_(ids), Emitente.ativo.is_(True))
        .order_by(Emitente.nome)
        .all()
    )


@router.post("/login", response_model=LoginResponse)
def login(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_auth_db),
    master: Session = Depends(get_master_db),
):
    ip = request.client.host if request.client else None
    user = db.query(Utilizador).filter(Utilizador.username == form.username).first()

    if not user or not user.ativo:
        auditoria.registar(
            db, operacao="login_falha", entidade="utilizador",
            detalhes=f"username={form.username}", ip=ip,
        )
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenciais inválidas")

    agora = utcnow()
    if user.bloqueado_ate and user.bloqueado_ate > agora:
        auditoria.registar(db, operacao="login_bloqueado", utilizador=user, ip=ip)
        raise HTTPException(status.HTTP_423_LOCKED, "Conta temporariamente bloqueada")

    if not verify_password(form.password, user.password_hash):
        user.tentativas_falhadas += 1
        if user.tentativas_falhadas >= settings.MAX_LOGIN_ATTEMPTS:
            user.bloqueado_ate = agora + timedelta(minutes=settings.LOCKOUT_MINUTES)
            user.tentativas_falhadas = 0
        db.commit()
        auditoria.registar(db, operacao="login_falha", utilizador=user, ip=ip)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenciais inválidas")

    user.tentativas_falhadas = 0
    user.bloqueado_ate = None
    db.commit()

    token = create_access_token(
        subject=user.username,
        extra={"perfil": user.perfil.value, "uid": user.id},
    )
    auditoria.registar(db, operacao="login_sucesso", utilizador=user, ip=ip)

    emitentes = _emitentes_do_utilizador(master, user)
    return LoginResponse(
        access_token=token,
        utilizador=UtilizadorRead.model_validate(user),
        emitentes=[EmitenteRead.model_validate(e) for e in emitentes],
    )


@router.get("/me", response_model=MeResponse)
def me(
    user: Utilizador = Depends(get_current_user),
    master: Session = Depends(get_master_db),
):
    emitentes = _emitentes_do_utilizador(master, user)
    return MeResponse(
        utilizador=UtilizadorRead.model_validate(user),
        emitentes=[EmitenteRead.model_validate(e) for e in emitentes],
    )