from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.models.pagamento import Pagamento
from app.api.deps import get_current_user, require_perfis
from app.core.config import settings
from app.core.database import get_db
from app.core.security import utcnow
from app.models.artigo import Artigo
from app.models.cliente import Cliente
from app.models.empresa import Empresa
from app.models.documento import (
    Documento,
    EstadoDocumento,
    LinhaDocumento,
    TipoDocumentoFiscal,
)
from app.models.imposto import Imposto
from app.models.moeda import Moeda
from app.models.serie import Serie
from app.models.unidade import Unidade
from app.models.utilizador import Perfil, Utilizador
from app.schemas.documento import (
    DocumentoAnular,
    DocumentoConverter,
    DocumentoCreate,
    DocumentoRead,
    DocumentoUpdate,
    LinhaCreate,
)
from app.services import auditoria
from app.services import assinatura, pdf
from app.services.numeracao import (
    atribuir_numero,
    formatar_numero,
    obter_serie_ativa,
    validar_data_nao_anterior,
)
from app.models.pagamento import Pagamento

router = APIRouter(prefix="/api/documentos", tags=["documentos"])

_pode_faturar = require_perfis(Perfil.ADMINISTRADOR, Perfil.FATURACAO)


def _round_2(v: Decimal) -> Decimal:
    return v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _round_4(v: Decimal) -> Decimal:
    return v.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def _obter_ou_404(db: Session, doc_id: int) -> Documento:
    d = db.get(Documento, doc_id)
    if not d:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Documento nao encontrado")
    return d


def _garantir_rascunho(d: Documento) -> None:
    if d.estado != EstadoDocumento.RASCUNHO:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Documento em estado '{d.estado.value}' nao pode ser alterado",
        )
    # Documentos com data anterior a hoje sao imutaveis (regra fiscal)
    from datetime import date
    if d.data_documento and d.data_documento < date.today():
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Documentos com data anterior a hoje nao podem ser alterados",
        )


_TIPOS_NAO_FISCAIS = {
    TipoDocumentoFiscal.COT,
    TipoDocumentoFiscal.PRO,
    TipoDocumentoFiscal.GR,
    TipoDocumentoFiscal.PO,
    TipoDocumentoFiscal.OS,
    TipoDocumentoFiscal.RQ,
}

_TIPOS_COM_ORIGEM = {
    TipoDocumentoFiscal.NC,
    TipoDocumentoFiscal.ND,
    TipoDocumentoFiscal.RC,
}

_TIPOS_CONVERTIVEIS = {
    TipoDocumentoFiscal.PO,
    TipoDocumentoFiscal.OS,
    TipoDocumentoFiscal.RQ,
}

_TIPOS_DESTINO_CONVERSAO = {
    TipoDocumentoFiscal.FT,
    TipoDocumentoFiscal.VD,
    TipoDocumentoFiscal.FS,
}


def _e_fiscal(tipo: TipoDocumentoFiscal) -> bool:
    return tipo not in _TIPOS_NAO_FISCAIS


def _validar_documento_origem(
    db: Session, tipo: TipoDocumentoFiscal, origem_id: int | None
) -> Documento | None:
    if tipo not in _TIPOS_COM_ORIGEM:
        return None
    if not origem_id:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"{tipo.value} exige documento_origem_id",
        )
    origem = db.get(Documento, origem_id)
    if not origem:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Documento de origem nao encontrado")
    if origem.estado != EstadoDocumento.FINALIZADO:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Documento de origem tem de estar finalizado",
        )
    if origem.tipo_documento not in (
        TipoDocumentoFiscal.FT,
        TipoDocumentoFiscal.VD,
        TipoDocumentoFiscal.FS,
    ):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Apenas FT, VD ou FS podem ser origem de NC/ND/RC",
        )
    return origem


def _validar_linha_origem(
    db: Session, origem: Documento | None, origem_linha_id: int | None
):
    if origem_linha_id is None:
        return
    if origem is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Linha refere origem mas o documento nao tem documento_origem_id",
        )
    linha = db.get(LinhaDocumento, origem_linha_id)
    if not linha:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Linha de origem {origem_linha_id} nao encontrada",
        )
    if linha.documento_id != origem.id:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Linha de origem nao pertence ao documento de origem",
        )


def _moeda_base(db: Session) -> Moeda:
    m = db.query(Moeda).filter(Moeda.base.is_(True)).first()
    if not m:
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Moeda base (MZN) nao configurada",
        )
    return m


def _snapshot_cliente(db: Session, cliente_id: int | None) -> dict:
    if cliente_id is None:
        cf = db.query(Cliente).filter(Cliente.consumidor_final.is_(True)).first()
        if not cf:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "Cliente obrigatorio (e consumidor final nao existe)",
            )
        cliente = cf
    else:
        cliente = db.get(Cliente, cliente_id)
        if not cliente:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cliente inexistente")
    if not cliente.ativo:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cliente inativo")
    return {
        "cliente_id": cliente.id,
        "cliente_nome": cliente.nome,
        "cliente_nuit": cliente.nuit,
        "cliente_morada": cliente.morada,
        "cliente_numero": cliente.numero_formatado,
        "cliente_contacto": cliente.telefone,
    }


def _validar_linha(db: Session, linha: LinhaCreate, data_doc: date) -> tuple[Artigo, Imposto, Unidade]:
    artigo = db.get(Artigo, linha.artigo_id)
    if not artigo:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Artigo {linha.artigo_id} inexistente")
    if not artigo.ativo:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Artigo {artigo.codigo} inativo")

    imposto = db.get(Imposto, artigo.imposto_id)
    if not imposto or not imposto.ativo:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Imposto do artigo {artigo.codigo} invalido",
        )
    if imposto.vigencia_inicio > data_doc:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Imposto {imposto.codigo} ainda nao esta em vigor",
        )
    if imposto.vigencia_fim and imposto.vigencia_fim < data_doc:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Imposto {imposto.codigo} expirou em {imposto.vigencia_fim}",
        )

    unidade = db.get(Unidade, artigo.unidade_id)
    if not unidade:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unidade do artigo inexistente")

    return artigo, imposto, unidade


def _calcular_e_snapshot_linha(
    db: Session,
    linha_orm: LinhaDocumento,
    linha_in: LinhaCreate,
    data_doc: date,
    origem: Documento | None = None,
    preco_inclui_iva: bool = True,
) -> None:
    artigo, imposto, unidade = _validar_linha(db, linha_in, data_doc)
    _validar_linha_origem(db, origem, linha_in.documento_origem_linha_id)

    preco_base = (
        Decimal(linha_in.preco_unitario)
        if linha_in.preco_unitario is not None
        else Decimal(artigo.preco_unitario)
    )
    taxa = Decimal(imposto.percentagem)

    if preco_inclui_iva:
        preco_com_iva = preco_base
    else:
        preco_com_iva = _round_4(
            preco_base * (Decimal("1") + taxa / Decimal("100"))
        )

    qty_int = int(linha_in.quantidade)
    if qty_int <= 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Quantidade deve ser >= 1")
    qty_dec = Decimal(qty_int)
    desc_pct = Decimal(linha_in.desconto_percentual)

    total_bruto = _round_2(preco_com_iva * qty_dec)
    desc_valor = _round_2(total_bruto * desc_pct / Decimal("100"))
    total_final = _round_2(total_bruto - desc_valor)

    divisor = Decimal("1") + taxa / Decimal("100")
    base_final = _round_2(total_final / divisor)
    iva = _round_2(total_final - base_final)

    # Se a linha referencia uma linha original (NC/ND), usa a descrição original
    # senão usa a descrição atual do artigo
    if linha_in.documento_origem_linha_id:
        linha_origem = db.get(LinhaDocumento, linha_in.documento_origem_linha_id)
        descricao_snapshot = linha_origem.descricao if linha_origem else artigo.descricao
    else:
        descricao_snapshot = artigo.descricao

    linha_orm.codigo = artigo.codigo
    linha_orm.descricao = descricao_snapshot
    linha_orm.unidade = unidade.codigo
    linha_orm.documento_origem_linha_id = linha_in.documento_origem_linha_id
    linha_orm.quantidade = qty_int
    linha_orm.preco_unitario = _round_4(preco_com_iva)
    linha_orm.desconto_percentual = desc_pct
    linha_orm.taxa_iva = taxa
    linha_orm.base_tributavel = base_final
    linha_orm.valor_iva = iva
    linha_orm.total_linha = total_final

def _recalcular_totais(db: Session, doc: Documento) -> None:
    subtotal = sum((l.base_tributavel for l in doc.linhas), Decimal("0"))
    iva_bruto = sum((l.valor_iva for l in doc.linhas), Decimal("0"))

    if doc.desconto_global_percentual > 0 and subtotal > 0:
        desc_base = _round_2(subtotal * doc.desconto_global_percentual / Decimal("100"))
        base_pos = subtotal - desc_base
        ratio = base_pos / subtotal
        iva_pos = _round_2(iva_bruto * ratio)
    else:
        desc_base = Decimal("0")
        base_pos = subtotal
        iva_pos = iva_bruto

    doc.subtotal = subtotal
    doc.desconto_global_valor = desc_base
    doc.total_iva = iva_pos
    doc.total = base_pos + iva_pos


def _substituir_linhas(
    db: Session,
    doc: Documento,
    linhas_in,
    origem: Documento | None = None,
    preco_inclui_iva: bool = True,
) -> None:
    requer_origem = origem is not None and doc.tipo_documento in (
        TipoDocumentoFiscal.NC,
        TipoDocumentoFiscal.ND,
    )
    for l in list(doc.linhas):
        db.delete(l)
    db.flush()
    for li in linhas_in:
        if isinstance(li, dict):
            li = LinhaCreate(**li)
        if requer_origem and li.documento_origem_linha_id is None:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f"Linhas de {doc.tipo_documento.value} exigem documento_origem_linha_id",
            )
        nova = LinhaDocumento(documento_id=doc.id, artigo_id=li.artigo_id)
        db.add(nova)
        _calcular_e_snapshot_linha(
            db, nova, li, doc.data_documento,
            origem=origem,
            preco_inclui_iva=preco_inclui_iva,
        )
    db.flush()
    db.refresh(doc)

# ---------------------------------------------------------------- endpoints


@router.get("", response_model=list[DocumentoRead])
def listar(
    tipo: TipoDocumentoFiscal | None = None,
    estado: EstadoDocumento | None = None,
    serie_id: int | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
    _: Utilizador = Depends(get_current_user),
):
    query = db.query(Documento)
    if tipo:
        query = query.filter(Documento.tipo_documento == tipo)
    if estado:
        query = query.filter(Documento.estado == estado)
    if serie_id:
        query = query.filter(Documento.serie_id == serie_id)
    if data_inicio:
        query = query.filter(Documento.data_documento >= data_inicio)
    if data_fim:
        query = query.filter(Documento.data_documento <= data_fim)
    if q:
        search = f"%{q}%"
        query = query.filter(
            (Documento.numero_formatado.ilike(search)) |
            (Documento.cliente_nome.ilike(search)) |
            (Documento.cliente_nuit.ilike(search))
        )
    return query.order_by(Documento.id.desc()).all()


@router.get("/origens-abertas", response_model=list[DocumentoRead])
def listar_origens_abertas(
    db: Session = Depends(get_db),
    _: Utilizador = Depends(get_current_user),
):
    """PO/OS/RQ finalizados que ainda nao foram convertidos em fatura."""
    return (
        db.query(Documento)
        .filter(
            Documento.tipo_documento.in_(
                [TipoDocumentoFiscal.PO, TipoDocumentoFiscal.OS, TipoDocumentoFiscal.RQ]
            ),
            Documento.estado == EstadoDocumento.FINALIZADO,
            Documento.documento_destino_id.is_(None),
        )
        .order_by(Documento.id.desc())
        .all()
    )


@router.get("/{doc_id}", response_model=DocumentoRead)
def obter(
    doc_id: int,
    db: Session = Depends(get_db),
    _: Utilizador = Depends(get_current_user),
):
    return _obter_ou_404(db, doc_id)


@router.post("", response_model=DocumentoRead, status_code=201)
def criar(
    payload: DocumentoCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: Utilizador = Depends(_pode_faturar),
):
    serie = obter_serie_ativa(db, payload.serie_id, payload.tipo_documento)

    origem = _validar_documento_origem(
        db, payload.tipo_documento, payload.documento_origem_id
    )

    # Se estiver a criar uma fatura (FT/VD/FS) a partir de PO/OS/RQ,
    # marca a origem como convertida e herda a referência certa.
    origem_comercial: Documento | None = None
    if payload.tipo_documento in _TIPOS_DESTINO_CONVERSAO and payload.documento_origem_id:
        origem_comercial = db.get(Documento, payload.documento_origem_id)
        if origem_comercial and origem_comercial.tipo_documento in _TIPOS_CONVERTIVEIS:
            if origem_comercial.documento_destino_id is not None:
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST,
                    f"Documento de origem ja convertido em #{origem_comercial.documento_destino_id}",
                )
            if origem_comercial.tipo_documento == TipoDocumentoFiscal.PO and not payload.ordem_compra:
                payload.ordem_compra = origem_comercial.numero_formatado
            elif origem_comercial.tipo_documento == TipoDocumentoFiscal.OS and not payload.ordem_servico:
                payload.ordem_servico = origem_comercial.numero_formatado
            elif origem_comercial.tipo_documento == TipoDocumentoFiscal.RQ and not payload.requisicao:
                payload.requisicao = origem_comercial.numero_formatado

    moeda = _moeda_base(db)
    cliente_snap = _snapshot_cliente(db, payload.cliente_id)

    if origem is not None and payload.cliente_id is None:
        cliente_snap = {
            "cliente_id": origem.cliente_id,
            "cliente_nome": origem.cliente_nome,
            "cliente_nuit": origem.cliente_nuit,
            "cliente_morada": origem.cliente_morada,
            "cliente_numero": origem.cliente_numero,
            "cliente_contacto": origem.cliente_contacto,
        }

    doc = Documento(
        tipo_documento=payload.tipo_documento,
        fiscal=_e_fiscal(payload.tipo_documento),
        serie_id=serie.id,
        numero=0,
        numero_formatado="",
        data_documento=payload.data_documento,
        data_vencimento=payload.data_vencimento,
        condicao_pagamento=payload.condicao_pagamento,
        moeda_id=moeda.id,
        taxa_cambio=Decimal("1"),
        estado=EstadoDocumento.RASCUNHO,
        desconto_global_percentual=payload.desconto_global_percentual,
        observacoes=payload.observacoes,
        documento_origem_id=payload.documento_origem_id,
        criado_por_id=user.id,
        ordem_servico=payload.ordem_servico,
        ordem_compra=payload.ordem_compra,
        requisicao=payload.requisicao,
        doc_origem_ref=payload.doc_origem_ref,
        **cliente_snap,
    )
    db.add(doc)
    db.flush()

    _substituir_linhas(
        db, doc, payload.linhas,
        origem=origem,
        preco_inclui_iva=payload.preco_inclui_iva,
    )
    _recalcular_totais(db, doc)

    # Marca a origem comercial como convertida (mesma transação)
    if origem_comercial is not None:
        origem_comercial.documento_destino_id = doc.id

    db.commit()
    db.refresh(doc)

    auditoria.registar(
        db, operacao="criar_documento_rascunho", utilizador=user,
        entidade="documento", entidade_id=doc.id,
        detalhes=f"tipo={doc.tipo_documento.value}",
        ip=request.client.host if request.client else None,
    )
    return doc

@router.patch("/{doc_id}", response_model=DocumentoRead)
def atualizar(
    doc_id: int,
    payload: DocumentoUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: Utilizador = Depends(_pode_faturar),
):
    doc = _obter_ou_404(db, doc_id)
    _garantir_rascunho(doc)

    dados = payload.model_dump(exclude_unset=True)

    if "cliente_id" in dados:
        snap = _snapshot_cliente(db, dados.pop("cliente_id"))
        for k, v in snap.items():
            setattr(doc, k, v)

    for campo in (
        "data_vencimento",
        "condicao_pagamento",
        "desconto_global_percentual",
        "observacoes",
        "ordem_servico",
        "ordem_compra",
        "requisicao",
        "doc_origem_ref",
    ):
        if campo in dados:
            setattr(doc, campo, dados.pop(campo))

    linhas = dados.pop("linhas", None)
    db.flush()

    if linhas is not None:
        origem = None
        if doc.documento_origem_id:
            origem = db.get(Documento, doc.documento_origem_id)
        p_iva = dados.get("preco_inclui_iva", True)
        _substituir_linhas(db, doc, linhas, origem=origem, preco_inclui_iva=p_iva)

    _recalcular_totais(db, doc)
    db.commit()
    db.refresh(doc)

    auditoria.registar(
        db, operacao="atualizar_documento_rascunho", utilizador=user,
        entidade="documento", entidade_id=doc.id,
        ip=request.client.host if request.client else None,
    )
    return doc


@router.delete("/{doc_id}", status_code=204)
def remover_rascunho(
    doc_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: Utilizador = Depends(_pode_faturar),
):
    doc = _obter_ou_404(db, doc_id)
    _garantir_rascunho(doc)

    for l in list(doc.linhas):
        db.delete(l)
    db.flush()
    db.delete(doc)
    db.commit()

    auditoria.registar(
        db, operacao="remover_documento_rascunho", utilizador=user,
        entidade="documento", entidade_id=doc_id,
        ip=request.client.host if request.client else None,
    )


@router.post("/{doc_id}/finalizar", response_model=DocumentoRead)
def finalizar(
    doc_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: Utilizador = Depends(_pode_faturar),
):
    doc = _obter_ou_404(db, doc_id)
    _garantir_rascunho(doc)

    if not doc.linhas:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Documento sem linhas")

    serie = obter_serie_ativa(db, doc.serie_id, doc.tipo_documento)
    validar_data_nao_anterior(db, serie.id, doc.data_documento)

    if doc.tipo_documento != TipoDocumentoFiscal.RC:
        for linha in doc.linhas:
            if linha.artigo_id is None:
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST,
                    "Linha sem artigo associado",
                )
            db.flush()

    _recalcular_totais(db, doc)

    numero = atribuir_numero(db, serie)

    if doc.tipo_documento in (TipoDocumentoFiscal.NC, TipoDocumentoFiscal.ND):
        origem = db.get(Documento, doc.documento_origem_id)
        if origem:
            outros = (
                db.query(Documento)
                .filter(
                    Documento.documento_origem_id == origem.id,
                    Documento.tipo_documento.in_(
                        [TipoDocumentoFiscal.NC, TipoDocumentoFiscal.ND]
                    ),
                    Documento.estado == EstadoDocumento.FINALIZADO,
                    Documento.id != doc.id,
                )
                .all()
            )
            total_compensado = sum((d.total for d in outros), Decimal("0")) + doc.total
            if total_compensado > origem.total:
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST,
                    f"Compensacao ({total_compensado}) excede o total da origem ({origem.total})",
                )

    chave = None
    if settings.SIGNING_ENABLED and doc.fiscal:
        chave = assinatura.criar_ou_obter_ativa(db)

    h = None
    assinatura_b64 = None
    if chave is not None:
        anterior = (
            db.query(Documento)
            .filter(
                Documento.serie_id == serie.id,
                Documento.id != doc.id,
                Documento.fiscal.is_(True),
                Documento.estado.in_(
                    [EstadoDocumento.FINALIZADO, EstadoDocumento.ANULADO]
                ),
            )
            .order_by(Documento.numero.desc())
            .first()
        )
        hash_anterior = anterior.hash if anterior else None

        h = assinatura.calcular_hash(
            tipo=doc.tipo_documento.value,
            serie_prefixo=serie.prefixo,
            numero=numero,
            data_documento=doc.data_documento.isoformat(),
            cliente_nuit=doc.cliente_nuit,
            total=str(doc.total),
            hash_anterior=hash_anterior,
        )
        assinatura_b64 = assinatura.assinar(assinatura.payload_assinado(h), chave)

    empresa = db.query(Empresa).order_by(Empresa.id).first()
    if empresa:
        doc.banco = empresa.banco
        doc.nib = empresa.nib
        doc.conta = empresa.conta

    doc.numero = numero
    doc.numero_formatado = formatar_numero(serie, numero)
    doc.estado = EstadoDocumento.FINALIZADO
    doc.finalizado_em = utcnow()
    doc.finalizado_por_id = user.id
    if h is not None:
        doc.hash = h
        doc.assinatura = assinatura_b64

    db.commit()
    db.refresh(doc)

    auditoria.registar(
        db, operacao="finalizar_documento", utilizador=user,
        entidade="documento", entidade_id=doc.id,
        detalhes=f"{doc.numero_formatado}",
        ip=request.client.host if request.client else None,
    )
    return doc


@router.post("/{doc_id}/converter", response_model=DocumentoRead, status_code=201)
def converter(
    doc_id: int,
    payload: DocumentoConverter,
    request: Request,
    db: Session = Depends(get_db),
    user: Utilizador = Depends(_pode_faturar),
):
    origem = _obter_ou_404(db, doc_id)

    if origem.tipo_documento not in _TIPOS_CONVERTIVEIS:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Apenas PO, OS ou RQ podem ser convertidos em fatura",
        )
    if origem.estado != EstadoDocumento.FINALIZADO:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "O documento de origem tem de estar finalizado",
        )
    if origem.documento_destino_id is not None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Documento ja convertido (destino #{origem.documento_destino_id})",
        )
    if payload.tipo_destino not in _TIPOS_DESTINO_CONVERSAO:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "O tipo de destino tem de ser FT, VD ou FS",
        )

    serie = obter_serie_ativa(db, payload.serie_id, payload.tipo_destino)
    moeda = _moeda_base(db)
    data_destino = payload.data_documento or date.today()

    ordem_servico = ordem_compra = requisicao = None
    if origem.tipo_documento == TipoDocumentoFiscal.PO:
        ordem_compra = origem.numero_formatado
    elif origem.tipo_documento == TipoDocumentoFiscal.OS:
        ordem_servico = origem.numero_formatado
    elif origem.tipo_documento == TipoDocumentoFiscal.RQ:
        requisicao = origem.numero_formatado

    # Calcula os totais directamente das linhas da origem
    subtotal = Decimal("0")
    total_iva = Decimal("0")
    linhas_origem = list(origem.linhas)
    for l in linhas_origem:
        subtotal += l.base_tributavel
        total_iva += l.valor_iva

    novo = Documento(
        tipo_documento=payload.tipo_destino,
        fiscal=True,
        serie_id=serie.id,
        numero=0,
        numero_formatado="",
        data_documento=data_destino,
        data_vencimento=None,
        condicao_pagamento=origem.condicao_pagamento,
        moeda_id=moeda.id,
        taxa_cambio=Decimal("1"),
        estado=EstadoDocumento.RASCUNHO,
        desconto_global_percentual=Decimal("0"),
        desconto_global_valor=Decimal("0"),
        subtotal=subtotal,
        total_iva=total_iva,
        total=subtotal + total_iva,
        observacoes=f"Convertido de {origem.numero_formatado}",
        documento_origem_id=origem.id,
        criado_por_id=user.id,
        ordem_servico=ordem_servico,
        ordem_compra=ordem_compra,
        requisicao=requisicao,
        doc_origem_ref=origem.doc_origem_ref,
        cliente_id=origem.cliente_id,
        cliente_nome=origem.cliente_nome,
        cliente_nuit=origem.cliente_nuit,
        cliente_morada=origem.cliente_morada,
        cliente_numero=origem.cliente_numero,
        cliente_contacto=origem.cliente_contacto,
    )
    db.add(novo)
    db.flush()

    for l in linhas_origem:
        nova_linha = LinhaDocumento(
            documento_id=novo.id,
            artigo_id=l.artigo_id,
            codigo=l.codigo,
            descricao=l.descricao,
            unidade=l.unidade,
            quantidade=l.quantidade,
            preco_unitario=l.preco_unitario,
            desconto_percentual=l.desconto_percentual,
            taxa_iva=l.taxa_iva,
            base_tributavel=l.base_tributavel,
            valor_iva=l.valor_iva,
            total_linha=l.total_linha,
        )
        db.add(nova_linha)

    origem.documento_destino_id = novo.id
    db.commit()
    db.refresh(novo)

    auditoria.registar(
        db, operacao="converter_documento", utilizador=user,
        entidade="documento", entidade_id=novo.id,
        detalhes=f"origem={origem.numero_formatado} destino={novo.tipo_documento.value}",
        ip=request.client.host if request.client else None,
    )
    return novo


@router.post("/{doc_id}/anular", response_model=DocumentoRead)
def anular(
    doc_id: int,
    payload: DocumentoAnular,
    request: Request,
    db: Session = Depends(get_db),
    user: Utilizador = Depends(_pode_faturar),
):
    doc = _obter_ou_404(db, doc_id)

    if doc.estado != EstadoDocumento.FINALIZADO:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Documento em estado '{doc.estado.value}' nao pode ser anulado",
        )

    doc.estado = EstadoDocumento.ANULADO
    doc.motivo_anulacao = payload.motivo_anulacao
    doc.anulado_em = utcnow()
    doc.anulado_por_id = user.id
    db.commit()
    db.refresh(doc)

    auditoria.registar(
        db, operacao="anular_documento", utilizador=user,
        entidade="documento", entidade_id=doc.id,
        detalhes=f"{doc.numero_formatado} motivo={payload.motivo_anulacao}",
        ip=request.client.host if request.client else None,
    )
    return doc


@router.get("/{doc_id}/pdf")
def obter_pdf(
    doc_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: Utilizador = Depends(_pode_faturar),
):
    doc = _obter_ou_404(db, doc_id)

    if doc.estado == EstadoDocumento.RASCUNHO:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Nao e possivel imprimir rascunhos. Finalize primeiro.",
        )

    # Para NC/ND/RC, busca o documento de origem (fatura referenciada)
    origem_doc = None
    if doc.documento_origem_id:
        origem_doc = db.get(Documento, doc.documento_origem_id)

    empresa = db.query(Empresa).order_by(Empresa.id).first()

    # Para recibos, buscar os pagamentos associados
    pagamentos = None
    if doc.tipo_documento == TipoDocumentoFiscal.RC:
        pagamentos = (
            db.query(Pagamento)
            .filter(Pagamento.recibo_id == doc.id)
            .all()
        )

    try:
        conteudo = pdf.gerar_pdf_documento(
            doc, empresa, origem_doc=origem_doc, pagamentos=pagamentos
        )
    except Exception as e:
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            f"Falha ao gerar PDF: {e}",
        )

    auditoria.registar(
        db, operacao="imprimir_pdf_documento", utilizador=user,
        entidade="documento", entidade_id=doc.id,
        detalhes=doc.numero_formatado or "",
        ip=request.client.host if request.client else None,
    )

    nome = (doc.numero_formatado or "documento").replace(" ", "_").replace("/", "-") + ".pdf"
    return Response(
        content=conteudo,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{nome}"'},
    )