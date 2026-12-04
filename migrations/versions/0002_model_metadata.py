"""Add explicit model metadata fields required for reproducible registration."""
from alembic import op
import sqlalchemy as sa

revision = "0002_model_metadata"
down_revision = "0001_backend_schema"
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    existing = {column["name"] for column in inspector.get_columns("model_registry")}
    columns = (
        ("name", sa.String(255)),
        ("algorithm", sa.String(120)),
        ("dataset_id", sa.String(120)),
        ("dataset_version", sa.String(80)),
    )
    for name, type_ in columns:
        if name not in existing:
            op.add_column("model_registry", sa.Column(name, type_, nullable=False, server_default=""))


def downgrade():
    op.drop_column("model_registry", "dataset_version")
    op.drop_column("model_registry", "dataset_id")
    op.drop_column("model_registry", "algorithm")
    op.drop_column("model_registry", "name")
