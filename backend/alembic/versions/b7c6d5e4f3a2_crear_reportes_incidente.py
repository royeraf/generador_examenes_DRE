"""crear tabla reportes_incidente

Revision ID: b7c6d5e4f3a2
Revises: 7a1b2c3d4e5f
Create Date: 2026-11-22 10:00:00.000000

Bandeja de reportes/incidentes enviados por cualquier usuario desde la pantalla
de inicio. Guarda una copia de la identidad del reportante para conservar el
contexto aunque la cuenta se elimine.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b7c6d5e4f3a2"
down_revision: Union[str, None] = "7a1b2c3d4e5f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "reportes_incidente",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=True),
        sa.Column("estudiante_id", sa.Integer(), nullable=True),
        sa.Column("tipo", sa.String(length=30), nullable=False),
        sa.Column("severidad", sa.String(length=20), nullable=False, server_default="media"),
        sa.Column("asunto", sa.String(length=150), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("contacto", sa.String(length=200), nullable=True),
        sa.Column("ruta", sa.String(length=300), nullable=True),
        sa.Column("navegador", sa.String(length=400), nullable=True),
        sa.Column("estado", sa.String(length=20), nullable=False, server_default="pendiente"),
        sa.Column("respuesta", sa.Text(), nullable=True),
        sa.Column("atendido_por_id", sa.Integer(), nullable=True),
        sa.Column("atendido_por_nombre", sa.String(length=200), nullable=True),
        sa.Column("fecha_atencion", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reportante_nombre", sa.String(length=200), nullable=True),
        sa.Column("reportante_identificador", sa.String(length=20), nullable=True),
        sa.Column("reportante_rol", sa.String(length=50), nullable=True),
        sa.Column("ie_nombre", sa.String(length=200), nullable=True),
        sa.Column("ugel_nombre", sa.String(length=200), nullable=True),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "fecha_actualizacion",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuarios.id"], ondelete="SET NULL",
            name="fk_reportes_usuario",
        ),
        sa.ForeignKeyConstraint(
            ["estudiante_id"], ["estudiantes.id"], ondelete="SET NULL",
            name="fk_reportes_estudiante",
        ),
        sa.ForeignKeyConstraint(
            ["atendido_por_id"], ["usuarios.id"], ondelete="SET NULL",
            name="fk_reportes_atendido_por",
        ),
    )
    op.create_index("ix_reportes_incidente_id", "reportes_incidente", ["id"])
    op.create_index("ix_reportes_incidente_usuario_id", "reportes_incidente", ["usuario_id"])
    op.create_index("ix_reportes_incidente_estudiante_id", "reportes_incidente", ["estudiante_id"])
    op.create_index("ix_reportes_incidente_tipo", "reportes_incidente", ["tipo"])
    op.create_index("ix_reportes_incidente_severidad", "reportes_incidente", ["severidad"])
    op.create_index("ix_reportes_incidente_estado", "reportes_incidente", ["estado"])
    op.create_index("ix_reportes_incidente_reportante_rol", "reportes_incidente", ["reportante_rol"])
    op.create_index("ix_reportes_incidente_fecha_creacion", "reportes_incidente", ["fecha_creacion"])
    op.create_index(
        "ix_reportes_estado_fecha", "reportes_incidente", ["estado", "fecha_creacion"]
    )


def downgrade() -> None:
    op.drop_index("ix_reportes_estado_fecha", table_name="reportes_incidente")
    op.drop_index("ix_reportes_incidente_fecha_creacion", table_name="reportes_incidente")
    op.drop_index("ix_reportes_incidente_reportante_rol", table_name="reportes_incidente")
    op.drop_index("ix_reportes_incidente_estado", table_name="reportes_incidente")
    op.drop_index("ix_reportes_incidente_severidad", table_name="reportes_incidente")
    op.drop_index("ix_reportes_incidente_tipo", table_name="reportes_incidente")
    op.drop_index("ix_reportes_incidente_estudiante_id", table_name="reportes_incidente")
    op.drop_index("ix_reportes_incidente_usuario_id", table_name="reportes_incidente")
    op.drop_index("ix_reportes_incidente_id", table_name="reportes_incidente")
    op.drop_table("reportes_incidente")
