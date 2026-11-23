"""crear tabla reportes_adjuntos

Revision ID: c8d9e0f1a2b3
Revises: b7c6d5e4f3a2
Create Date: 2026-11-22 12:00:00.000000

Archivos (capturas o PDFs) asociados a un reporte de incidente. El contenido
vive en ``backend/uploads/reportes`` y se sirve por un endpoint autenticado.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c8d9e0f1a2b3"
down_revision: Union[str, None] = "b7c6d5e4f3a2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "reportes_adjuntos",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column("reporte_id", sa.Integer(), nullable=False),
        sa.Column("nombre_original", sa.String(length=255), nullable=False),
        sa.Column("nombre_guardado", sa.String(length=255), nullable=False),
        sa.Column("mime", sa.String(length=100), nullable=False),
        sa.Column("tamano", sa.Integer(), nullable=False),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["reporte_id"], ["reportes_incidente.id"], ondelete="CASCADE",
            name="fk_reportes_adjuntos_reporte",
        ),
        sa.UniqueConstraint("nombre_guardado", name="uq_reportes_adjuntos_nombre_guardado"),
    )
    op.create_index("ix_reportes_adjuntos_id", "reportes_adjuntos", ["id"])
    op.create_index("ix_reportes_adjuntos_reporte_id", "reportes_adjuntos", ["reporte_id"])


def downgrade() -> None:
    op.drop_index("ix_reportes_adjuntos_reporte_id", table_name="reportes_adjuntos")
    op.drop_index("ix_reportes_adjuntos_id", table_name="reportes_adjuntos")
    op.drop_table("reportes_adjuntos")
