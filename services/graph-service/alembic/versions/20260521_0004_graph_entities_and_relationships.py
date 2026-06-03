"""graph entities and relationships

Revision ID: 20260521_0004
Revises:
Create Date: 2026-05-21 14:35:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260521_0004"
down_revision = None
branch_labels = None
depends_on = None


graph_relation_type_enum = sa.Enum(
    "TREATS",
    "EVIDENCE_FROM",
    "HAS_ENDPOINT",
    "HAS_RISK",
    "APPROVED_IN_REGION",
    "APPLIES_TO_POPULATION",
    "SUPPORTED_BY",
    "CONTRADICTED_BY",
    "REPLACES_VERSION",
    "EXTRACTED_FROM",
    "VISIBLE_TO_AUDIENCE",
    name="graphrelationtype",
)


def upgrade() -> None:
    bind = op.get_bind()
    graph_relation_type_enum.create(bind, checkfirst=True)

    op.create_table("diseases", sa.Column("disease_id", sa.String(length=64), primary_key=True), sa.Column("name", sa.String(length=255), nullable=False), sa.Column("therapy_area", sa.String(length=128), nullable=False))
    op.create_table("molecules", sa.Column("molecule_id", sa.String(length=64), primary_key=True), sa.Column("name", sa.String(length=255), nullable=False))
    op.create_table("populations", sa.Column("population_id", sa.String(length=64), primary_key=True), sa.Column("name", sa.String(length=255), nullable=False))
    op.create_table("geographies", sa.Column("geography_id", sa.String(length=64), primary_key=True), sa.Column("name", sa.String(length=255), nullable=False), sa.Column("regulatory_scope", sa.String(length=128), nullable=False))
    op.create_table("studies", sa.Column("study_id", sa.String(length=64), primary_key=True), sa.Column("title", sa.String(length=255), nullable=False))
    op.create_table("endpoints", sa.Column("endpoint_id", sa.String(length=64), primary_key=True), sa.Column("name", sa.String(length=255), nullable=False))
    op.create_table("safety_risks", sa.Column("risk_id", sa.String(length=64), primary_key=True), sa.Column("name", sa.String(length=255), nullable=False))

    op.create_table(
        "claims",
        sa.Column("claim_id", sa.String(length=36), primary_key=True),
        sa.Column("canonical_text", sa.Text(), nullable=False),
        sa.Column("claim_type", sa.String(length=64), nullable=False),
        sa.Column("disease_id", sa.String(length=64), sa.ForeignKey("diseases.disease_id", ondelete="SET NULL"), nullable=True),
        sa.Column("molecule_id", sa.String(length=64), sa.ForeignKey("molecules.molecule_id", ondelete="SET NULL"), nullable=True),
        sa.Column("population_id", sa.String(length=64), sa.ForeignKey("populations.population_id", ondelete="SET NULL"), nullable=True),
        sa.Column("geography_id", sa.String(length=64), sa.ForeignKey("geographies.geography_id", ondelete="SET NULL"), nullable=True),
        sa.Column("approval_state", sa.String(length=32), nullable=False),
        sa.Column("primary_source_id", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "claim_study_links",
        sa.Column("claim_id", sa.String(length=36), sa.ForeignKey("claims.claim_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("study_id", sa.String(length=64), sa.ForeignKey("studies.study_id", ondelete="CASCADE"), primary_key=True),
    )
    op.create_table(
        "claim_endpoint_links",
        sa.Column("claim_id", sa.String(length=36), sa.ForeignKey("claims.claim_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("endpoint_id", sa.String(length=64), sa.ForeignKey("endpoints.endpoint_id", ondelete="CASCADE"), primary_key=True),
    )
    op.create_table(
        "claim_risk_links",
        sa.Column("claim_id", sa.String(length=36), sa.ForeignKey("claims.claim_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("risk_id", sa.String(length=64), sa.ForeignKey("safety_risks.risk_id", ondelete="CASCADE"), primary_key=True),
    )
    op.create_table(
        "molecule_disease_links",
        sa.Column("molecule_id", sa.String(length=64), sa.ForeignKey("molecules.molecule_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("disease_id", sa.String(length=64), sa.ForeignKey("diseases.disease_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("relation_type", graph_relation_type_enum, nullable=False),
    )
    op.create_table(
        "claim_relationships",
        sa.Column("relationship_id", sa.String(length=36), primary_key=True),
        sa.Column("from_claim_id", sa.String(length=36), sa.ForeignKey("claims.claim_id", ondelete="CASCADE"), nullable=False),
        sa.Column("to_claim_id", sa.String(length=36), sa.ForeignKey("claims.claim_id", ondelete="CASCADE"), nullable=False),
        sa.Column("relation_type", graph_relation_type_enum, nullable=False),
        sa.Column("relation_metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_index("ix_claim_relationships_from_claim_id", "claim_relationships", ["from_claim_id"])
    op.create_index("ix_claim_relationships_to_claim_id", "claim_relationships", ["to_claim_id"])
    op.create_index("ix_claim_relationships_relation_type", "claim_relationships", ["relation_type"])


def downgrade() -> None:
    op.drop_index("ix_claim_relationships_relation_type", table_name="claim_relationships")
    op.drop_index("ix_claim_relationships_to_claim_id", table_name="claim_relationships")
    op.drop_index("ix_claim_relationships_from_claim_id", table_name="claim_relationships")
    op.drop_table("claim_relationships")
    op.drop_table("molecule_disease_links")
    op.drop_table("claim_risk_links")
    op.drop_table("claim_endpoint_links")
    op.drop_table("claim_study_links")
    op.drop_table("claims")
    op.drop_table("safety_risks")
    op.drop_table("endpoints")
    op.drop_table("studies")
    op.drop_table("geographies")
    op.drop_table("populations")
    op.drop_table("molecules")
    op.drop_table("diseases")

    bind = op.get_bind()
    graph_relation_type_enum.drop(bind, checkfirst=True)
