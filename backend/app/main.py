import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import (
    artigos, auth, clientes, auditoria, dashboard, documentos, empresa, fechos_caixa,
    fiscal, impostos, metodos_pagamento, moedas, pagamentos, relatorios,
    backup, public, recibos, series, unidades, utilizadores, licenca, emitentes,
    conta_bancaria,
)

from app.core.config import settings
from app.core.database import (
    Base, engine, SessionLocal,
    MasterBase, master_engine,
    aplicar_triggers_append_only, aplicar_triggers_documentos,
)
from app.core.tenant import registry

# ---- Registar TODOS os modelos nas metadatas (necessário para create_all) ----
from app.models import artigo  # noqa: F401
from app.models import auditoria as _auditoria  # noqa: F401
from app.models import cliente as _cliente  # noqa: F401
from app.models import documento as _documento  # noqa: F401
from app.models import chave_assinatura as _chave_assinatura  # noqa: F401
from app.models import empresa as _empresa  # noqa: F401
from app.models import fecho_caixa as _fecho_caixa  # noqa: F401
from app.models import ficheiro_exportado as _ficheiro_exportado  # noqa: F401
from app.models import pagamento as _pagamento  # noqa: F401
from app.models import recibo_fatura as _recibo_fatura  # noqa: F401
from app.models import imposto as _imposto  # noqa: F401
from app.models import metodo_pagamento as _metodo_pagamento  # noqa: F401
from app.models import moeda as _moeda  # noqa: F401
from app.models import serie as _serie  # noqa: F401
from app.models import unidade as _unidade  # noqa: F401
from app.models import utilizador as _utilizador  # noqa: F401
from app.models.emitente import Emitente  # noqa: F401
from app.models.utilizador_emitente import UtilizadorEmitente  # noqa: F401
from app.models import conta_bancaria as _conta_bancaria  # noqa: F401

from app.services import seed_cadastros, seed_clientes, seed_unidades
from app.services.seed import criar_admin_inicial
from app.services.schema_sync import sincronizar_schema
from app.services.sync import SyncOutbox  # noqa: F401  (regista modelo para create_all)
from app.middleware.licenca import LicencaMiddleware
from app.api.auth import gerar_codigo_recuperacao
from app.core.error_handler import global_exception_handler


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("A verificar a base de dados...")

    # Master (control plane)
    sincronizar_schema(master_engine, MasterBase)

    # Tenant #1 (legacy genesis.db)
    sincronizar_schema(engine, Base)

    # Todos os tenants existentes (emitentes/*.db)
    for _eid in registry.list_tenant_ids():
        try:
            sincronizar_schema(registry.get_engine(_eid), Base)
            print(f"[ok] Schema sincronizado no tenant #{_eid}")
        except Exception as exc:
            print(f"[AVISO] Falha ao sincronizar tenant #{_eid}: {exc}")

    # Triggers SQLite (tenant #1)
    aplicar_triggers_append_only()
    aplicar_triggers_documentos()

    # ============================================================
    # Seeds (tenant #1 legado)
    # ============================================================
    print("A inicializar dados base...")
    with SessionLocal() as _db:
        criar_admin_inicial(_db)
        seed_cadastros.executar(_db)
        seed_clientes.executar(_db)
        seed_unidades.executar(_db)
        gerar_codigo_recuperacao()

    yield

    # Shutdown
    print("A encerrar aplicação...")
    engine.dispose()
    master_engine.dispose()
    for _eid in registry.list_tenant_ids():
        try:
            registry.get_engine(_eid).dispose()
        except Exception:
            pass
    print("Aplicação encerrada com sucesso.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_exception_handler(Exception, global_exception_handler)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(LicencaMiddleware)

# ============================================================
# Rotas da API
# ============================================================
app.include_router(licenca.router)
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(utilizadores.router)
app.include_router(empresa.router)
app.include_router(impostos.router)
app.include_router(moedas.router)
app.include_router(series.router)
app.include_router(metodos_pagamento.router)
app.include_router(clientes.router)
app.include_router(unidades.router)
app.include_router(artigos.router)
app.include_router(documentos.router)
app.include_router(public.router)
app.include_router(fiscal.router)
app.include_router(pagamentos.router)
app.include_router(recibos.router)
app.include_router(fechos_caixa.router)
app.include_router(relatorios.router)
app.include_router(auditoria.router)
app.include_router(backup.router)
app.include_router(emitentes.router)
app.include_router(conta_bancaria.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}


# ============================================================
# Frontend compilado
# ============================================================
if getattr(sys, "frozen", False):
    _base = Path(sys._MEIPASS)
    FRONTEND_DIR = _base / "frontend_dist"
else:
    _root = Path(__file__).resolve().parents[1]
    FRONTEND_DIR = _root.parent / "frontend" / "dist"
    if not FRONTEND_DIR.exists():
        FRONTEND_DIR = _root / "frontend_dist"

if FRONTEND_DIR.exists():
    app.mount(
        "/assets",
        StaticFiles(directory=str(FRONTEND_DIR / "assets")),
        name="assets",
    )

    @app.get("/{full_path:path}")
    async def servir_spa(full_path: str):
        if full_path.startswith("api/"):
            return {"detail": "Not Found"}
        candidato = FRONTEND_DIR / full_path
        if candidato.is_file():
            return FileResponse(candidato)
        return FileResponse(FRONTEND_DIR / "index.html")
else:
    print(
        f"[AVISO] Frontend não encontrado em {FRONTEND_DIR}. "
        "A API está a correr, mas o frontend não será servido."
    )