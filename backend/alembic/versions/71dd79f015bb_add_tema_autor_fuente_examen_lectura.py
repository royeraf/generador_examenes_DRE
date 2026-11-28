"""add tema autor fuente examen lectura

Revision ID: 71dd79f015bb
Revises: c8d9e0f1a2b3
Create Date: 2026-11-27 20:32:56.693965

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '71dd79f015bb'
down_revision: Union[str, None] = 'c8d9e0f1a2b3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Origen de la lectura generada con IA (LectoSistem, modo "Generar con IA").
    op.add_column('examenes_lectura', sa.Column('tema', sa.String(length=300), nullable=True))
    op.add_column('examenes_lectura', sa.Column('autor', sa.String(length=200), nullable=True))
    op.add_column('examenes_lectura', sa.Column('fuente', sa.String(length=300), nullable=True))


def downgrade() -> None:
    op.drop_column('examenes_lectura', 'fuente')
    op.drop_column('examenes_lectura', 'autor')
    op.drop_column('examenes_lectura', 'tema')
