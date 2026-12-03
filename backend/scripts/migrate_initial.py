"""
Migra o sistema legado (genesis.db) para multi-tenant:

  1. Cria registo do emitente #1 na master (se ainda não existir)
  2. Copia genesis.db -> data/emitentes/1.db (se ainda não existir)
  3. Idempotente: pode correr várias vezes sem estragar

Uso:
    python scripts/migrate_initial.py
"""
import shutil
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.core.paths import DATA_DIR, DB_PATH, EMITENTES_DIR  # noqa: E402
from app.core.database import MasterSession  # noqa: E402
from app.models.emitente import Emitente  # noqa: E402


def main() -> None:
    print("== Migracao inicial (legacy -> tenant #1) ==")

    if not DB_PATH.exists():
        print(f"[AVISO] {DB_PATH} nao existe. Nada a migrar.")
        return

    with MasterSession() as db:
        # Ja existe algum emitente?
        existente = db.query(Emitente).order_by(Emitente.id).first()
        if existente:
            print(f"[skip] Ja existe emitente #{existente.id} ({existente.nome}).")
            return

        # Cria o emitente #1 (nome provisorio — depois a UI atualiza)
        e = Emitente(
            nome="Emitente Principal",
            nuit="000000000",
            db_filename="1.db",
            ativo=True,
        )
        db.add(e)
        db.commit()
        db.refresh(e)
        print(f"[ok] Emitente #{e.id} criado na master (provisorio, atualize na UI).")

    # Copia genesis.db -> emitentes/1.db
    destino = EMITENTES_DIR / "1.db"
    if destino.exists():
        print(f"[skip] {destino} ja existe.")
    else:
        shutil.copy2(DB_PATH, destino)
        print(f"[ok] Copiado: {DB_PATH.name} -> emitentes/{destino.name}")

    print("\n== Concluido ==")


if __name__ == "__main__":
    main()