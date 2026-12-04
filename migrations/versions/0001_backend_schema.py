"""Create the backend schema without touching the legacy SQLite schema."""
from alembic import op
from backend.app.database.base import Base
from backend.app.database import models  # noqa: F401

revision = "0001_backend_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    Base.metadata.create_all(bind=op.get_bind())


def downgrade():
    # The initial migration is intentionally non-destructive. Drop tables only
    # through an explicit, reviewed migration for a deployment environment.
    pass
