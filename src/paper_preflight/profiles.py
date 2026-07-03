from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import replace
from pathlib import Path
from typing import Any

from .models import JournalProfile, RequirementLevel


COMMON_MANUSCRIPT_SECTIONS = [
    "title",
    "authors",
    "abstract",
    "keywords",
    "main text",
    "references",
]

COMMON_FILE_ROLES: dict[str, RequirementLevel] = {
    "manuscript": "required",
    "figures": "unknown",
    "highlights": "unknown",
    "graphical_abstract": "unknown",
    "supplementary": "unknown",
    "cover_letter": "unknown",
}


def make_base_profile(journal_name: str | None = None) -> JournalProfile:
    """Create a conservative blank profile before guide extraction."""

    name = journal_name.strip() if journal_name else "Generated journal profile"
    return JournalProfile(
        name=name,
        file_requirements=dict(COMMON_FILE_ROLES),
        manuscript_sections=list(COMMON_MANUSCRIPT_SECTIONS),
        raw={
            "generated": True,
            "source": None,
            "notes": [
                "This profile was generated from an author guide or target journal name.",
                "Rules not found in the guide are marked as unknown rather than guessed.",
            ],
        },
    )


def load_profile(path: str | Path) -> JournalProfile:
    """Load a local generated/custom JSON profile."""

    profile_path = Path(path)
    if not profile_path.exists():
        raise FileNotFoundError(f"Profile file not found: {path}")
    data = json.loads(profile_path.read_text(encoding="utf-8"))
    return _profile_from_dict(data)


def save_profile(profile: JournalProfile, path: str | Path) -> Path:
    """Write a generated profile to disk as stable, readable JSON."""

    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(profile_to_dict(profile), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return output


def profile_to_dict(profile: JournalProfile) -> dict[str, Any]:
    return {
        "name": profile.name,
        "file_requirements": profile.file_requirements,
        "manuscript_sections": profile.manuscript_sections,
        "required_declarations": profile.required_declarations,
        "abstract_max_words": profile.abstract_max_words,
        "keywords_min": profile.keywords_min,
        "keywords_max": profile.keywords_max,
        "highlights_required": profile.highlights_required,
        "highlights_min": profile.highlights_min,
        "highlights_max": profile.highlights_max,
        "highlights_max_chars": profile.highlights_max_chars,
        "graphical_abstract_required": profile.graphical_abstract_required,
        "graphical_abstract_min_width_px": profile.graphical_abstract_min_width_px,
        "graphical_abstract_min_height_px": profile.graphical_abstract_min_height_px,
        "graphical_abstract_formats": profile.graphical_abstract_formats,
        "figure_formats": profile.figure_formats,
        "max_individual_file_mb": profile.max_individual_file_mb,
        "template_required": profile.template_required,
        "reference_style": profile.reference_style,
        "raw": profile.raw,
    }


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "generated-profile"


def _profile_from_dict(data: dict[str, Any]) -> JournalProfile:
    file_requirements = data.get("file_requirements")
    if file_requirements is None:
        file_requirements = {
            role: "required" if required else "optional"
            for role, required in data.get("required_files", {}).items()
        }
    return JournalProfile(
        name=data.get("name", "Generated journal profile"),
        file_requirements=file_requirements or {},
        manuscript_sections=data.get("manuscript_sections", []),
        required_declarations=data.get("required_declarations", []),
        abstract_max_words=data.get("abstract_max_words"),
        keywords_min=data.get("keywords_min"),
        keywords_max=data.get("keywords_max"),
        highlights_required=bool(data.get("highlights_required", False)),
        highlights_min=data.get("highlights_min"),
        highlights_max=data.get("highlights_max"),
        highlights_max_chars=data.get("highlights_max_chars"),
        graphical_abstract_required=bool(
            data.get("graphical_abstract_required", False)
        ),
        graphical_abstract_min_width_px=data.get(
            "graphical_abstract_min_width_px"
        ),
        graphical_abstract_min_height_px=data.get(
            "graphical_abstract_min_height_px"
        ),
        graphical_abstract_formats=data.get("graphical_abstract_formats", []),
        figure_formats=data.get("figure_formats", []),
        max_individual_file_mb=data.get("max_individual_file_mb"),
        template_required=data.get("template_required"),
        reference_style=data.get("reference_style"),
        raw=data.get("raw", data),
    )


def read_guide_text(source: str | None) -> str:
    """Read an author guide from text, PDF, DOCX, HTML, or URL."""

    if not source:
        return ""

    if source.startswith(("http://", "https://")):
        req = urllib.request.Request(
            source,
            headers={"User-Agent": "journal-submission-preflight/0.1"},
        )
        with urllib.request.urlopen(req, timeout=30) as response:
            return response.read().decode("utf-8", errors="ignore")

    path = Path(source)
    if not path.exists():
        raise FileNotFoundError(source)

    suffix = path.suffix.lower()
    if suffix in {".txt", ".md", ".html", ".htm"}:
        return path.read_text(encoding="utf-8", errors="ignore")
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("pypdf is required to read PDF guides") from exc
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if suffix == ".docx":
        try:
            from docx import Document
        except ImportError as exc:
            raise RuntimeError("python-docx is required to read DOCX guides") from exc
        doc = Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs)

    return path.read_text(encoding="utf-8", errors="ignore")


def refine_profile_from_guide(
    profile: JournalProfile,
    guide_text: str,
    source: str | None = None,
) -> JournalProfile:
    """Extract explicit requirements from guide text and merge them."""

    if not guide_text:
        return profile

    text = re.sub(r"\s+", " ", guide_text)
    lower = text.lower()
    updates: dict[str, Any] = {}
    file_requirements = dict(profile.file_requirements)

    abstract_match = re.search(
        r"abstract[^.]{0,200}?(?:not exceed|no more than|maximum of|max(?:imum)?|limit(?:ed)? to)\s+(\d+)\s+words",
        lower,
    )
    if abstract_match:
        updates["abstract_max_words"] = int(abstract_match.group(1))

    keyword_match = re.search(
        r"(?:keywords?|key words?)[^.]{0,140}?(\d+)\s*(?:-|to|–)\s*(\d+)",
        lower,
    )
    if keyword_match:
        updates["keywords_min"] = int(keyword_match.group(1))
        updates["keywords_max"] = int(keyword_match.group(2))

    highlights_level = _requirement_for(lower, ["highlights", "highlight"])
    if highlights_level != "unknown":
        file_requirements["highlights"] = highlights_level
        updates["highlights_required"] = highlights_level == "required"
    if "highlight" in lower:
        count_match = re.search(
            r"(\d+)\s*(?:-|to|–)\s*(\d+)\s+highlights?", lower
        )
        if count_match:
            updates["highlights_min"] = int(count_match.group(1))
            updates["highlights_max"] = int(count_match.group(2))
        char_match = re.search(r"(\d+)\s+characters?", lower)
        if char_match and "highlight" in lower[
            max(0, char_match.start() - 140) : char_match.end() + 140
        ]:
            updates["highlights_max_chars"] = int(char_match.group(1))

    graph_level = _requirement_for(
        lower, ["graphical abstract", "graphic abstract"]
    )
    if graph_level != "unknown":
        file_requirements["graphical_abstract"] = graph_level
        updates["graphical_abstract_required"] = graph_level == "required"

    graph_match = re.search(
        r"graphical abstract[^.]{0,320}?(\d{3,5})\s*(?:x|×|by)\s*(\d{3,5})",
        lower,
    )
    if graph_match:
        updates["graphical_abstract_min_width_px"] = int(graph_match.group(1))
        updates["graphical_abstract_min_height_px"] = int(graph_match.group(2))

    cover_level = _requirement_for(lower, ["cover letter"])
    if cover_level != "unknown":
        file_requirements["cover_letter"] = cover_level

    supplementary_level = _requirement_for(
        lower, ["supplementary material", "supplemental material", "supporting information"]
    )
    if supplementary_level != "unknown":
        file_requirements["supplementary"] = supplementary_level

    biography_level = _requirement_for(lower, ["biography", "biographies", "vitae"])
    if biography_level != "unknown":
        file_requirements["biography"] = biography_level

    photo_level = _requirement_for(
        lower, ["passport-type photograph", "author photo", "photograph"]
    )
    if photo_level != "unknown":
        file_requirements["author_photo"] = photo_level

    figure_formats = _extract_formats_near(lower, ["figure", "artwork", "image"])
    if figure_formats:
        updates["figure_formats"] = figure_formats

    graphical_formats = _extract_formats_near(lower, ["graphical abstract"])
    if graphical_formats:
        updates["graphical_abstract_formats"] = graphical_formats

    max_file_match = re.search(
        r"(?:file size|individual file)[^.]{0,120}?(\d+(?:\.\d+)?)\s*(mb|mbyte|megabyte|gb|gbyte|gigabyte)",
        lower,
    )
    if max_file_match:
        value = float(max_file_match.group(1))
        unit = max_file_match.group(2)
        updates["max_individual_file_mb"] = value * 1024 if unit.startswith("g") else value

    if "template is mandatory" in lower or "template must be used" in lower:
        updates["template_required"] = True
    elif "template is not mandatory" in lower:
        updates["template_required"] = False

    if "numbered" in lower and "square bracket" in lower:
        updates["reference_style"] = "numbered_square_brackets"
    elif "any style" in lower and "consistent" in lower:
        updates["reference_style"] = "consistent_any_style"

    raw = dict(profile.raw)
    raw.update(
        {
            "source": source,
            "extraction_status": "guide_parsed",
        }
    )
    updated = replace(
        profile,
        **updates,
        file_requirements=file_requirements,
        raw=raw,
    )
    return updated


def _requirement_for(text: str, phrases: list[str]) -> RequirementLevel:
    required_markers = (
        "required",
        "mandatory",
        "must be submitted",
        "must submit",
        "should be submitted",
        "please submit",
        "submit a",
        "provide a",
        "include a",
    )
    optional_markers = (
        "optional",
        "not mandatory",
        "not required",
        "encouraged",
        "may submit",
        "can submit",
        "if applicable",
    )

    for phrase in phrases:
        for match in re.finditer(re.escape(phrase), text):
            window = text[max(0, match.start() - 180) : match.end() + 180]
            if any(marker in window for marker in optional_markers):
                return "optional"
            if any(marker in window for marker in required_markers):
                return "required"
    return "unknown"


def _extract_formats_near(text: str, anchors: list[str]) -> list[str]:
    formats = {
        "tif": ("tif", "tiff"),
        "tiff": ("tiff",),
        "eps": ("eps",),
        "pdf": ("pdf",),
        "jpg": ("jpg", "jpeg"),
        "jpeg": ("jpeg",),
        "png": ("png",),
        "doc": ("doc", "docx", "word"),
        "docx": ("docx",),
        "ppt": ("ppt", "pptx", "powerpoint"),
        "pptx": ("pptx",),
    }
    found: set[str] = set()
    for anchor in anchors:
        for match in re.finditer(re.escape(anchor), text):
            window = text[max(0, match.start() - 220) : match.end() + 220]
            for canonical, aliases in formats.items():
                if any(re.search(rf"\b{re.escape(alias)}\b", window) for alias in aliases):
                    found.add(canonical)
    return sorted(found)
