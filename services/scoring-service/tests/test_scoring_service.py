from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.models import Claim
from app.db.session import engine, SessionLocal
from app.main import app


client = TestClient(app)


def setup_module() -> None:
    Base.metadata.create_all(bind=engine)


def teardown_module() -> None:
    Base.metadata.drop_all(bind=engine)


def test_preview_high_strength_band() -> None:
    response = client.post(
        "/scoring/preview",
        json={
            "source_prior_score": 1.0,
            "recency_score": 0.9,
            "approval_score": 1.0,
            "sme_score": 0.8,
            "consistency_score": 0.9,
            "audience_fit_score": 1.0,
            "geography_fit_score": 1.0,
            "penalty_score": 0.0,
            "reasons": ["Label source present", "Current approved version used"],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["decision"]["strength_band"] == "High"
    assert body["decision"]["runtime_decision"] == "allow_strong_support"
    assert body["score_breakdown"]["evidence_score"] >= 0.8


def test_create_assessment_updates_claim() -> None:
    with SessionLocal() as session:
        session.add(
            Claim(
                claim_id="clm-001",
                canonical_text="Dose reductions must remain within approved label boundaries.",
                claim_type="dose",
                approval_state="approved",
            )
        )
        session.commit()

    response = client.post(
        "/scoring/assessments",
        json={
            "claim_id": "clm-001",
            "source_prior_score": 0.95,
            "recency_score": 0.90,
            "approval_score": 1.0,
            "sme_score": 0.6,
            "consistency_score": 0.85,
            "audience_fit_score": 1.0,
            "geography_fit_score": 1.0,
            "penalty_score": 0.10,
            "reasons": ["Superseded source penalty applied but current evidence remains strong"],
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["claim_id"] == "clm-001"
    assert body["strength_band"] in {"High", "Medium"}

    latest_response = client.get("/scoring/claims/clm-001/latest")
    assert latest_response.status_code == 200
    latest_body = latest_response.json()
    assert latest_body["claim_id"] == "clm-001"
    assert latest_body["evidence_score"] > 0.0
