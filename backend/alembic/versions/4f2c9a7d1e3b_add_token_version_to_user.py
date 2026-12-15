"""add_token_version_to_user

Revision ID: 4f2c9a7d1e3b
Revises: da2be2b840af
Create Date: 2026-12-15 14:30:00.000000

"""

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision = "4f2c9a7d1e3b"
down_revision = "da2be2b840af"
branch_labels = None
depends_on = None


def upgrade():
    # Incremented on logout to revoke every app JWT issued before it.
    # Existing rows get 0, which matches JWTs issued before this column existed.
    op.add_column(
        "user",
        sa.Column("token_version", sa.Integer(), server_default="0", nullable=False),
    )


def downgrade():
    op.drop_column("user", "token_version")
