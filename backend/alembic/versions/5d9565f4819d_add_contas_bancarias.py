"""add contas_bancarias

Revision ID: 5d9565f4819d
Revises: 2d496e08842e
Create Date: 2026-11-03 21:02:43.653472

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5d9565f4819d'
down_revision: Union[str, Sequence[str], None] = '2d496e08842e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "contas_bancarias",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("empresa_id", sa.Integer(), nullable=False),
        sa.Column("banco", sa.String(length=100), nullable=False),
        sa.Column("titular", sa.String(length=200), nullable=False),
        sa.Column("conta", sa.String(length=50), nullable=False),
        sa.Column("nib", sa.String(length=30), nullable=True),
        sa.Column("swift", sa.String(length=11), nullable=True),
        sa.Column("principal", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column(
            "criado_em",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(["empresa_id"], ["empresas.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_contas_bancarias_empresa_id",
        "contas_bancarias",
        ["empresa_id"],
    )

    # --- Migração de dados: copia a conta legada (se existir) ---
    conn = op.get_bind()
    rows = conn.execute(
        sa.text(
            "SELECT id, designacao, banco, nib, conta "
            "FROM empresas "
            "WHERE banco IS NOT NULL OR nib IS NOT NULL OR conta IS NOT NULL"
        )
    ).fetchall()
    for r in rows:
        conn.execute(
            sa.text(
                "INSERT INTO contas_bancarias "
                "(empresa_id, banco, titular, conta, nib, swift, principal, ativo, criado_em) "
                "VALUES (:eid, :banco, :titular, :conta, :nib, NULL, 1, 1, CURRENT_TIMESTAMP)"
            ),
            {
                "eid": r.id,
                "banco": r.banco or "(Banco)",
                "titular": r.designacao or "",
                "conta": r.conta or "",
                "nib": r.nib,
            },
        )


def downgrade() -> None:
    op.drop_index("ix_contas_bancarias_empresa_id", table_name="contas_bancarias")
    op.drop_table("contas_bancarias")


