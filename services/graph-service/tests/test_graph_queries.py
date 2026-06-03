from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.models import Claim, ClaimRelationship, Disease, Geography, GraphRelationType, Molecule, Population
from app.db.session import SessionLocal, engine
from app.main import app


client = TestClient(app)


def setup_module() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        session.add_all(
            [
                Disease(disease_id="dis-nsclc", name="NSCLC", therapy_area="NSCLC"),
                Molecule(molecule_id="mol-druga", name="DRUG-A"),
                Population(population_id="pop-egfr", name="EGFR positive"),
                Geography(geography_id="geo-eu", name="EU", regulatory_scope="EMA"),
                Claim(
                    claim_id="clm-1",
                    canonical_text="DRUG-A is approved in first-line EGFR-positive NSCLC.",
                    claim_type="line_of_therapy",
                    disease_id="dis-nsclc",
                    molecule_id="mol-druga",
                    population_id="pop-egfr",
                    geography_id="geo-eu",
                    approval_state="approved",
                ),
                Claim(
                    claim_id="clm-2",
                    canonical_text="DRUG-A improves PFS in EGFR-positive NSCLC.",
                    claim_type="efficacy",
                    disease_id="dis-nsclc",
                    molecule_id="mol-druga",
                    population_id="pop-egfr",
                    geography_id="geo-eu",
                    approval_state="approved",
                ),
                Claim(
                    claim_id="clm-3",
                    canonical_text="A superseded source suggests a conflicting later-line boundary.",
                    claim_type="line_of_therapy",
                    disease_id="dis-nsclc",
                    molecule_id="mol-druga",
                    population_id="pop-egfr",
                    geography_id="geo-eu",
                    approval_state="superseded",
                ),
                ClaimRelationship(
                    relationship_id="rel-1",
                    from_claim_id="clm-1",
                    to_claim_id="clm-2",
                    relation_type=GraphRelationType.SUPPORTED_BY,
                    relation_metadata={"reason": "shared disease and molecule"},
                ),
                ClaimRelationship(
                    relationship_id="rel-2",
                    from_claim_id="clm-1",
                    to_claim_id="clm-3",
                    relation_type=GraphRelationType.CONTRADICTED_BY,
                    relation_metadata={"reason": "same population, different boundary"},
                ),
            ]
        )
        session.commit()


def teardown_module() -> None:
    Base.metadata.drop_all(bind=engine)


def test_neighborhood_returns_edges_and_nodes() -> None:
    response = client.get("/graph/claims/clm-1/neighborhood?depth=2")

    assert response.status_code == 200
    body = response.json()
    assert body["root_claim_id"] == "clm-1"
    assert len(body["nodes"]) >= 3
    assert any(edge["relation_type"] == "SUPPORTED_BY" for edge in body["edges"])


def test_contradictions_endpoint_returns_conflicting_edge() -> None:
    response = client.get("/graph/claims/clm-1/contradictions")

    assert response.status_code == 200
    body = response.json()
    assert body["claim_id"] == "clm-1"
    assert len(body["contradictions"]) == 1
    assert body["contradictions"][0]["relation_type"] == "CONTRADICTED_BY"


def test_paths_endpoint_returns_path_sequence() -> None:
    response = client.get("/graph/claims/clm-1/paths/clm-2")

    assert response.status_code == 200
    body = response.json()
    assert body["source_claim_id"] == "clm-1"
    assert body["target_claim_id"] == "clm-2"
    assert len(body["paths"]) == 1
    assert body["paths"][0][0]["relation_type"] == "SUPPORTED_BY"
