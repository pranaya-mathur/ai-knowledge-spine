"""AI Knowledge Spine — Memory API Python SDK.

Exposes a typed ``MemoryClient`` that wraps the three canonical Memory API
endpoints promised in Proposal 01:

    POST /memory/search
    GET  /memory/claims/{id}
    POST /memory/explain

Usage::

    from memory_client import MemoryClient

    client = MemoryClient(base_url="http://localhost:8000")

    result = client.memory.search(
        question="What are the approved dose-adjustment boundaries for DRUG-A in first-line metastatic NSCLC?",
        user_role="Medical_Information_Specialist",
        audience="HCP",
        geography="EU / EMA",
        therapy_area="NSCLC",
    )
    print(result.decision, result.ranked_claims[0].evidence_score)
"""

from memory_client.client import MemoryClient
from memory_client.models import (
    ClaimDetail,
    ExplainRequest,
    ExplainResponse,
    RankedClaim,
    SearchRequest,
    SearchResponse,
    SourceCitation,
)

__all__ = [
    "MemoryClient",
    "SearchRequest",
    "SearchResponse",
    "RankedClaim",
    "SourceCitation",
    "ClaimDetail",
    "ExplainRequest",
    "ExplainResponse",
]
