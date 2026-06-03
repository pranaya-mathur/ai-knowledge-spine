from datetime import UTC, datetime

from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.models import (
    ApprovalState,
    Claim,
    ClaimEvidenceLink,
    ClaimRelationship,
    Chunk,
    EvidenceAssessment,
    GraphRelationType,
    Source,
    SourceClass,
    SourceVersion,
    StrengthBand,
    SupportType,
    SensitivityClass,
)
from app.db.session import SessionLocal, engine
from app.main import app


client = TestClient(app)


def setup_module() -> None:
    with engine.begin() as conn:
        from sqlalchemy import text
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    Base.metadata.create_all(bind=engine)
    now = datetime.now(UTC)
    with SessionLocal() as session:
        session.add_all(
            [
                Source(
                    source_id="LBL-NSCLC-DRUGA-EMA-2024",
                    source_class=SourceClass.LBL,
                    title="DRUG-A label",
                    therapy_area="NSCLC",
                    molecule="DRUG-A",
                    geography="EU / EMA",
                    audience_scope=["HCP", "Internal"],
                    sensitivity_class=SensitivityClass.EXTERNAL,
                    approval_state=ApprovalState.APPROVED,
                    current_version_id="ver-lbl-1",
                    hygiene_status="active",
                    created_at=now,
                    updated_at=now,
                ),
                Source(
                    source_id="DOC-CSR-NSCLC-014",
                    source_class=SourceClass.DOC_CSR,
                    title="CSR summary",
                    therapy_area="NSCLC",
                    molecule="DRUG-A",
                    geography="EU / EMA",
                    audience_scope=["HCP", "Internal"],
                    sensitivity_class=SensitivityClass.EXTERNAL,
                    approval_state=ApprovalState.APPROVED,
                    current_version_id="ver-csr-1",
                    hygiene_status="active",
                    created_at=now,
                    updated_at=now,
                ),
                SourceVersion(
                    version_id="ver-lbl-1",
                    source_id="LBL-NSCLC-DRUGA-EMA-2024",
                    version_label="v1",
                    approval_state=ApprovalState.APPROVED,
                    is_latest_approved=True,
                    created_at=now,
                ),
                SourceVersion(
                    version_id="ver-csr-1",
                    source_id="DOC-CSR-NSCLC-014",
                    version_label="v1",
                    approval_state=ApprovalState.APPROVED,
                    is_latest_approved=True,
                    created_at=now,
                ),
            ]
        )
        session.flush()
        session.add_all(
            [
                Chunk(
                    chunk_id="chk-lbl-1",
                    source_id="LBL-NSCLC-DRUGA-EMA-2024",
                    version_id="ver-lbl-1",
                    text="The recommended dose is 80 mg once daily for first-line metastatic NSCLC.",
                    claim_type="dose",
                    section_path="2 POSOLOGY",
                    page_start=2,
                    page_end=2,
                    token_count=12,
                    audience_fit=["HCP", "Internal"],
                    geography_fit="EU / EMA",
                    therapy_area="NSCLC",
                    created_at=now,
                ),
                Chunk(
                    chunk_id="chk-csr-1",
                    source_id="DOC-CSR-NSCLC-014",
                    version_id="ver-csr-1",
                    text="DRUG-A improves progression-free survival in EGFR-positive NSCLC.",
                    claim_type="efficacy",
                    section_path="RESULTS",
                    page_start=5,
                    page_end=5,
                    token_count=9,
                    audience_fit=["HCP", "Internal"],
                    geography_fit="EU / EMA",
                    therapy_area="NSCLC",
                    created_at=now,
                ),
                Claim(
                    claim_id="clm-lbl-1",
                    canonical_text="Dose reductions must remain within approved label boundaries.",
                    claim_type="dose",
                    molecule_id="DRUG-A",
                    geography_id="EU / EMA",
                    approval_state="approved",
                    primary_source_id="LBL-NSCLC-DRUGA-EMA-2024",
                    current_evidence_score=0.92,
                    strength_band=StrengthBand.HIGH,
                    created_at=now,
                ),
                Claim(
                    claim_id="clm-csr-1",
                    canonical_text="DRUG-A improves progression-free survival in EGFR-positive NSCLC.",
                    claim_type="efficacy",
                    molecule_id="DRUG-A",
                    geography_id="EU / EMA",
                    approval_state="approved",
                    primary_source_id="DOC-CSR-NSCLC-014",
                    current_evidence_score=0.88,
                    strength_band=StrengthBand.HIGH,
                    created_at=now,
                ),
                ClaimEvidenceLink(
                    claim_id="clm-lbl-1",
                    chunk_id="chk-lbl-1",
                    source_id="LBL-NSCLC-DRUGA-EMA-2024",
                    support_type=SupportType.PRIMARY,
                    extraction_confidence=0.99,
                    is_primary_support=True,
                ),
                ClaimEvidenceLink(
                    claim_id="clm-csr-1",
                    chunk_id="chk-csr-1",
                    source_id="DOC-CSR-NSCLC-014",
                    support_type=SupportType.PRIMARY,
                    extraction_confidence=0.95,
                    is_primary_support=True,
                ),
                EvidenceAssessment(
                    assessment_id="asm-1",
                    claim_id="clm-lbl-1",
                    source_prior_score=0.95,
                    recency_score=0.90,
                    approval_score=1.0,
                    sme_score=0.7,
                    consistency_score=0.9,
                    audience_fit_score=1.0,
                    geography_fit_score=1.0,
                    penalty_score=0.0,
                    evidence_score=0.92,
                    strength_band=StrengthBand.HIGH,
                    explanation_json={"reasons": ["Label source present"]},
                    scored_at=now,
                ),
                EvidenceAssessment(
                    assessment_id="asm-2",
                    claim_id="clm-csr-1",
                    source_prior_score=0.75,
                    recency_score=0.90,
                    approval_score=1.0,
                    sme_score=0.6,
                    consistency_score=0.95,
                    audience_fit_score=1.0,
                    geography_fit_score=1.0,
                    penalty_score=0.0,
                    evidence_score=0.88,
                    strength_band=StrengthBand.HIGH,
                    explanation_json={"reasons": ["CSR evidence present"]},
                    scored_at=now,
                ),
                ClaimRelationship(
                    relationship_id="rel-1",
                    from_claim_id="clm-lbl-1",
                    to_claim_id="clm-csr-1",
                    relation_type=GraphRelationType.SUPPORTED_BY,
                    relation_metadata={"reason": "efficacy supports use context"},
                    created_at=now,
                ),
                ClaimRelationship(
                    relationship_id="rel-2",
                    from_claim_id="clm-lbl-1",
                    to_claim_id="clm-csr-1",
                    relation_type=GraphRelationType.CONTRADICTED_BY,
                    relation_metadata={"reason": "example conflict metadata"},
                    created_at=now,
                ),
            ]
        )
        session.commit()


def teardown_module() -> None:
    with engine.begin() as conn:
        from sqlalchemy import text
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))


def test_memory_search_and_explain_round_trip() -> None:
    response = client.post(
        "/memory/search",
        json={
            "question": "What is the approved dose for DRUG-A in NSCLC?",
            "user_role": "Medical_Information_Specialist",
            "audience": "HCP",
            "geography": "EU / EMA",
            "therapy_area": "NSCLC",
            "max_sources": 2,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["decision"] == "allow"
    assert len(body["ranked_claims"]) >= 1
    assert body["ranked_claims"][0]["claim_id"] == "clm-lbl-1"

    explain = client.post("/memory/explain", json={"query_id": body["query_id"]})
    assert explain.status_code == 200
    explain_body = explain.json()
    assert explain_body["policy_gating_outcome"] == "allow"
    assert "LBL-NSCLC-DRUGA-EMA-2024" in explain_body["selected_sources"]


def test_memory_claim_detail_returns_support_and_conflict_context() -> None:
    response = client.get("/memory/claims/clm-lbl-1")

    assert response.status_code == 200
    body = response.json()
    assert body["claim_id"] == "clm-lbl-1"
    assert len(body["supporting_chunks"]) == 1
    assert len(body["conflicting_sources"]) == 1
    assert len(body["graph_neighborhood"]) >= 1


def test_memory_explain_by_claim_id_returns_latest_assessment() -> None:
    response = client.post("/memory/explain", json={"claim_id": "clm-csr-1"})

    assert response.status_code == 200
    body = response.json()
    assert body["claim_id"] == "clm-csr-1"
    assert body["policy_gating_outcome"] == "claim_detail"
    assert body["evidence_breakdown"]["reasons"] == ["CSR evidence present"]
