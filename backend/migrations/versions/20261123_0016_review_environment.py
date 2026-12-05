"""Daily-check sign-offs record the environment they cover (NULL: every environment, as before)."""
from alembic import op

from app.db import add_missing_columns

revision = "20261123_0016"
down_revision = "20261122_0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    add_missing_columns(op.get_bind())


def downgrade() -> None:
    pass
