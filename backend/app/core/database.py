from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from fastapi import Request  # NOVO, junta aos imports do topo
from app.core.config import settings
from app.core.paths import DATA_DIR, MASTER_DB_PATH, EMITENTES_DIR
from app.core.tenant import registry  # noqa: F401  (reexportado).
import os


# =====================================================================
# Duas bases separadas:
#   - Base (tenant): tabelas de negócio (documentos, clientes, etc.)
#   - MasterBase (control plane): emitentes, utilizador_emitente, etc.
# =====================================================================

class Base(DeclarativeBase):
    """Base para tabelas de tenant (negócio)."""


class MasterBase(DeclarativeBase):
    """Base para tabelas de control plane (master.db)."""


# =====================================================================
# Engines
# =====================================================================

# --- Tenant atual (mantido para compatibilidade com Block 0) ---
_connect_args = (
    {"check_same_thread": False}
    if settings.DATABASE_URL.startswith("sqlite")
    else {}
)
engine = create_engine(
    settings.DATABASE_URL,
    connect_args=_connect_args,
    future=True,
)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

# --- Master (control plane) ---
_master_url = os.getenv("MASTER_DATABASE_URL") or f"sqlite:///{MASTER_DB_PATH}"
master_engine = create_engine(
    _master_url,
    connect_args={"check_same_thread": False},
    future=True,
)
MasterSession = sessionmaker(bind=master_engine, autocommit=False, autoflush=False)


# =====================================================================
# Dependências FastAPI
# =====================================================================

def get_db(request: Request):
    """
    Devolve a sessão do emitente indicado no header `X-Emitente-ID`.
    Sem header, usa a DB "legacy" (genesis.db) para compatibilidade com
    o modo dev e com os testes existentes.
    """
    from fastapi import HTTPException, status  # import local: evita ciclo

    tenant_id = request.headers.get("X-Emitente-ID") if request else None
    if tenant_id:
        try:
            eid = int(tenant_id)
        except ValueError:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST, "Header X-Emitente-ID invalido"
            )
        if not registry.exists(eid):
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                f"Emitente {eid} ainda nao tem base de dados",
            )
        db = registry.session(eid)
    else:
        db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_master_db():
    """Sessão na master DB (control plane)."""
    db = MasterSession()
    try:
        yield db
    finally:
        db.close()


# =====================================================================
# Triggers SQLite (mantidos do Block 0)
# =====================================================================

APEND_ONLY_TRIGGERS = [
    "CREATE TRIGGER IF NOT EXISTS auditoria_no_update "
    "BEFORE UPDATE ON auditoria BEGIN "
    "SELECT RAISE(ABORT, 'auditoria e append-only'); END;",
    "CREATE TRIGGER IF NOT EXISTS auditoria_no_delete "
    "BEFORE DELETE ON auditoria BEGIN "
    "SELECT RAISE(ABORT, 'auditoria e append-only'); END;",
]

DOCUMENTO_TRIGGERS = [
    "DROP TRIGGER IF EXISTS docs_no_update_finalizado;",
    "DROP TRIGGER IF EXISTS docs_no_update_anulado;",
    "DROP TRIGGER IF EXISTS docs_no_delete;",

    "CREATE TRIGGER docs_no_update_finalizado "
    "BEFORE UPDATE ON documentos "
    "WHEN LOWER(OLD.estado) = 'finalizado' "
    "AND LOWER(NEW.estado) <> 'anulado' "
    "AND ("
    "  NEW.numero IS NOT OLD.numero "
    "  OR NEW.numero_formatado IS NOT OLD.numero_formatado "
    "  OR NEW.serie_id IS NOT OLD.serie_id "
    "  OR NEW.tipo_documento IS NOT OLD.tipo_documento "
    "  OR NEW.data_documento IS NOT OLD.data_documento "
    "  OR NEW.data_vencimento IS NOT OLD.data_vencimento "
    "  OR NEW.condicao_pagamento IS NOT OLD.condicao_pagamento "
    "  OR NEW.cliente_id IS NOT OLD.cliente_id "
    "  OR NEW.cliente_nome IS NOT OLD.cliente_nome "
    "  OR NEW.cliente_nuit IS NOT OLD.cliente_nuit "
    "  OR NEW.cliente_morada IS NOT OLD.cliente_morada "
    "  OR NEW.subtotal IS NOT OLD.subtotal "
    "  OR NEW.desconto_global_percentual IS NOT OLD.desconto_global_percentual "
    "  OR NEW.desconto_global_valor IS NOT OLD.desconto_global_valor "
    "  OR NEW.total_iva IS NOT OLD.total_iva "
    "  OR NEW.total IS NOT OLD.total "
    "  OR NEW.hash IS NOT OLD.hash "
    "  OR NEW.assinatura IS NOT OLD.assinatura "
    "  OR NEW.moeda_id IS NOT OLD.moeda_id "
    "  OR NEW.taxa_cambio IS NOT OLD.taxa_cambio "
    "  OR NEW.documento_origem_id IS NOT OLD.documento_origem_id "
    "  OR NEW.observacoes IS NOT OLD.observacoes "
    "  OR NEW.ordem_servico IS NOT OLD.ordem_servico "
    "  OR NEW.ordem_compra IS NOT OLD.ordem_compra "
    "  OR NEW.requisicao IS NOT OLD.requisicao "
    "  OR NEW.doc_origem_ref IS NOT OLD.doc_origem_ref "
    ") "
    "BEGIN "
    "SELECT RAISE(ABORT, 'documento finalizado nao pode ser alterado'); END;",

    "CREATE TRIGGER docs_no_update_anulado "
    "BEFORE UPDATE ON documentos "
    "WHEN LOWER(OLD.estado) = 'anulado' "
    "BEGIN "
    "SELECT RAISE(ABORT, 'documento anulado nao pode ser alterado'); END;",

    "CREATE TRIGGER docs_no_delete "
    "BEFORE DELETE ON documentos "
    "WHEN LOWER(OLD.estado) <> 'rascunho' "
    "BEGIN "
    "SELECT RAISE(ABORT, 'documento emitido nao pode ser eliminado'); END;",
]


def aplicar_triggers_append_only() -> None:
    if not settings.DATABASE_URL.startswith("sqlite"):
        return
    with engine.begin() as conn:
        for t in APEND_ONLY_TRIGGERS:
            conn.execute(text(t))


def aplicar_triggers_documentos() -> None:
    if not settings.DATABASE_URL.startswith("sqlite"):
        return
    with engine.begin() as conn:
        for t in DOCUMENTO_TRIGGERS:
            conn.execute(text(t))



# backend/app/core/database.py — acrescentar esta função

def get_auth_db():
    """Sessão na DB de autenticação (legacy genesis.db até ao Bloco 2c).

    O Utilizador vive aqui, não no tenant, por isso o get_current_user
    NUNCA deve usar X-Emitente-ID.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()