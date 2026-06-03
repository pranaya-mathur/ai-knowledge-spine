"""add_chunk_fts_index

Revision ID: 422bc819845c
Revises: 
Create Date: 2026-05-23 11:27:37.898745

"""
from alembic import op
import sqlalchemy as sa



revision = '422bc819845c'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE INDEX ix_chunk_fts ON chunks USING gin(to_tsvector('english', text));")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_chunk_fts;")
