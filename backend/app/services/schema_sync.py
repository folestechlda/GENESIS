"""
Sincronização automática de schema (idempotente).

- Cria tabelas em falta (ex: contas_bancarias num backup antigo)
- Adiciona colunas em falta (ex: futuros campos novos)
- Migra dados legados específicos (ex: banco/nib/conta → contas_bancarias)

Corre no arranque (main.py) e após restore (backup.py).
"""
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.sql.sqltypes import Boolean, DateTime, Integer, Numeric, String, Text


def _sqlite_type(col) -> str:
    t = col.type
    if isinstance(t, Integer):
        return "INTEGER"
    if isinstance(t, (String, Text)):
        return f"VARCHAR({getattr(t, 'length', 255) or 255})"
    if isinstance(t, Numeric):
        return f"NUMERIC({t.precision or 18}, {t.scale or 4})"
    if isinstance(t, Boolean):
        return "BOOLEAN"
    if isinstance(t, DateTime):
        return "DATETIME"
    return "TEXT"


def _default_sql(col) -> str:
    if col.nullable:
        return ""
    if isinstance(col.type, Boolean):
        return " NOT NULL DEFAULT 0"
    if isinstance(col.type, (Integer, Numeric)):
        return " NOT NULL DEFAULT 0"
    if isinstance(col.type, DateTime):
        return " NOT NULL DEFAULT CURRENT_TIMESTAMP"
    return " NOT NULL DEFAULT ''"


def _add_missing_columns(engine: Engine, metadata) -> list[str]:
    added: list[str] = []
    with engine.begin() as conn:
        for table in metadata.tables.values():
            rows = conn.execute(text(f"PRAGMA table_info('{table.name}')")).fetchall()
            if not rows:
                continue  # table em falta → create_all já tratou
            existing = {r[1] for r in rows}
            for col in table.columns:
                if col.name in existing:
                    continue
                tipo = _sqlite_type(col)
                default = _default_sql(col)
                conn.execute(text(
                    f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {tipo}{default}'
                ))
                added.append(f"{table.name}.{col.name}")
    return added


def _migrar_contas_bancarias_legacy(engine: Engine) -> int:
    """Se `contas_bancarias` está vazia e `empresas` tem banco/nib/conta, migra."""
    try:
        with engine.begin() as conn:
            n = conn.execute(text("SELECT COUNT(*) FROM contas_bancarias")).scalar() or 0
            if n > 0:
                return 0
            rows = conn.execute(text(
                "SELECT id, designacao, banco, nib, conta FROM empresas "
                "WHERE (banco IS NOT NULL AND banco <> '') "
                "   OR (nib IS NOT NULL AND nib <> '') "
                "   OR (conta IS NOT NULL AND conta <> '')"
            )).fetchall()
            for r in rows:
                conn.execute(text(
                    "INSERT INTO contas_bancarias "
                    "(empresa_id, banco, titular, conta, nib, swift, principal, ativo, criado_em) "
                    "VALUES (:eid, :banco, :titular, :conta, :nib, NULL, 1, 1, CURRENT_TIMESTAMP)"
                ), {
                    "eid": r[0],
                    "banco": r[2] or "(Banco)",
                    "titular": r[1] or "",
                    "conta": r[4] or "",
                    "nib": r[3],
                })
            return len(rows)
    except Exception:
        return 0


def sincronizar_schema(engine: Engine, base) -> dict:
    """
    Sincroniza o schema de uma BD:
    - Cria tabelas em falta
    - Adiciona colunas em falta
    - Migra dados legados de `contas_bancarias`

    Idempotente. Seguro em cada arranque e após restore.
    """
    metadata = base.metadata if hasattr(base, "metadata") else base
    metadata.create_all(bind=engine, checkfirst=True)
    colunas = _add_missing_columns(engine, metadata)
    migrados = _migrar_contas_bancarias_legacy(engine)
    return {"colunas_adicionadas": colunas, "contas_migradas": migrados}