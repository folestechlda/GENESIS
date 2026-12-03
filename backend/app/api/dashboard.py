from datetime import date, datetime, timedelta
from decimal import Decimal
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.cliente import Cliente
from app.models.documento import Documento, EstadoDocumento, TipoDocumentoFiscal
from app.models.utilizador import Utilizador

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("")
def obter_dashboard(
    db: Session = Depends(get_db),
    _: Utilizador = Depends(get_current_user),
):
    hoje = date.today()
    inicio_mes = date(hoje.year, hoje.month, 1)
    inicio_ano = date(hoje.year, 1, 1)

    # 1. Faturas emitidas (FT, VD, FS) finalizadas
    faturas_emitidas_q = db.query(func.count(Documento.id)).filter(
        Documento.tipo_documento.in_([
            TipoDocumentoFiscal.FT,
            TipoDocumentoFiscal.VD,
            TipoDocumentoFiscal.FS,
        ]),
        Documento.estado == EstadoDocumento.FINALIZADO,
    )
    faturas_emitidas_total = faturas_emitidas_q.scalar() or 0
    faturas_emitidas_mes = faturas_emitidas_q.filter(
        Documento.data_documento >= inicio_mes
    ).scalar() or 0

    # 2. Valor total das faturas emitidas
    valor_total_q = db.query(func.coalesce(func.sum(Documento.total), Decimal("0"))).filter(
        Documento.tipo_documento.in_([
            TipoDocumentoFiscal.FT,
            TipoDocumentoFiscal.VD,
            TipoDocumentoFiscal.FS,
        ]),
        Documento.estado == EstadoDocumento.FINALIZADO,
    )
    valor_total_geral = valor_total_q.scalar() or Decimal("0")
    valor_total_mes = valor_total_q.filter(
        Documento.data_documento >= inicio_mes
    ).scalar() or Decimal("0")

    # 3. Clientes ativos
    clientes_ativos = db.query(func.count(Cliente.id)).filter(
        Cliente.ativo.is_(True)
    ).scalar() or 0
    clientes_total = db.query(func.count(Cliente.id)).scalar() or 0

    # 4. Recibos emitidos
    recibos_emitidos_q = db.query(func.count(Documento.id)).filter(
        Documento.tipo_documento == TipoDocumentoFiscal.RC,
        Documento.estado == EstadoDocumento.FINALIZADO,
    )
    recibos_total = recibos_emitidos_q.scalar() or 0
    recibos_mes = recibos_emitidos_q.filter(
        Documento.data_documento >= inicio_mes
    ).scalar() or 0

    # 5. Valor em aberto (faturas por pagar)
    faturas_abertas = db.query(Documento).filter(
        Documento.tipo_documento.in_([
            TipoDocumentoFiscal.FT,
            TipoDocumentoFiscal.VD,
            TipoDocumentoFiscal.FS,
        ]),
        Documento.estado == EstadoDocumento.FINALIZADO,
    ).all()

    from app.models.pagamento import Pagamento
    valor_em_aberto = Decimal("0")
    faturas_em_aberto = 0
    for d in faturas_abertas:
        pago = db.query(func.coalesce(func.sum(Pagamento.valor), Decimal("0"))).filter(
            Pagamento.documento_id == d.id
        ).scalar() or Decimal("0")
        saldo = Decimal(d.total) - Decimal(pago)
        if saldo > 0:
            valor_em_aberto += saldo
            faturas_em_aberto += 1

    # 6. Últimos documentos (atividade recente) - últimos 10
    ultimos_docs = db.query(Documento).filter(
        Documento.estado != EstadoDocumento.RASCUNHO,
    ).order_by(Documento.criado_em.desc()).limit(10).all()

    atividade_recente = []
    for d in ultimos_docs:
        tipo_acao = "Criado"
        if d.estado == EstadoDocumento.FINALIZADO and d.finalizado_em:
            tipo_acao = "Finalizado"
        elif d.estado == EstadoDocumento.ANULADO and d.anulado_em:
            tipo_acao = "Anulado"

        atividade_recente.append({
            "id": d.id,
            "tipo_documento": d.tipo_documento.value,
            "numero_formatado": d.numero_formatado or f"Rascunho #{d.id}",
            "cliente_nome": d.cliente_nome,
            "valor": str(d.total),
            "data": d.data_documento.isoformat() if d.data_documento else None,
            "acao": tipo_acao,
            "estado": d.estado.value,
        })

    return {
        "estatisticas": {
            "faturas_emitidas": {
                "total": faturas_emitidas_total,
                "mes": faturas_emitidas_mes,
                "label": "Faturas emitidas",
            },
            "valor_total": {
                "total": str(valor_total_geral),
                "mes": str(valor_total_mes),
                "label": "Valor total (MZN)",
            },
            "clientes": {
                "ativos": clientes_ativos,
                "total": clientes_total,
                "label": "Clientes",
            },
            "recibos": {
                "total": recibos_total,
                "mes": recibos_mes,
                "label": "Recibos emitidos",
            },
            "em_aberto": {
                "faturas": faturas_em_aberto,
                "valor": str(valor_em_aberto),
                "label": "Em aberto (MZN)",
            },
        },
        "atividade_recente": atividade_recente,
    }