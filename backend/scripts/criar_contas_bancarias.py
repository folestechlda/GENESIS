"""
Fallback: cria a tabela contas_bancarias em TODOS os tenants
(genesis.db + emitentes/*.db), sem depender do Alembic.

Uso:
    cd backend
    .\\.venv\\Scripts\\Activate.ps1
    python scripts/criar_contas_bancarias.py
"""
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from sqlalchemy import create_engine, text

from app.core.paths import DB_PATH, EMITENTES_DIR
from app.models.conta_bancaria import ContaBancaria  # noqa: F401
from app.models.empresa import Empresa  # noqa: F401


def _criar_no_tenant(db_path: Path) -> None:
    if not db_path.exists():
        print(f"  [skip] {db_path.name} não existe")
        return
    eng = create_engine(f"sqlite:///{db_path}", future=True)
    try:
        # Cria a tabela se não existir
        ContaBancaria.__table__.create(bind=eng, checkfirst=True)

        # Migra a conta legada (banco/nib/conta da Empresa) se ainda não houver
        with eng.begin() as conn:
            n_contas = conn.execute(
                text("SELECT COUNT(*) FROM contas_bancarias")
            ).scalar()

            if n_contas == 0:
                rows = conn.execute(
                    text(
                        "SELECT id, designacao, banco, nib, conta FROM empresas "
                        "WHERE (banco IS NOT NULL AND banco <> '') "
                        "   OR (nib IS NOT NULL AND nib <> '') "
                        "   OR (conta IS NOT NULL AND conta <> '')"
                    )
                ).fetchall()

                for r in rows:
                    conn.execute(
                        text(
                            "INSERT INTO contas_bancarias "
                            "(empresa_id, banco, titular, conta, nib, swift, principal, ativo, criado_em) "
                            "VALUES (:eid, :banco, :titular, :conta, :nib, NULL, 1, 1, CURRENT_TIMESTAMP)"
                        ),
                        {
                            "eid": r[0],
                            "banco": r[2] or "(Banco)",
                            "titular": r[1] or "",
                            "conta": r[4] or "",
                            "nib": r[3],
                        },
                    )

        print(f"  [ok] {db_path.name}: tabela criada")
    finally:
        eng.dispose()


def main() -> None:
    print("=== A criar contas_bancarias em todos os tenants ===")

    if DB_PATH.exists():
        _criar_no_tenant(DB_PATH)
    else:
        print(f"  [skip] {DB_PATH.name} não existe")

    for db_file in sorted(EMITENTES_DIR.glob("*.db")):
        _criar_no_tenant(db_file)

    print("\n== Concluído ==")


if __name__ == "__main__":
    main()