"""retrieval support structures

Revision ID: 20260521_0005
Revises:
Create Date: 2026-05-21 15:20:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260521_0005"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "chunk_embeddings",
        sa.Column("chunk_id", sa.String(length=36), sa.ForeignKey("chunks.chunk_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("embedding_id", sa.String(length=128), nullable=False),
        sa.Column("embedding_vector", sa.JSON(), nullable=False),
        sa.Column("embedding_model", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_chunks_source_id", "chunks", ["source_id"], unique=False)
    op.create_index("ix_chunks_claim_type", "chunks", ["claim_type"], unique=False)
    op.create_index("ix_chunks_therapy_area", "chunks", ["therapy_area"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_chunks_therapy_area", table_name="chunks")
    op.drop_index("ix_chunks_claim_type", table_name="chunks")
    op.drop_index("ix_chunks_source_id", table_name="chunks")
    op.drop_table("chunk_embeddings")
