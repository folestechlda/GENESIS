"""add sync_outbox

Revision ID: 6a7b8c9d0e1f
Revises: 5d9565f4819d
Create Date: 2026-11-25 18:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6a7b8c9d0e1f'
down_revision: Union[str, Sequence[str], None] = '5d9565f4819d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "sync_outbox",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=64), nullable=False),
        sa.Column("operation", sa.String(length=16), nullable=False),
        sa.Column("payload", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("tenant_id", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="pending"),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.Text(), nullable=False, server_default=""),
        sa.Column("server_id", sa.String(length=64), nullable=False, server_default=""),
        sa.Column("vector_clock", sa.Text(), nullable=False, server_default="{}"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_sync_outbox_tenant_status",
        "sync_outbox",
        ["tenant_id", "status"],
    )
    op.create_index(
        "ix_sync_outbox_entity",
        "sync_outbox",
        ["entity_type", "entity_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_sync_outbox_entity", table_name="sync_outbox")
    op.drop_index("ix_sync_outbox_tenant_status", table_name="sync_outbox")
    op.drop_table("sync_outbox")