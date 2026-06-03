"""latest evidence assessment view

Revision ID: 20260521_0003
Revises:
Create Date: 2026-05-21 14:05:00
"""

from alembic import op


revision = "20260521_0003"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE VIEW latest_evidence_assessments AS
        SELECT ea.*
        FROM evidence_assessments ea
        JOIN (
            SELECT claim_id, MAX(scored_at) AS max_scored_at
            FROM evidence_assessments
            GROUP BY claim_id
        ) latest
          ON latest.claim_id = ea.claim_id
         AND latest.max_scored_at = ea.scored_at
        """
    )


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS latest_evidence_assessments")
