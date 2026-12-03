"""
Cria/inicializa a base de dados de um emitente (tenant).

Chamado por:
  - POST /api/emitentes  (quando o admin cria um novo emitente)
  - POST /api/emitentes/{id}/seed  (popular tenant existente mas vazio)
  - scripts/migrate_initial.py (para criar o emitente #1 a partir do genesis.db)
"""
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.database import (
    Base,
    DOCUMENTO_TRIGGERS,
    APEND_ONLY_TRIGGERS,
)
from app.core.paths import EMITENTES_DIR
from app.core.tenant import registry

# Importar todos os modelos de tenant para Base.metadata os conhecer
from app.models import (  # noqa: F401
    artigo,
    auditoria,
    chave_assinatura,
    cliente,
    documento,
    empresa,
    fecho_caixa,
    ficheiro_exportado,
    imposto,
    metodo_pagamento,
    moeda,
    pagamento,
    recibo_fatura,
    serie,
    unidade,
    utilizador,
)


def db_path(emitente_id: int) -> Path:
    return EMITENTES_DIR / f"{emitente_id}.db"


def _seed_empresa(db, empresa_data: dict | None) -> None:
    """Cria a Empresa (emitente) se ainda não existir."""
    from app.models.empresa import Empresa

    if db.query(Empresa).first():
        return
    if not empresa_data:
        return

    db.add(Empresa(
        nuit=empresa_data.get("nuit", ""),
        designacao=empresa_data.get("nome", ""),
        morada=empresa_data.get("morada", ""),
        regime_iva="geral",
    ))
    db.flush()


def _seed_all(db, empresa_data: dict | None) -> None:
    from app.services import seed_cadastros, seed_clientes, seed_unidades

    _seed_empresa(db, empresa_data)
    seed_cadastros.executar(db)
    seed_unidades.executar(db)
    seed_clientes.executar(db)  # Consumidor Final


def criar_tenant_db(
    emitente_id: int,
    empresa_data: dict | None = None,
) -> Path:
    """
    Cria (ou garante) o ficheiro SQLite do emitente com:
      - schema completo (todas as tabelas)
      - triggers de integridade
      - Empresa (a partir de empresa_data)
      - dados padrão: impostos, moeda base, métodos de pagamento, séries
        (uma por cada tipo de documento), unidades, cliente Consumidor Final
    """
    path = db_path(emitente_id)
    eng = create_engine(
        f"sqlite:///{path}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    try:
        Base.metadata.create_all(bind=eng)
        with eng.begin() as conn:
            for t in APEND_ONLY_TRIGGERS:
                conn.execute(text(t))
            for t in DOCUMENTO_TRIGGERS:
                conn.execute(text(t))

        Session = sessionmaker(bind=eng, autocommit=False, autoflush=False)
        with Session() as db:
            _seed_all(db, empresa_data)
            db.commit()
    finally:
        eng.dispose()
    return path


def seed_existing_tenant(
    emitente_id: int,
    empresa_data: dict | None = None,
) -> Path:
    """
    Popula um tenant já criado mas vazio (útil para a #2 que foi criada
    antes das seeds existirem). Idempotente: só cria o que falta.
    """
    path = db_path(emitente_id)
    if not path.exists():
        raise ValueError(f"Tenant #{emitente_id} ainda nao tem base de dados")

    eng = registry.get_engine(emitente_id)
    Session = sessionmaker(bind=eng, autocommit=False, autoflush=False)
    with Session() as db:
        _seed_all(db, empresa_data)
        db.commit()
    return path