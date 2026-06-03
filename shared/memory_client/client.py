"""MemoryClient — typed HTTP client for the AI Knowledge Spine Memory API."""

from __future__ import annotations

import httpx

from memory_client.models import (
    ClaimDetail,
    ExplainRequest,
    ExplainResponse,
    SearchRequest,
    SearchResponse,
)


class _MemoryNamespace:
    """Namespaced accessor: ``client.memory.search(...)``, etc."""

    def __init__(self, http: httpx.Client) -> None:
        self._http = http

    def search(
        self,
        question: str,
        user_role: str,
        audience: str,
        geography: str,
        therapy_area: str,
        *,
        min_evidence_score: float = 0.55,
        max_sources: int = 5,
        allowed_source_classes: list[str] | None = None,
        policy_profile: str = "mi_standard",
        query_embedding: list[float] | None = None,
    ) -> SearchResponse:
        """Search the Knowledge Spine.

        Example::

            result = client.memory.search(
                question="What are the approved dose boundaries for DRUG-A in NSCLC?",
                user_role="Medical_Information_Specialist",
                audience="HCP",
                geography="EU / EMA",
                therapy_area="NSCLC",
            )
        """
        body = SearchRequest(
            question=question,
            user_role=user_role,
            audience=audience,
            geography=geography,
            therapy_area=therapy_area,
            min_evidence_score=min_evidence_score,
            max_sources=max_sources,
            allowed_source_classes=allowed_source_classes,
            policy_profile=policy_profile,
            query_embedding=query_embedding,
        )
        response = self._http.post("/memory/search", json=body.model_dump(exclude_none=True))
        response.raise_for_status()
        return SearchResponse.model_validate(response.json())

    def get_claim(self, claim_id: str) -> ClaimDetail:
        """Fetch a single claim with full provenance, graph neighborhood, and evidence assessment."""
        response = self._http.get(f"/memory/claims/{claim_id}")
        response.raise_for_status()
        return ClaimDetail.model_validate(response.json())

    def get_claims_batch(self, claim_ids: list[str]) -> list[ClaimDetail]:
        """Fetch multiple claims in a single batch request."""
        if not claim_ids:
            return []
        joined = ",".join(claim_ids)
        response = self._http.get(f"/memory/claims", params={"ids": joined})
        response.raise_for_status()
        return [ClaimDetail.model_validate(item) for item in response.json()]

    def explain(self, query_id: str) -> ExplainResponse:
        """Explain why sources were selected or excluded for a prior search query."""
        body = ExplainRequest(query_id=query_id)
        response = self._http.post("/memory/explain", json=body.model_dump())
        response.raise_for_status()
        return ExplainResponse.model_validate(response.json())


class MemoryClient:
    """Top-level SDK client for the AI Knowledge Spine Memory API.

    Instantiate once per process and reuse:

    .. code-block:: python

        from memory_client import MemoryClient

        client = MemoryClient(base_url="http://localhost:8000")

        # Search
        result = client.memory.search(
            question="What is the approved first-line use boundary for DRUG-A?",
            user_role="Internal_Medical_Reviewer",
            audience="Internal",
            geography="EU / EMA",
            therapy_area="NSCLC",
        )
        for claim in result.ranked_claims:
            print(claim.strength_band, claim.evidence_score, claim.text)

        # Explain source selection
        explanation = client.memory.explain(result.query_id)
        print(explanation.policy_gating_outcome)

        # Fetch a claim by ID
        detail = client.memory.get_claim(result.ranked_claims[0].claim_id)
        print(detail.latest_evidence_assessment)
    """

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        *,
        timeout: float = 30.0,
        headers: dict[str, str] | None = None,
    ) -> None:
        self._http = httpx.Client(
            base_url=base_url,
            timeout=timeout,
            headers={"Content-Type": "application/json", **(headers or {})},
        )
        self.memory = _MemoryNamespace(self._http)

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        self._http.close()

    def __enter__(self) -> MemoryClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
