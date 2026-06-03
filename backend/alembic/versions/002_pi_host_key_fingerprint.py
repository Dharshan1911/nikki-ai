"""Add SSH host key fingerprint to pi_hosts

Revision ID: 002
Revises: 001
Create Date: 2026-06-03

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "pi_hosts",
        sa.Column("host_key_fingerprint", sa.String(128), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("pi_hosts", "host_key_fingerprint")
