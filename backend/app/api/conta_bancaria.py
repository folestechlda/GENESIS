from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_perfis
from app.core.database import get_db
from app.models.conta_bancaria import ContaBancaria
from app.models.empresa import Empresa
from app.models.utilizador import Perfil, Utilizador
from app.schemas.conta_bancaria import (
    ContaBancariaCreate,
    ContaBancariaRead,
    ContaBancariaUpdate,
)
from app.services import auditoria

router = APIRouter(prefix="/api/empresa/contas", tags=["empresa"])
_admin = require_perfis(Perfil.ADMINISTRADOR)


def _empresa_atual(db: Session) -> Empresa:
    e = db.query(Empresa).order_by(Empresa.id).first()
    if not e:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Configure primeiro os dados do emitente.",
        )
    return e


@router.get("", response_model=list[ContaBancariaRead])
def listar(
    db: Session = Depends(get_db),
    _: Utilizador = Depends(get_current_user),
):
    return _empresa_atual(db).contas_bancarias


@router.post("", response_model=ContaBancariaRead, status_code=201)
def criar(
    payload: ContaBancariaCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: Utilizador = Depends(_admin),
):
    empresa = _empresa_atual(db)

    # Se marcada como principal, desmarca as outras
    if payload.principal:
        for c in empresa.contas_bancarias:
            c.principal = False

    nova = ContaBancaria(
        empresa_id=empresa.id,
        **payload.model_dump(),
    )
    db.add(nova)
    db.commit()
    db.refresh(nova)

    auditoria.registar(
        db, operacao="criar_conta_bancaria", utilizador=user,
        entidade="conta_bancaria", entidade_id=nova.id,
        detalhes=f"{nova.banco} / {nova.conta}",
        ip=request.client.host if request.client else None,
    )
    return nova


@router.patch("/{conta_id}", response_model=ContaBancariaRead)
def atualizar(
    conta_id: int,
    payload: ContaBancariaUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: Utilizador = Depends(_admin),
):
    empresa = _empresa_atual(db)
    conta = next((c for c in empresa.contas_bancarias if c.id == conta_id), None)
    if not conta:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conta não encontrada")

    dados = payload.model_dump(exclude_unset=True)

    if dados.get("principal") is True:
        for c in empresa.contas_bancarias:
            c.principal = False

    for k, v in dados.items():
        setattr(conta, k, v)

    db.commit()
    db.refresh(conta)

    auditoria.registar(
        db, operacao="atualizar_conta_bancaria", utilizador=user,
        entidade="conta_bancaria", entidade_id=conta.id,
        ip=request.client.host if request.client else None,
    )
    return conta


@router.delete("/{conta_id}", status_code=204)
def eliminar(
    conta_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: Utilizador = Depends(_admin),
):
    empresa = _empresa_atual(db)
    conta = next((c for c in empresa.contas_bancarias if c.id == conta_id), None)
    if not conta:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conta não encontrada")

    db.delete(conta)
    db.commit()

    auditoria.registar(
        db, operacao="eliminar_conta_bancaria", utilizador=user,
        entidade="conta_bancaria", entidade_id=conta_id,
        ip=request.client.host if request.client else None,
    )
    return None