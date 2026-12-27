"""Add pathway, module, chapter, lesson and exercise tables."""
from alembic import op
import sqlalchemy as sa

revision = "0003_curriculum"
down_revision = "0002_language_catalog"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "pathways",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("language_code", sa.String(length=3), sa.ForeignKey("languages.code"), nullable=False),
        sa.Column("level", sa.String(length=8), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("publication_status", sa.String(length=16), nullable=False, server_default="DRAFT"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_pathways_language_code", "pathways", ["language_code"])
    op.create_index("ix_pathways_level", "pathways", ["level"])
    op.create_index("ix_pathways_publication_status", "pathways", ["publication_status"])

    op.create_table(
        "learning_modules",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("pathway_id", sa.String(length=36), sa.ForeignKey("pathways.id", ondelete="CASCADE"), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.UniqueConstraint("pathway_id", "order_index", name="uq_module_order"),
    )
    op.create_index("ix_learning_modules_pathway_id", "learning_modules", ["pathway_id"])

    op.create_table(
        "chapters",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("module_id", sa.String(length=36), sa.ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.UniqueConstraint("module_id", "order_index", name="uq_chapter_order"),
    )
    op.create_index("ix_chapters_module_id", "chapters", ["module_id"])

    op.create_table(
        "lessons",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("chapter_id", sa.String(length=36), sa.ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("objective", sa.Text(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("examples", sa.JSON(), nullable=False),
        sa.Column("content_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("publication_status", sa.String(length=16), nullable=False, server_default="DRAFT"),
        sa.Column("reviewer", sa.String(length=120), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("chapter_id", "order_index", name="uq_lesson_order"),
    )
    op.create_index("ix_lessons_chapter_id", "lessons", ["chapter_id"])
    op.create_index("ix_lessons_publication_status", "lessons", ["publication_status"])

    op.create_table(
        "exercises",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("lesson_id", sa.String(length=36), sa.ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("options", sa.JSON(), nullable=True),
        sa.Column("answer_key", sa.JSON(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.UniqueConstraint("lesson_id", "order_index", name="uq_exercise_order"),
    )
    op.create_index("ix_exercises_lesson_id", "exercises", ["lesson_id"])


def downgrade():
    op.drop_index("ix_exercises_lesson_id", table_name="exercises")
    op.drop_table("exercises")
    op.drop_index("ix_lessons_publication_status", table_name="lessons")
    op.drop_index("ix_lessons_chapter_id", table_name="lessons")
    op.drop_table("lessons")
    op.drop_index("ix_chapters_module_id", table_name="chapters")
    op.drop_table("chapters")
    op.drop_index("ix_learning_modules_pathway_id", table_name="learning_modules")
    op.drop_table("learning_modules")
    op.drop_index("ix_pathways_publication_status", table_name="pathways")
    op.drop_index("ix_pathways_level", table_name="pathways")
    op.drop_index("ix_pathways_language_code", table_name="pathways")
    op.drop_table("pathways")
