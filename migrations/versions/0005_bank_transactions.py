"""Add persistent bank transactions for UPI verification."""
from alembic import op
import sqlalchemy as sa

revision = "0005_bank_transactions"
down_revision = "0004_model_artifact_checksum"
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    if "bank_transactions" in inspector.get_table_names():
        indexes = {index["name"] for index in inspector.get_indexes("bank_transactions")}
        if "ix_bank_transactions_txn_id" not in indexes:
            op.create_index("ix_bank_transactions_txn_id", "bank_transactions", ["txn_id"], unique=True)
        return
    op.create_table(
        "bank_transactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("txn_id", sa.String(80), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("beneficiary", sa.String(255), nullable=False),
        sa.Column("account", sa.String(80), nullable=False, server_default=""),
        sa.Column("ifsc", sa.String(40), nullable=False, server_default=""),
        sa.Column("bank_name", sa.String(120), nullable=False, server_default=""),
        sa.Column("status", sa.String(20), nullable=False, server_default="completed"),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_bank_transactions_txn_id", "bank_transactions", ["txn_id"], unique=True)


def downgrade():
    inspector = sa.inspect(op.get_bind())
    if "bank_transactions" in inspector.get_table_names():
        indexes = {index["name"] for index in inspector.get_indexes("bank_transactions")}
        if "ix_bank_transactions_txn_id" in indexes:
            op.drop_index("ix_bank_transactions_txn_id", table_name="bank_transactions")
        op.drop_table("bank_transactions")
