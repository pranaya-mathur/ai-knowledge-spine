from datetime import date

from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import engine
from app.main import app


client = TestClient(app)


def setup_module() -> None:
    Base.metadata.create_all(bind=engine)


def teardown_module() -> None:
    Base.metadata.drop_all(bind=engine)


def test_create_source() -> None:
    response = client.post(
        "/sources",
        json={
            "source_id": "LBL-NSCLC-DRUGA-EMA-2024",
            "source_class": "LBL",
            "title": "DRUG-A EMA Label 2024",
            "therapy_area": "NSCLC",
            "molecule": "DRUG-A",
            "geography": "EU / EMA",
            "audience_scope": ["HCP", "Internal"],
            "sensitivity_class": "external",
            "approval_state": "approved",
            "effective_date": str(date(2024, 1, 10)),
            "expiry_date": None,
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["source_id"] == "LBL-NSCLC-DRUGA-EMA-2024"
    assert body["hygiene_status"] == "active"


def test_add_approved_version_promotes_current_version() -> None:
    create_response = client.post(
        "/sources",
        json={
            "source_id": "SOP-MED-NSCLC-010",
            "source_class": "SOP-MED",
            "title": "Medical SOP",
            "therapy_area": "NSCLC",
            "molecule": None,
            "geography": "EU / EMA",
            "audience_scope": ["Internal"],
            "sensitivity_class": "internal_only",
            "approval_state": "draft",
        },
    )
    assert create_response.status_code == 201

    version_response = client.post(
        "/sources/SOP-MED-NSCLC-010/versions",
        json={
            "version_label": "v1.0",
            "approval_state": "approved",
            "approval_date": str(date(2025, 1, 15)),
            "storage_uri": "s3://controlled/sop-med-nsclc-010-v1.pdf",
        },
    )

    assert version_response.status_code == 201
    version_body = version_response.json()
    assert version_body["is_latest_approved"] is True

    source_response = client.get("/sources/SOP-MED-NSCLC-010")
    assert source_response.status_code == 200
    source_body = source_response.json()
    assert source_body["current_version_id"] == version_body["version_id"]
    assert source_body["approval_state"] == "approved"
    assert len(source_body["versions"]) == 1
