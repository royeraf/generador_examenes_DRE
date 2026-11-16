"""add eventos_realtime outbox

Revision ID: 7a1b2c3d4e5f
Revises: 9148dac15c41
Create Date: 2026-11-15 09:00:00.000000

Crea el outbox del canal de tiempo real. Cada worker de gunicorn lee esta tabla
con su propio poller y hace fan-out a sus conexiones WebSocket (ver
``app/realtime/``).

El ``id`` es BIGINT en MySQL/PostgreSQL e INTEGER en SQLite: en SQLite solo
``INTEGER PRIMARY KEY`` es alias del rowid y autoincrementa.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "7a1b2c3d4e5f"
down_revision: Union[str, None] = "9148dac15c41"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "eventos_realtime",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("canal", sa.String(length=80), nullable=False),
        sa.Column("tipo", sa.String(length=60), nullable=False),
        sa.Column("payload", sa.Text(), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_eventos_realtime_canal", "eventos_realtime", ["canal"])
    op.create_index("ix_eventos_realtime_creado_en", "eventos_realtime", ["creado_en"])
    op.create_index("ix_eventos_realtime_canal_id", "eventos_realtime", ["canal", "id"])


def downgrade() -> None:
    op.drop_index("ix_eventos_realtime_canal_id", table_name="eventos_realtime")
    op.drop_index("ix_eventos_realtime_creado_en", table_name="eventos_realtime")
    op.drop_index("ix_eventos_realtime_canal", table_name="eventos_realtime")
    op.drop_table("eventos_realtime")
