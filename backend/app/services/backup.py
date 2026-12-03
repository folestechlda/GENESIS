"""
Backup multi-tenant.

Formato do .zip:
    manifest.json                       ← metadata
    master.db                           ← emitentes + utilizador_emitente
    emitentes/1.db, 2.db, ...           ← dados de cada emitente
    genesis.db.legacy                   ← só se ainda existir (compatibilidade)
    uploads/<...>                       ← uploads legados (logotipo do emitente #1 etc.)
    exports/<...>                       ← SAF-T, e-Declarações, etc.
"""
from __future__ import annotations

import io
import json
import shutil
import zipfile
from datetime import datetime
from pathlib import Path

from sqlalchemy import create_engine

from app.core.database import Base, MasterBase
from app.core.paths import (
    DATA_DIR,
    DB_PATH,
    EMITENTES_DIR,
    EXPORTS_DIR,
    MASTER_DB_PATH,
    UPLOADS_DIR,
)
from app.services.schema_sync import sincronizar_schema


def _adicionar_dir(zf: zipfile.ZipFile, base: Path, arcname_prefix: str) -> list[str]:
    incluidos: list[str] = []
    if not base.exists():
        return incluidos
    for f in base.rglob("*"):
        if not f.is_file():
            continue
        rel = f.relative_to(base)
        arcname = f"{arcname_prefix}/{rel}".replace("\\", "/")
        zf.write(f, arcname=arcname)
        incluidos.append(arcname)
    return incluidos


def gerar_backup_zip() -> bytes:
    """Gera o zip completo (master + todas as BDs de emitente + uploads + exports)."""
    if not MASTER_DB_PATH.exists() and not EMITENTES_DIR.exists():
        raise FileNotFoundError(
            "Nenhuma base de dados encontrada para backup "
            "(nem master.db nem emitentes/*.db)."
        )

    buf = io.BytesIO()
    ficheiros: list[str] = []

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if MASTER_DB_PATH.exists():
            zf.write(MASTER_DB_PATH, arcname="master.db")
            ficheiros.append("master.db")

        if EMITENTES_DIR.exists():
            for db_file in sorted(EMITENTES_DIR.glob("*.db")):
                zf.write(db_file, arcname=f"emitentes/{db_file.name}")
                ficheiros.append(f"emitentes/{db_file.name}")

        if DB_PATH.exists():
            zf.write(DB_PATH, arcname="genesis.db.legacy")
            ficheiros.append("genesis.db.legacy")

        ficheiros += _adicionar_dir(zf, UPLOADS_DIR, "uploads")
        ficheiros += _adicionar_dir(zf, EXPORTS_DIR, "exports")

        manifest = {
            "data": datetime.now().isoformat(timespec="seconds"),
            "versao_formato": 2,
            "tem_master": MASTER_DB_PATH.exists(),
            "emitentes": sorted(
                f.stem for f in EMITENTES_DIR.glob("*.db")
            ) if EMITENTES_DIR.exists() else [],
            "tem_legacy_genesis": DB_PATH.exists(),
            "total_ficheiros": len(ficheiros) + 1,
            "ficheiros": ficheiros,
        }
        zf.writestr(
            "manifest.json",
            json.dumps(manifest, indent=2, ensure_ascii=False),
        )

    buf.seek(0)
    return buf.getvalue()


def restaurar_backup_zip(conteudo: bytes) -> dict:
    """
    Restaura um zip gerado por `gerar_backup_zip`.
    Idempotente: substitui os ficheiros existentes.
    Após restaurar, aplica schema sync em cada DB para adaptar backups antigos.
    Devolve o manifest (dict).
    """
    if not conteudo:
        raise ValueError("Ficheiro vazio.")

    buf = io.BytesIO(conteudo)
    if not zipfile.is_zipfile(buf):
        raise ValueError("O ficheiro não é um zip válido.")
    buf.seek(0)

    manifest: dict = {}
    with zipfile.ZipFile(buf, "r") as zf:
        nomes = set(zf.namelist())

        if "manifest.json" in nomes:
            try:
                manifest = json.loads(zf.read("manifest.json"))
            except Exception:
                manifest = {}

        if "master.db" in nomes:
            MASTER_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            _extrair(zf, "master.db", MASTER_DB_PATH)

        EMITENTES_DIR.mkdir(parents=True, exist_ok=True)
        for nome in nomes:
            if nome.startswith("emitentes/") and nome.endswith(".db"):
                destino = EMITENTES_DIR / Path(nome).name
                _extrair(zf, nome, destino)

        if "genesis.db.legacy" in nomes:
            _extrair(zf, "genesis.db.legacy", DB_PATH.with_suffix(".db.legacy"))

        for nome in nomes:
            if nome.startswith("uploads/"):
                rel = nome[len("uploads/"):]
                destino = UPLOADS_DIR / rel
                _extrair(zf, nome, destino)

        for nome in nomes:
            if nome.startswith("exports/"):
                rel = nome[len("exports/"):]
                destino = EXPORTS_DIR / rel
                _extrair(zf, nome, destino)

    # --- Schema sync pós-restore (adapta backups antigos ao schema atual) ---
    if MASTER_DB_PATH.exists():
        eng = create_engine(f"sqlite:///{MASTER_DB_PATH}", future=True)
        try:
            sincronizar_schema(eng, MasterBase)
        finally:
            eng.dispose()

    for db_file in EMITENTES_DIR.glob("*.db"):
        eng = create_engine(f"sqlite:///{db_file}", future=True)
        try:
            sincronizar_schema(eng, Base)
        finally:
            eng.dispose()

    return manifest


def _extrair(zf: zipfile.ZipFile, arcname: str, destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    with zf.open(arcname) as src, open(destino, "wb") as dst:
        shutil.copyfileobj(src, dst)