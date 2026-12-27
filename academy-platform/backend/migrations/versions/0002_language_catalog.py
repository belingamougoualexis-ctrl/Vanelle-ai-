"""Add reviewed language catalog and per-feature capability status."""
from alembic import op
import sqlalchemy as sa

revision = "0002_language_catalog"
down_revision = "0001_accounts"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "languages",
        sa.Column("code", sa.String(length=3), primary_key=True),
        sa.Column("bcp47_default", sa.String(length=35), nullable=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("native_name", sa.String(length=120), nullable=True),
        sa.Column("script", sa.String(length=80), nullable=True),
        sa.Column("family", sa.String(length=120), nullable=True),
        sa.Column("publication_status", sa.String(length=16), nullable=False, server_default="DRAFT"),
    )
    op.create_table(
        "language_capabilities",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("language_code", sa.String(length=3), sa.ForeignKey("languages.code", ondelete="CASCADE"), nullable=False),
        sa.Column("feature", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="NOT_EVALUATED"),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("evidence_reference", sa.Text(), nullable=True),
        sa.Column("limitations", sa.Text(), nullable=True),
        sa.UniqueConstraint("language_code", "feature", name="uq_language_feature"),
    )
    op.create_index("ix_language_capabilities_language_code", "language_capabilities", ["language_code"])


def downgrade():
    op.drop_index("ix_language_capabilities_language_code", table_name="language_capabilities")
    op.drop_table("language_capabilities")
    op.drop_table("languages")
