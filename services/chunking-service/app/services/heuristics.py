from __future__ import annotations

import re
from dataclasses import dataclass
from uuid import uuid4

from app.db.models import ClaimType
from app.schemas.chunking import ChunkCandidate, ChunkPreviewRequest


HEADING_PATTERNS = [
    re.compile(r"^\d+(\.\d+)*\s+[A-Z].+$"),
    re.compile(r"^[A-Z][A-Z\s\-/]{5,}$"),
]

SECTION_HINTS = {
    "LBL": [
        "INDICATIONS AND USAGE",
        "POSOLOGY AND METHOD OF ADMINISTRATION",
        "CONTRAINDICATIONS",
        "SPECIAL WARNINGS AND PRECAUTIONS",
    ],
    "SOP-MED": [
        "PURPOSE",
        "SCOPE",
        "DOSING GUIDANCE",
        "MEDICAL RESPONSE RULES",
    ],
    "GDL": [
        "RECOMMENDATIONS",
        "BIOMARKER TESTING",
        "FIRST-LINE THERAPY",
        "FOLLOW-UP",
    ],
    "DOC-CSR": [
        "OBJECTIVE",
        "ENDPOINTS",
        "RESULTS",
        "LIMITATIONS",
    ],
}

CLAIM_KEYWORDS = {
    ClaimType.DOSE: {"dose", "dosing", "mg", "administration", "reduce", "interruption"},
    ClaimType.SAFETY: {"risk", "warning", "toxicity", "adverse", "contraindication", "ild"},
    ClaimType.BIOMARKER: {"egfr", "biomarker", "mutation", "test", "marker"},
    ClaimType.MONITORING: {"monitor", "baseline", "interval", "assessment", "follow-up"},
    ClaimType.INTERACTION: {"interaction", "concomitant", "cyp", "qt", "combination with"},
    ClaimType.LINE_OF_THERAPY: {"first-line", "later-line", "post-progression", "line of therapy"},
    ClaimType.COMPARISON_BOUNDARY: {"compare", "superiority", "versus", "boundary", "cross-molecule"},
    ClaimType.EFFICACY: {"response", "pfs", "os", "efficacy", "endpoint", "improve"},
}


@dataclass
class SectionBlock:
    heading: str
    page_start: int
    page_end: int
    paragraphs: list[str]


class ScientificChunker:
    def preview(self, request: ChunkPreviewRequest) -> list[ChunkCandidate]:
        sections = self._split_sections(request.source_class, request.text)
        chunks: list[ChunkCandidate] = []
        for section in sections:
            for paragraph in section.paragraphs:
                if not paragraph.strip():
                    continue
                normalized = self._normalize_text(paragraph)
                pieces = self._split_long_text(
                    normalized,
                    max_tokens=request.max_tokens,
                    overlap_tokens=request.overlap_tokens,
                )
                pieces = self._merge_short_pieces(pieces, request.min_tokens)
                for piece in pieces:
                    chunks.append(
                        ChunkCandidate(
                            chunk_id=str(uuid4()),
                            source_id=request.source_id,
                            version_id=request.version_id,
                            text=piece,
                            claim_type=self._infer_claim_type(section.heading, piece),
                            section_path=section.heading,
                            page_start=section.page_start,
                            page_end=section.page_end,
                            token_count=self._token_count(piece),
                            audience_fit=request.audience_suitability,
                            geography_fit=request.geography_scope,
                            therapy_area=request.therapy_area,
                        )
                    )
        return chunks

    # Common abbreviations in regulatory/medical documents that should not trigger sentence splits.
    _ABBREVIATION_RE = re.compile(
        r"\b(?:Dr|Fig|vs|i\.e|e\.g|et al|approx|incl|excl|dept|govt|no|vol|pt|wt|conc|max|min|avg|std)\.\s+",
        re.I,
    )
    _ABBR_PLACEHOLDER = "\x00ABBR\x00"

    @staticmethod
    def _split_sentences(text: str) -> list[str]:
        # Protect common abbreviations from being treated as sentence boundaries.
        protected = ScientificChunker._ABBREVIATION_RE.sub(
            lambda m: m.group().replace(". ", ScientificChunker._ABBR_PLACEHOLDER),
            text,
        )
        parts = re.split(r"(?<=[.!?])\s+", protected)
        return [
            part.strip().replace(ScientificChunker._ABBR_PLACEHOLDER, ". ")
            for part in parts
            if part.strip()
        ]

    def _split_long_text(self, text: str, *, max_tokens: int, overlap_tokens: int) -> list[str]:
        token_count = self._token_count(text)
        if token_count <= max_tokens:
            return [text]
        sentences = self._split_sentences(text)
        if not sentences:
            return [text]
        pieces: list[str] = []
        current: list[str] = []
        current_tokens = 0
        for sentence in sentences:
            sentence_tokens = self._token_count(sentence)
            if current and current_tokens + sentence_tokens > max_tokens:
                pieces.append(" ".join(current))
                if overlap_tokens > 0:
                    tail = self._tail_tokens(current, overlap_tokens)
                    current = [tail] if tail else []
                    current_tokens = self._token_count(tail) if tail else 0
                else:
                    current = []
                    current_tokens = 0
            current.append(sentence)
            current_tokens += sentence_tokens
        if current:
            pieces.append(" ".join(current))
        return pieces

    @staticmethod
    def _merge_short_pieces(pieces: list[str], min_tokens: int) -> list[str]:
        if not pieces:
            return pieces
        merged: list[str] = []
        for piece in pieces:
            if merged and len(piece.split()) < min_tokens:
                merged[-1] = f"{merged[-1]} {piece}".strip()
            else:
                merged.append(piece)
        return merged

    @staticmethod
    def _tail_tokens(sentences: list[str], overlap_tokens: int) -> str:
        joined_tokens = " ".join(sentences).split()
        if not joined_tokens:
            return ""
        tail = joined_tokens[-overlap_tokens:]
        return " ".join(tail)

    def _split_sections(self, source_class: str, raw_text: str) -> list[SectionBlock]:
        lines = raw_text.splitlines()
        current_heading = "UNSPECIFIED"
        current_page = 1
        current_paragraphs: list[str] = []
        sections: list[SectionBlock] = []
        section_start_page = 1

        def flush() -> None:
            nonlocal current_paragraphs, section_start_page, current_heading
            cleaned = [paragraph.strip() for paragraph in current_paragraphs if paragraph.strip()]
            if cleaned:
                sections.append(
                    SectionBlock(
                        heading=current_heading,
                        page_start=section_start_page,
                        page_end=current_page,
                        paragraphs=cleaned,
                    )
                )
            current_paragraphs = []
            section_start_page = current_page

        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                continue
            page_match = re.match(r"^\[\[PAGE:(\d+)\]\]$", line)
            if page_match:
                current_page = int(page_match.group(1))
                continue
            if self._is_heading(line, source_class):
                flush()
                current_heading = line
                continue
            current_paragraphs.extend(self._split_paragraph_line(line))

        flush()
        return sections

    def _is_heading(self, line: str, source_class: str) -> bool:
        if any(pattern.match(line) for pattern in HEADING_PATTERNS):
            return True
        hints = SECTION_HINTS.get(source_class, [])
        normalized = line.upper()
        return any(hint in normalized for hint in hints)

    @staticmethod
    def _split_paragraph_line(line: str) -> list[str]:
        return [part.strip() for part in re.split(r"\n{2,}|(?<=[.;])\s{2,}", line) if part.strip()]

    @staticmethod
    def _normalize_text(text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()

    @staticmethod
    def _token_count(text: str) -> int:
        return len(text.split())

    def _infer_claim_type(self, heading: str, text: str) -> ClaimType:
        haystack = f"{heading} {text}".lower()
        scores: dict[ClaimType, int] = {}
        for claim_type, keywords in CLAIM_KEYWORDS.items():
            scores[claim_type] = sum(1 for keyword in keywords if keyword in haystack)
        best_type, best_score = max(scores.items(), key=lambda item: item[1])
        if best_score == 0:
            return ClaimType.EFFICACY
        return best_type
