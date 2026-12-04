"""Record the checksum of every registered model artifact."""
from alembic import op
import sqlalchemy as sa

revision = "0004_model_artifact_checksum"
down_revision = "0003_model_training_config"
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    existing = {column["name"] for column in inspector.get_columns("model_versions")}
    if "artifact_sha256" not in existing:
        op.add_column("model_versions", sa.Column("artifact_sha256", sa.String(64), nullable=True))


def downgrade():
    op.drop_column("model_versions", "artifact_sha256")
