from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from app.api.deps import require_perfis
from app.core.database import get_auth_db, get_master_db
from app.core.security import hash_password
from app.models.utilizador import Perfil, Utilizador
from app.models.utilizador_emitente import UtilizadorEmitente
from app.schemas.utilizador import UtilizadorCreate, UtilizadorRead, UtilizadorUpdate
from app.services import auditoria

router = APIRouter(prefix="/api/utilizadores", tags=["utilizadores"])
_admin = require_perfis(Perfil.ADMINISTRADOR)


def _emitentes_do_utilizador(master: Session, user_id: int) -> list[int]:
    return [
        r[0]
        for r in master.query(UtilizadorEmitente.emitente_id)
        .filter(UtilizadorEmitente.utilizador_id == user_id)
        .all()
    ]


def _to_read(user: Utilizador, master: Session) -> UtilizadorRead:
    return UtilizadorRead(
        id=user.id,
        username=user.username,
        nome_completo=user.nome_completo,
        perfil=user.perfil,
        ativo=user.ativo,
        criado_em=user.criado_em,
        emitentes_ids=_emitentes_do_utilizador(master, user.id),
    )


def _definir_emitentes(master: Session, user_id: int, emitentes_ids: list[int]) -> None:
    master.query(UtilizadorEmitente).filter(
        UtilizadorEmitente.utilizador_id == user_id
    ).delete()
    for eid in emitentes_ids:
        master.add(UtilizadorEmitente(utilizador_id=user_id, emitente_id=eid))
    master.commit()


@router.get("", response_model=list[UtilizadorRead])
def listar(
    db: Session = Depends(get_auth_db),
    master: Session = Depends(get_master_db),
    _: Utilizador = Depends(_admin),
):
    users = db.query(Utilizador).order_by(Utilizador.nome_completo).all()
    return [_to_read(u, master) for u in users]


@router.post("", response_model=UtilizadorRead, status_code=201)
def criar(
    payload: UtilizadorCreate,
    request: Request,
    db: Session = Depends(get_auth_db),
    master: Session = Depends(get_master_db),
    user: Utilizador = Depends(_admin),
):
    existe = db.query(Utilizador).filter(Utilizador.username == payload.username).first()
    if existe:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Username ja existe")

    if payload.perfil != Perfil.ADMINISTRADOR and not payload.emitentes_ids:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Utilizador não-admin precisa de pelo menos 1 emitente",
        )

    novo = Utilizador(
        username=payload.username,
        nome_completo=payload.nome_completo,
        password_hash=hash_password(payload.password),
        perfil=payload.perfil,
        ativo=payload.ativo,
    )
    db.add(novo)
    db.commit()
    db.refresh(novo)

    if novo.perfil != Perfil.ADMINISTRADOR and payload.emitentes_ids:
        _definir_emitentes(master, novo.id, payload.emitentes_ids)

    auditoria.registar(
        db, operacao="criar_utilizador", utilizador=user,
        entidade="utilizador", entidade_id=novo.id,
        detalhes=f"username={novo.username}",
        ip=request.client.host if request.client else None,
    )
    return _to_read(novo, master)


@router.patch("/{utilizador_id}", response_model=UtilizadorRead)
def atualizar(
    utilizador_id: int,
    payload: UtilizadorUpdate,
    request: Request,
    db: Session = Depends(get_auth_db),
    master: Session = Depends(get_master_db),
    user: Utilizador = Depends(_admin),
):
    alvo = db.get(Utilizador, utilizador_id)
    if not alvo:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Utilizador nao encontrado")

    dados = payload.model_dump(exclude_unset=True)

    if alvo.id == user.id and dados.get("ativo") is False:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Nao pode desativar a sua propria conta.",
        )

    if "password" in dados and dados["password"]:
        alvo.password_hash = hash_password(dados["password"])
    if "nome_completo" in dados:
        alvo.nome_completo = dados["nome_completo"]
    if "perfil" in dados:
        alvo.perfil = dados["perfil"]
    if "ativo" in dados:
        alvo.ativo = dados["ativo"]

    db.commit()
    db.refresh(alvo)

    if dados.get("emitentes_ids") is not None and alvo.perfil != Perfil.ADMINISTRADOR:
        _definir_emitentes(master, alvo.id, dados["emitentes_ids"])

    auditoria.registar(
        db, operacao="atualizar_utilizador", utilizador=user,
        entidade="utilizador", entidade_id=alvo.id,
        ip=request.client.host if request.client else None,
    )
    return _to_read(alvo, master)