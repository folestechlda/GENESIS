from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_perfis
from app.core.database import get_master_db, SessionLocal
from app.core.tenant import registry
from app.models.emitente import Emitente
from app.models.utilizador import Perfil, Utilizador
from app.schemas.emitente import EmitenteCreate, EmitenteRead, EmitenteUpdate
from app.services import auditoria
from app.services import tenant_setup

router = APIRouter(prefix="/api/emitentes", tags=["emitentes"])

_admin = require_perfis(Perfil.ADMINISTRADOR)


def _log_auditoria(operacao: str, entidade: str, entidade_id: int, detalhes: str, utilizador, ip):
    try:
        with SessionLocal() as db_aud:
            auditoria.registar(
                db_aud, operacao=operacao, utilizador=utilizador,
                entidade=entidade, entidade_id=entidade_id,
                detalhes=detalhes, ip=ip,
            )
    except Exception:
        pass


@router.get("", response_model=list[EmitenteRead])
def listar(
    apenas_ativos: bool = False,
    db: Session = Depends(get_master_db),
    _: Utilizador = Depends(get_current_user),
):
    q = db.query(Emitente)
    if apenas_ativos:
        q = q.filter(Emitente.ativo.is_(True))
    return q.order_by(Emitente.nome).all()


@router.get("/{emitente_id}", response_model=EmitenteRead)
def obter(
    emitente_id: int,
    db: Session = Depends(get_master_db),
    _: Utilizador = Depends(get_current_user),
):
    e = db.get(Emitente, emitente_id)
    if not e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Emitente nao encontrado")
    return e


@router.post("", response_model=EmitenteRead, status_code=201)
def criar(
    payload: EmitenteCreate,
    request: Request,
    db: Session = Depends(get_master_db),
    user: Utilizador = Depends(_admin),
):
    existe = db.query(Emitente).filter(Emitente.nuit == payload.nuit).first()
    if existe:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Ja existe um emitente com este NUIT")

    e = Emitente(
        nome=payload.nome,
        nuit=payload.nuit,
        db_filename="",
        ativo=True,
    )
    db.add(e)
    db.flush()

    # Cria o ficheiro SQLite + schema + seeds + Empresa pré-preenchida
    path = tenant_setup.criar_tenant_db(
        e.id,
        empresa_data={"nome": payload.nome, "nuit": payload.nuit},
    )
    e.db_filename = path.name

    db.commit()
    db.refresh(e)
    registry.dispose(e.id)

    _log_auditoria(
        "criar_emitente", "emitente", e.id,
        f"{e.nome} (NUIT {e.nuit})", user,
        request.client.host if request.client else None,
    )
    return e


@router.patch("/{emitente_id}", response_model=EmitenteRead)
def atualizar(
    emitente_id: int,
    payload: EmitenteUpdate,
    request: Request,
    db: Session = Depends(get_master_db),
    user: Utilizador = Depends(_admin),
):
    e = db.get(Emitente, emitente_id)
    if not e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Emitente nao encontrado")

    dados = payload.model_dump(exclude_unset=True)

    if "nuit" in dados and dados["nuit"] != e.nuit:
        existe = (
            db.query(Emitente)
            .filter(Emitente.nuit == dados["nuit"], Emitente.id != e.id)
            .first()
        )
        if existe:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "NUIT ja registado")

    for k, v in dados.items():
        setattr(e, k, v)
    db.commit()
    db.refresh(e)

    _log_auditoria(
        "atualizar_emitente", "emitente", e.id,
        "", user,
        request.client.host if request.client else None,
    )
    return e


@router.post("/{emitente_id}/seed", response_model=EmitenteRead)
def seed_existente(
    emitente_id: int,
    request: Request,
    db: Session = Depends(get_master_db),
    user: Utilizador = Depends(_admin),
):
    """Popula um tenant já criado mas vazio com os dados padrão
    (impostos, moedas, métodos, séries, unidades, Consumidor Final, Empresa).
    Idempotente: pode ser chamado várias vezes."""
    e = db.get(Emitente, emitente_id)
    if not e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Emitente nao encontrado")

    try:
        tenant_setup.seed_existing_tenant(
            e.id,
            empresa_data={"nome": e.nome, "nuit": e.nuit},
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))

    _log_auditoria(
        "seed_emitente", "emitente", e.id,
        f"{e.nome}", user,
        request.client.host if request.client else None,
    )
    return e

@router.delete("/{emitente_id}", status_code=204)
def remover(
    emitente_id: int,
    request: Request,
    db: Session = Depends(get_master_db),
    user: Utilizador = Depends(_admin),
):
    """Remove um emitente (e o respetivo ficheiro .db).

    Bloqueia a remoção do emitente #1 (é a tenant legada).
    """
    if emitente_id == 1:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "O emitente #1 (legado) nao pode ser removido",
        )

    e = db.get(Emitente, emitente_id)
    if not e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Emitente nao encontrado")

    # Dispor engine e apagar ficheiro SQLite
    registry.dispose(emitente_id)
    db_path = tenant_setup.db_path(emitente_id)
    try:
        if db_path.exists():
            db_path.unlink()
    except OSError as exc:
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            f"Falha ao apagar {db_path.name}: {exc}",
        )

    nome = e.nome
    db.delete(e)
    db.commit()

    _log_auditoria(
        "remover_emitente", "emitente", emitente_id,
        f"{nome}", user,
        request.client.host if request.client else None,
    )
    return None