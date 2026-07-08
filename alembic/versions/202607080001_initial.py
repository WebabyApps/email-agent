"""Initial schema for AI Office Mail Agent.

Revision ID: 202607080001
Revises:
Create Date: 2026-07-08
"""

from alembic import op

from app.infrastructure.database.models import *  # noqa: F403
from app.infrastructure.database.session import Base


revision = "202607080001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
