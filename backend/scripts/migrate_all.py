"""
Aplica migrações:
  - ao master.db (alembic_master)
  - a cada tenant em data/emitentes/*.db (alembic normal, com -x tenant=N)

Uso:
    python scripts/migrate_all.py               # master + todos os tenants
    python scripts/migrate_all.py --master-only
    python scripts/migrate_all.py --tenant 3
"""
import argparse
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.core.paths import EMITENTES_DIR, MASTER_DB_PATH  # noqa: E402


def _run(cmd: list[str]) -> int:
    print(f"$ {' '.join(cmd)}")
    return subprocess.call(cmd, cwd=BACKEND)


def migrate_master() -> int:
    print(f"\n=== Master ({MASTER_DB_PATH.name}) ===")
    return _run(["alembic", "-c", "alembic_master.ini", "upgrade", "head"])


def migrate_tenant(emitente_id: int) -> int:
    db_path = EMITENTES_DIR / f"{emitente_id}.db"
    if not db_path.exists():
        print(f"  [skip] {db_path.name} não existe")
        return 0
    print(f"\n=== Tenant #{emitente_id} ({db_path.name}) ===")
    return _run(["alembic", "-x", f"tenant={emitente_id}", "upgrade", "head"])


def migrate_all() -> int:
    rc = migrate_master()
    if rc != 0:
        return rc
    for db_path in sorted(EMITENTES_DIR.glob("*.db")):
        try:
            eid = int(db_path.stem)
        except ValueError:
            continue
        rc = migrate_tenant(eid)
        if rc != 0:
            return rc
    return 0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--master-only", action="store_true")
    parser.add_argument("--tenant", type=int, default=None)
    args = parser.parse_args()

    if args.master_only:
        sys.exit(migrate_master())
    if args.tenant is not None:
        sys.exit(migrate_tenant(args.tenant))
    sys.exit(migrate_all())


if __name__ == "__main__":
    main()