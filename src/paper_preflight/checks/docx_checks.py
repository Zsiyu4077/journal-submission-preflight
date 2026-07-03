from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from paper_preflight.models import CheckItem, JournalProfile


@dataclass(slots=True)
class ManuscriptFacts:
    path: Path
    paragraphs: list[str]
    title: str | None
    abstract: str
    keywords: list[str]
    figure_captions: list[tuple[int, int, str]]
    table_captions: list[tuple[int, int, str]]
    figure_refs: list[tuple[int, int, str]]
    table_refs: list[tuple[int, int, str]]
    reference_entries: list[str]
    section_headings: list[str]


def analyze_docx(path: str | Path) -> ManuscriptFacts:
    try:
        from docx import Document
    except ImportError as exc:
        raise RuntimeError("python-docx is required for DOCX checks") from exc

    doc = Document(str(path))
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]

    title = paragraphs[0] if paragraphs else None
    abstract = _extract_abstract(paragraphs)
    keywords = _extract_keywords(paragraphs)
    figure_captions = _extract_captions(paragraphs, "Figure")
    table_captions = _extract_captions(paragraphs, "Table")
    figure_refs = _extract_refs(paragraphs, "figure")
    table_refs = _extract_refs(paragraphs, "table")
    reference_entries = _extract_references(paragraphs)
    section_headings = _extract_section_headings(paragraphs)

    return ManuscriptFacts(
        path=Path(path),
        paragraphs=paragraphs,
        title=title,
        abstract=abstract,
        keywords=keywords,
        figure_captions=figure_captions,
        table_captions=table_captions,
        figure_refs=figure_refs,
        table_refs=table_refs,
        reference_entries=reference_entries,
        section_headings=section_headings,
    )


def check_manuscript(path: str | Path, profile: JournalProfile) -> tuple[list[CheckItem], ManuscriptFacts]:
    facts = analyze_docx(path)
    items: list[CheckItem] = []
    items.extend(_check_structure(facts, profile))
    items.extend(_check_abstract(facts, profile))
    items.extend(_check_keywords(facts, profile))
    items.extend(_check_declarations(facts, profile))
    items.extend(_check_figures_and_tables(facts))
    items.extend(_check_references(facts, profile))
    items.extend(_check_obvious_surface_errors(facts))
    return items, facts


def _word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)?", text))


def _extract_abstract(paragraphs: list[str]) -> str:
    for i, text in enumerate(paragraphs):
        if text.lower() == "abstract":
            chunk: list[str] = []
            for next_text in paragraphs[i + 1 :]:
                lower = next_text.lower()
                if lower.startswith("keywords") or re.match(r"^\d+\.?\s+\S", next_text):
                    break
                chunk.append(next_text)
            return " ".join(chunk)
    return ""


def _extract_keywords(paragraphs: list[str]) -> list[str]:
    for text in paragraphs:
        if text.lower().startswith(("keywords", "key words")):
            _, _, value = text.partition(":")
            if not value:
                value = re.sub(r"^key\s*words?", "", text, flags=re.I).strip()
            return [item.strip(" ;,") for item in value.split(",") if item.strip(" ;,")]
    return []


def _extract_captions(paragraphs: list[str], kind: str) -> list[tuple[int, int, str]]:
    pattern = re.compile(rf"^{kind}\s+(\d+)\.", re.I)
    output: list[tuple[int, int, str]] = []
    for idx, text in enumerate(paragraphs):
        match = pattern.match(text)
        if match:
            output.append((idx, int(match.group(1)), text))
    return output


def _extract_refs(paragraphs: list[str], kind: str) -> list[tuple[int, int, str]]:
    if kind == "figure":
        pattern = re.compile(r"\b(?:Fig\.|Figure)\s*(\d+)\b", re.I)
        caption_pattern = re.compile(r"^Figure\s+\d+\.", re.I)
    else:
        pattern = re.compile(r"\bTable\s*(\d+)\b", re.I)
        caption_pattern = re.compile(r"^Table\s+\d+\.", re.I)

    refs: list[tuple[int, int, str]] = []
    for idx, text in enumerate(paragraphs):
        if caption_pattern.match(text):
            continue
        for match in pattern.finditer(text):
            refs.append((idx, int(match.group(1)), text))
    return refs


def _extract_references(paragraphs: list[str]) -> list[str]:
    for i, text in enumerate(paragraphs):
        if text.lower() == "references":
            return paragraphs[i + 1 :]
    return []


def _extract_section_headings(paragraphs: list[str]) -> list[str]:
    headings: list[str] = []
    for text in paragraphs:
        if re.match(r"^\d+(?:\.\d+)*\.?\s+\S", text):
            headings.append(text)
        elif text.lower() in {
            "abstract",
            "references",
            "funding",
            "data availability",
            "declaration of competing interest",
            "credit authorship contribution statement",
            "author statement",
        }:
            headings.append(text)
    return headings


def _check_structure(facts: ManuscriptFacts, profile: JournalProfile) -> list[CheckItem]:
    items: list[CheckItem] = []
    text = "\n".join(facts.paragraphs)
    lower = text.lower()

    checks = {
        "title": bool(facts.title),
        "authors": _has_likely_authors(facts.paragraphs),
        "abstract": bool(facts.abstract),
        "keywords": bool(facts.keywords),
        "figures": bool(facts.figure_captions),
        "tables": bool(facts.table_captions),
        "references": bool(facts.reference_entries),
        "main text": bool(re.search(r"^\s*1\.?\s+", text, re.M)) or "introduction" in lower,
    }

    for section in profile.manuscript_sections:
        key = section.lower()
        present = checks.get(key, key in lower)
        items.append(
            CheckItem(
                f"manuscript.structure.{key.replace(' ', '_')}",
                f"Manuscript structure: {section}",
                "pass" if present else "fail",
                f"{'Detected' if present else 'Missing'} manuscript component: {section}.",
                severity="major" if not present else "info",
            )
        )
    return items


def _has_likely_authors(paragraphs: list[str]) -> bool:
    for text in paragraphs[:8]:
        if "," in text and not text.lower().startswith(("abstract", "keywords")):
            return True
        if re.search(r"\b[A-Z][a-z]+\s+[A-Z]{2,}\b", text):
            return True
    return False


def _check_abstract(facts: ManuscriptFacts, profile: JournalProfile) -> list[CheckItem]:
    if not facts.abstract:
        return [
            CheckItem(
                "manuscript.abstract.exists",
                "Abstract present",
                "fail",
                "No abstract text was detected.",
                severity="major",
            )
        ]

    count = _word_count(facts.abstract)
    if profile.abstract_max_words is None:
        return [
            CheckItem(
                "manuscript.abstract.word_count",
                "Abstract word count",
                "info",
                f"Abstract contains {count} words. No limit is configured.",
            )
        ]
    status = "pass" if count <= profile.abstract_max_words else "fail"
    return [
        CheckItem(
            "manuscript.abstract.word_count",
            "Abstract word count",
            status,
            f"Abstract contains {count} words; configured limit is {profile.abstract_max_words}.",
            severity="major" if status == "fail" else "info",
        )
    ]


def _check_keywords(facts: ManuscriptFacts, profile: JournalProfile) -> list[CheckItem]:
    count = len(facts.keywords)
    if profile.keywords_min is None or profile.keywords_max is None:
        status = "pass" if count else "warn"
        message = f"Detected {count} keywords. No keyword range is configured."
    else:
        status = "pass" if profile.keywords_min <= count <= profile.keywords_max else "fail"
        message = (
            f"Detected {count} keywords; configured range is "
            f"{profile.keywords_min}-{profile.keywords_max}."
        )
    return [
        CheckItem(
            "manuscript.keywords.count",
            "Keyword count",
            status,
            message,
            severity="major" if status == "fail" else "info",
            evidence=", ".join(facts.keywords),
        )
    ]


def _check_declarations(facts: ManuscriptFacts, profile: JournalProfile) -> list[CheckItem]:
    text = "\n".join(facts.paragraphs).lower()
    items: list[CheckItem] = []
    aliases = {
        "credit authorship contribution statement": [
            "credit authorship contribution statement",
            "author statement",
            "author contributions",
        ],
        "declaration of competing interest": [
            "declaration of competing interest",
            "conflict of interest",
            "competing interests",
        ],
    }

    for required in profile.required_declarations:
        key = required.lower()
        options = aliases.get(key, [key])
        present = any(option in text for option in options)
        status = "pass" if present else "warn"
        message = (
            f"Detected declaration section: {required}."
            if present
            else f"Could not find declaration section: {required}."
        )
        items.append(
            CheckItem(
                f"manuscript.declaration.{key.replace(' ', '_')}",
                f"Declaration section: {required}",
                status,
                message,
                severity="minor",
            )
        )
    return items


def _check_figures_and_tables(facts: ManuscriptFacts) -> list[CheckItem]:
    items: list[CheckItem] = []
    items.extend(_check_number_sequence("figure", facts.figure_captions))
    items.extend(_check_number_sequence("table", facts.table_captions))
    items.extend(_check_refs_match_captions("figure", facts.figure_captions, facts.figure_refs))
    items.extend(_check_refs_match_captions("table", facts.table_captions, facts.table_refs))
    return items


def _check_number_sequence(kind: str, captions: list[tuple[int, int, str]]) -> list[CheckItem]:
    if not captions:
        return [
            CheckItem(
                f"manuscript.{kind}.captions",
                f"{kind.title()} captions",
                "info",
                f"No {kind} captions detected.",
            )
        ]
    nums = [num for _, num, _ in captions]
    expected = list(range(1, max(nums) + 1))
    status = "pass" if nums == expected else "fail"
    return [
        CheckItem(
            f"manuscript.{kind}.numbering",
            f"{kind.title()} numbering continuity",
            status,
            f"Detected {kind} numbers {nums}; expected {expected}.",
            severity="major" if status == "fail" else "info",
        )
    ]


def _check_refs_match_captions(
    kind: str,
    captions: list[tuple[int, int, str]],
    refs: list[tuple[int, int, str]],
) -> list[CheckItem]:
    items: list[CheckItem] = []
    caption_nums = {num for _, num, _ in captions}
    ref_nums = {num for _, num, _ in refs}
    missing_refs = sorted(caption_nums - ref_nums)
    missing_captions = sorted(ref_nums - caption_nums)

    if missing_refs:
        items.append(
            CheckItem(
                f"manuscript.{kind}.missing_text_refs",
                f"{kind.title()} captions cited in text",
                "warn",
                f"Some {kind} captions have no in-text reference detected.",
                severity="minor",
                evidence=", ".join(str(n) for n in missing_refs),
            )
        )
    else:
        items.append(
            CheckItem(
                f"manuscript.{kind}.missing_text_refs",
                f"{kind.title()} captions cited in text",
                "pass",
                f"All detected {kind} captions are cited in text.",
            )
        )

    if missing_captions:
        items.append(
            CheckItem(
                f"manuscript.{kind}.missing_captions",
                f"{kind.title()} references have captions",
                "fail",
                f"Some in-text {kind} references have no matching caption.",
                severity="major",
                evidence=", ".join(str(n) for n in missing_captions),
            )
        )

    late = []
    caption_position = {num: idx for idx, num, _ in captions}
    first_ref_position: dict[int, int] = {}
    for idx, num, _ in refs:
        first_ref_position.setdefault(num, idx)
    for num, cap_idx in caption_position.items():
        if num in first_ref_position and first_ref_position[num] > cap_idx:
            late.append(num)
    if late:
        items.append(
            CheckItem(
                f"manuscript.{kind}.first_reference_order",
                f"{kind.title()} first reference before caption",
                "warn",
                f"Some {kind} captions appear before their first in-text reference.",
                evidence=", ".join(str(n) for n in late),
                severity="minor",
            )
        )
    else:
        items.append(
            CheckItem(
                f"manuscript.{kind}.first_reference_order",
                f"{kind.title()} first reference before caption",
                "pass",
                f"Detected {kind} references appear before their captions where applicable.",
            )
        )
    return items


def _check_references(facts: ManuscriptFacts, profile: JournalProfile) -> list[CheckItem]:
    items: list[CheckItem] = []
    refs = facts.reference_entries
    if not refs:
        return [
            CheckItem(
                "manuscript.references.exists",
                "Reference list present",
                "fail",
                "No reference list was detected.",
                severity="major",
            )
        ]

    items.append(
        CheckItem(
            "manuscript.references.count",
            "Reference list present",
            "pass",
            f"Detected {len(refs)} reference-list paragraphs.",
        )
    )

    text = "\n".join(facts.paragraphs)
    citations = [int(x) for x in re.findall(r"\[(\d+)\]", text)]
    if citations:
        max_citation = max(citations)
        status = "pass" if max_citation <= len(refs) else "fail"
        items.append(
            CheckItem(
                "manuscript.references.citation_range",
                "In-text citation range",
                status,
                f"Maximum in-text citation is [{max_citation}], and {len(refs)} references were detected.",
                severity="major" if status == "fail" else "info",
            )
        )
    else:
        items.append(
            CheckItem(
                "manuscript.references.citations_detected",
                "In-text citations detected",
                "warn",
                "No square-bracket numeric citations were detected.",
                severity="minor",
            )
        )

    doi_pattern = re.compile(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+")
    doi_count = sum(1 for ref in refs if doi_pattern.search(ref))
    items.append(
        CheckItem(
            "manuscript.references.doi_syntax",
            "Reference DOI syntax",
            "pass" if doi_count else "warn",
            f"Detected DOI-like strings in {doi_count} reference entries.",
            severity="minor",
        )
    )
    return items


def _check_obvious_surface_errors(facts: ManuscriptFacts) -> list[CheckItem]:
    items: list[CheckItem] = []
    text = "\n".join(facts.paragraphs)
    typo_map = {
        "volage": "voltage",
        "dielctric": "dielectric",
        "resluts": "results",
        "modle": "model",
    }
    findings: list[str] = []
    lower = text.lower()
    for typo, correction in typo_map.items():
        if typo in lower:
            findings.append(f"{typo} -> {correction}")

    chinese_punct = sorted(set(ch for ch in text if ch in "，。；：（）【】"))
    if chinese_punct:
        findings.append(f"Chinese punctuation detected: {' '.join(chinese_punct)}")

    if findings:
        items.append(
            CheckItem(
                "manuscript.surface_errors",
                "Obvious spelling or punctuation issues",
                "warn",
                "Potential surface-level errors were detected.",
                severity="minor",
                evidence="; ".join(findings),
            )
        )
    else:
        items.append(
            CheckItem(
                "manuscript.surface_errors",
                "Obvious spelling or punctuation issues",
                "pass",
                "No configured obvious typo or Chinese punctuation issue was detected.",
            )
        )
    return items
