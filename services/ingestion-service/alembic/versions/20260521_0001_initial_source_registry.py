"""initial source registry

Revision ID: 20260521_0001
Revises:
Create Date: 2026-05-21 13:05:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260521_0001"
down_revision = None
branch_labels = None
depends_on = None


source_class_enum = sa.Enum(
    "LBL",
    "GDL",
    "SOP-MED",
    "DOC-CSR",
    "RMP",
    "PK-SUMMARY",
    "MI-FAQ",
    "MED-AFF",
    "TREATMENT-ALGO",
    "SME-NOTE",
    name="sourceclass",
)
approval_state_enum = sa.Enum(
    "draft",
    "approved",
    "expired",
    "withdrawn",
    "superseded",
    "quarantined",
    name="approvalstate",
)
sensitivity_class_enum = sa.Enum("external", "internal_only", "restricted", name="sensitivityclass")
hygiene_status_enum = sa.Enum(
    "pending_review",
    "active",
    "duplicate",
    "quarantined",
    "superseded",
    name="hygienestatus",
)
parser_status_enum = sa.Enum("pending", "parsed", "failed", name="parserstatus")


def upgrade() -> None:
    bind = op.get_bind()
    source_class_enum.create(bind, checkfirst=True)
    approval_state_enum.create(bind, checkfirst=True)
    sensitivity_class_enum.create(bind, checkfirst=True)
    hygiene_status_enum.create(bind, checkfirst=True)
    parser_status_enum.create(bind, checkfirst=True)

    op.create_table(
        "sources",
        sa.Column("source_id", sa.String(length=128), primary_key=True),
        sa.Column("source_class", source_class_enum, nullable=False),
        sa.Column("title", sa.String(length=512), nullable=False),
        sa.Column("therapy_area", sa.String(length=128), nullable=False),
        sa.Column("molecule", sa.String(length=128), nullable=True),
        sa.Column("geography", sa.String(length=128), nullable=False),
        sa.Column("audience_scope", sa.JSON(), nullable=False),
        sa.Column("sensitivity_class", sensitivity_class_enum, nullable=False),
        sa.Column("approval_state", approval_state_enum, nullable=False),
        sa.Column("current_version_id", sa.String(length=36), nullable=True),
        sa.Column("effective_date", sa.Date(), nullable=True),
        sa.Column("expiry_date", sa.Date(), nullable=True),
        sa.Column("hygiene_status", hygiene_status_enum, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "source_versions",
        sa.Column("version_id", sa.String(length=36), primary_key=True),
        sa.Column("source_id", sa.String(length=128), sa.ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_label", sa.String(length=128), nullable=False),
        sa.Column("approval_state", approval_state_enum, nullable=False),
        sa.Column("approval_date", sa.Date(), nullable=True),
        sa.Column("is_latest_approved", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_superseded", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("checksum", sa.String(length=128), nullable=True),
        sa.Column("storage_uri", sa.String(length=1024), nullable=True),
        sa.Column("parser_status", parser_status_enum, nullable=False, server_default="pending"),
        sa.Column("quarantine_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_foreign_key(
        "fk_sources_current_version_id",
        "sources",
        "source_versions",
        ["current_version_id"],
        ["version_id"],
        ondelete="SET NULL",
    )

    op.create_index("ix_sources_source_class", "sources", ["source_class"])
    op.create_index("ix_sources_therapy_area", "sources", ["therapy_area"])
    op.create_index("ix_sources_geography", "sources", ["geography"])
    op.create_index("ix_sources_approval_state", "sources", ["approval_state"])
    op.create_index("ix_sources_hygiene_status", "sources", ["hygiene_status"])
    op.create_index("ix_source_versions_source_id", "source_versions", ["source_id"])
    op.create_index("ix_source_versions_approval_state", "source_versions", ["approval_state"])
    op.create_index("ix_source_versions_is_latest_approved", "source_versions", ["is_latest_approved"])


def downgrade() -> None:
    op.drop_index("ix_source_versions_is_latest_approved", table_name="source_versions")
    op.drop_index("ix_source_versions_approval_state", table_name="source_versions")
    op.drop_index("ix_source_versions_source_id", table_name="source_versions")
    op.drop_index("ix_sources_hygiene_status", table_name="sources")
    op.drop_index("ix_sources_approval_state", table_name="sources")
    op.drop_index("ix_sources_geography", table_name="sources")
    op.drop_index("ix_sources_therapy_area", table_name="sources")
    op.drop_index("ix_sources_source_class", table_name="sources")
    op.drop_constraint("fk_sources_current_version_id", "sources", type_="foreignkey")
    op.drop_table("source_versions")
    op.drop_table("sources")

    bind = op.get_bind()
    parser_status_enum.drop(bind, checkfirst=True)
    hygiene_status_enum.drop(bind, checkfirst=True)
    sensitivity_class_enum.drop(bind, checkfirst=True)
    approval_state_enum.drop(bind, checkfirst=True)
    source_class_enum.drop(bind, checkfirst=True)
