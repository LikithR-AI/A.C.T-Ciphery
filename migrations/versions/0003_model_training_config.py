"""Store training configuration with each registered model version."""
from alembic import op
import sqlalchemy as sa

revision = "0003_model_training_config"
down_revision = "0002_model_metadata"
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    existing = {column["name"] for column in inspector.get_columns("model_versions")}
    if "training_config" not in existing:
        op.add_column("model_versions", sa.Column("training_config", sa.JSON(), nullable=True))


def downgrade():
    op.drop_column("model_versions", "training_config")
