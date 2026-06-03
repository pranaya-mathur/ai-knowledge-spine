from app.db.models import ClaimType
from app.schemas.chunking import ChunkPreviewRequest
from app.services.heuristics import ScientificChunker


def test_preview_splits_sections_and_pages() -> None:
    chunker = ScientificChunker()
    request = ChunkPreviewRequest(
        source_id="LBL-NSCLC-DRUGA-EMA-2024",
        version_id="ver-001",
        source_class="LBL",
        therapy_area="NSCLC",
        geography_scope="EU / EMA",
        audience_suitability=["HCP", "Internal"],
        text="""
[[PAGE:1]]
1 INDICATIONS AND USAGE
DRUG-A is indicated for first-line metastatic NSCLC in EGFR-positive disease.

[[PAGE:2]]
2 POSOLOGY AND METHOD OF ADMINISTRATION
The recommended dose is 80 mg once daily and interruption is required for severe toxicity.
        """,
    )

    response = chunker.preview(request)

    assert len(response) == 2
    assert response[0].section_path == "1 INDICATIONS AND USAGE"
    assert response[0].page_start == 1
    assert response[1].page_start == 2
    assert response[1].claim_type == ClaimType.DOSE


def test_preview_infers_biomarker_claim_type() -> None:
    chunker = ScientificChunker()
    request = ChunkPreviewRequest(
        source_id="GDL-NSCLC-2025-03",
        version_id="ver-002",
        source_class="GDL",
        therapy_area="NSCLC",
        geography_scope="EU / EMA",
        audience_suitability=["HCP"],
        text="""
BIOMARKER TESTING
Validated EGFR mutation testing should be completed before treatment selection.
        """,
    )

    response = chunker.preview(request)

    assert len(response) == 1
    assert response[0].claim_type == ClaimType.BIOMARKER


def test_preview_subsplits_long_paragraphs_with_overlap() -> None:
    chunker = ScientificChunker()
    long_sentences = " ".join(
        f"Sentence number {i} establishes a dosing safety guidance for DRUG-A in NSCLC."
        for i in range(120)
    )
    request = ChunkPreviewRequest(
        source_id="LBL-LONG-1",
        version_id="ver-long-1",
        source_class="LBL",
        therapy_area="NSCLC",
        geography_scope="EU / EMA",
        audience_suitability=["HCP"],
        text=f"POSOLOGY AND METHOD OF ADMINISTRATION\n{long_sentences}",
        max_tokens=80,
        overlap_tokens=15,
        min_tokens=20,
    )

    response = chunker.preview(request)

    assert len(response) >= 3, "long paragraph should be sub-split"
    for chunk in response:
        assert chunk.token_count <= 110, "sub-chunks should stay close to max_tokens"
        assert chunk.section_path == "POSOLOGY AND METHOD OF ADMINISTRATION"
    overlap_pairs = list(zip(response, response[1:]))
    assert any(
        pair[1].text.startswith(" ".join(pair[0].text.split()[-5:]))
        or " ".join(pair[0].text.split()[-5:]) in pair[1].text
        for pair in overlap_pairs
    ), "consecutive chunks should share an overlap suffix"


def test_preview_merges_tiny_trailing_fragments() -> None:
    chunker = ScientificChunker()
    text = (
        "POSOLOGY AND METHOD OF ADMINISTRATION\n"
        + "DRUG-A is administered once daily at the recommended approved EU label dose for first-line metastatic NSCLC. "
        + "Dose reductions follow the approved EU label boundaries and clinician discretion in the package insert. "
        + "Stop."
    )
    request = ChunkPreviewRequest(
        source_id="LBL-MERGE-1",
        version_id="ver-merge-1",
        source_class="LBL",
        therapy_area="NSCLC",
        geography_scope="EU / EMA",
        audience_suitability=["HCP"],
        text=text,
        max_tokens=40,
        overlap_tokens=0,
        min_tokens=10,
    )

    response = chunker.preview(request)

    for chunk in response:
        assert chunk.token_count >= 5, "tiny fragments should be merged into the previous chunk"
