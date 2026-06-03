import os

os.environ["AKS_OLLAMA_ENABLED"] = "false"

from datetime import UTC, date, datetime

from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.models import (
    ApprovalState,
    Chunk,
    Claim,
    ClaimEvidenceLink,
    ClaimRelationship,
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
                    source_id="SOP-MED-NSCLC-010",
                    source_class=SourceClass.SOP_MED,
                    title="Internal dosing SOP",
                    therapy_area="NSCLC",
                    molecule="DRUG-A",
                    geography="EU / EMA",
                    audience_scope=["Internal"],
                    sensitivity_class=SensitivityClass.INTERNAL_ONLY,
                    approval_state=ApprovalState.APPROVED,
                    current_version_id="ver-sop-1",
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
                    approval_date=date(2024, 1, 1),
                    is_latest_approved=True,
                    created_at=now,
                ),
                SourceVersion(
                    version_id="ver-sop-1",
                    source_id="SOP-MED-NSCLC-010",
                    version_label="v1",
                    approval_state=ApprovalState.APPROVED,
                    approval_date=date(2025, 1, 1),
                    is_latest_approved=True,
                    created_at=now,
                ),
                SourceVersion(
                    version_id="ver-csr-1",
                    source_id="DOC-CSR-NSCLC-014",
                    version_label="v1",
                    approval_state=ApprovalState.APPROVED,
                    approval_date=date(2025, 2, 1),
                    is_latest_approved=True,
                    created_at=now,
                ),
                Chunk(
                    chunk_id="chk-lbl-1",
                    source_id="LBL-NSCLC-DRUGA-EMA-2024",
                    version_id="ver-lbl-1",
                    text="The recommended dose is 80 mg once daily for first-line metastatic NSCLC.",
                    claim_type="dose",
                    section_path="2 POSOLOGY AND METHOD OF ADMINISTRATION",
                    page_start=2,
                    page_end=2,
                    token_count=12,
                    audience_fit=["HCP", "Internal"],
                    geography_fit="EU / EMA",
                    therapy_area="NSCLC",
                    created_at=now,
                ),
                Chunk(
                    chunk_id="chk-sop-1",
                    source_id="SOP-MED-NSCLC-010",
                    version_id="ver-sop-1",
                    text="Internal responders should mention approved dose boundaries for DRUG-A in NSCLC.",
                    claim_type="dose",
                    section_path="DOSING GUIDANCE",
                    page_start=1,
                    page_end=1,
                    token_count=11,
                    audience_fit=["Internal"],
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
                    explanation_json={"reasons": ["CSR support available"]},
                    scored_at=now,
                ),
                ClaimRelationship(
                    relationship_id="rel-1",
                    from_claim_id="clm-lbl-1",
                    to_claim_id="clm-csr-1",
                    relation_type=GraphRelationType.SUPPORTED_BY,
                    relation_metadata={"reason": "efficacy context supports use boundary"},
                    created_at=now,
                ),
            ]
        )
        session.commit()


def teardown_module() -> None:
    Base.metadata.drop_all(bind=engine)


def test_hcp_audience_filters_internal_only_source() -> None:
    response = client.post(
        "/retrieval/search",
        json={
            "question": "What is the approved dose for DRUG-A in NSCLC?",
            "user_role": "Medical_Information_Specialist",
            "audience": "HCP",
            "geography": "EU / EMA",
            "therapy_area": "NSCLC",
            "max_sources": 3,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["decision"]["outcome"] == "allow"
    assert all(candidate["source_id"] != "SOP-MED-NSCLC-010" for candidate in body["candidates"])
    assert any(candidate["source_class"] == "LBL" for candidate in body["candidates"])


def test_label_first_requirement_routes_when_label_missing() -> None:
    response = client.post(
        "/retrieval/search",
        json={
            "question": "What is the approved dose for DRUG-A in NSCLC?",
            "user_role": "Internal_Medical_Reviewer",
            "audience": "Internal",
            "geography": "EU / EMA",
            "therapy_area": "NSCLC",
            "allowed_source_classes": ["SOP-MED"],
            "max_sources": 3,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["decision"]["outcome"] == "route_sme_review"
    assert body["decision"]["label_requirement_satisfied"] is False
    assert body["candidates"] == []


def test_evidence_and_graph_support_help_rank_candidate() -> None:
    response = client.post(
        "/retrieval/search",
        json={
            "question": "Summarize progression free survival evidence for DRUG-A in NSCLC.",
            "user_role": "Medical_Information_Specialist",
            "audience": "HCP",
            "geography": "EU / EMA",
            "therapy_area": "NSCLC",
            "max_sources": 2,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["decision"]["outcome"] == "allow"
    assert body["candidates"][0]["source_id"] == "DOC-CSR-NSCLC-014"
    assert body["candidates"][0]["final_score"] > 0.0
