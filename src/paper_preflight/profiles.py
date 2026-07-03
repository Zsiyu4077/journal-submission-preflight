from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import replace
from importlib import resources
from pathlib import Path

from .models import JournalProfile


def load_profile(name: str) -> JournalProfile:
    """Load a built-in profile by name."""

    normalized = name.strip().lower()
    if normalized in {"elsevier", "elsevier-general", "elsevier_general"}:
        filename = "elsevier-general.json"
    elif normalized in {
        "sensors-actuators-a",
        "sensors-and-actuators-a",
        "sna",
        "sna-a",
    }:
        filename = "sensors-actuators-a.json"
    elif normalized in {
        "jmps",
        "journal-of-the-mechanics-and-physics-of-solids",
        "journal mechanics physics solids",
        "journal of the mechanics and physics of solids",
    }:
        filename = "jmps.json"
    else:
        path = Path(name)
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            return _profile_from_dict(data)
        raise ValueError(f"Unknown journal profile: {name}")

    with resources.files("paper_preflight.profile_data").joinpath(filename).open(
        "r", encoding="utf-8"
    ) as handle:
        data = json.load(handle)
    return _profile_from_dict(data)


def _profile_from_dict(data: dict) -> JournalProfile:
    file_requirements = data.get("file_requirements")
    if file_requirements is None:
        # Backward-compatible support for the old required_files mapping.
        file_requirements = {
            role: "required" if required else "optional"
            for role, required in data.get("required_files", {}).items()
        }
    return JournalProfile(
        name=data.get("name", "Unnamed journal"),
        file_requirements=file_requirements,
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
        raw=data,
    )


def read_guide_text(source: str | None) -> str:
    """Read an author guide from text, PDF, DOCX, or URL."""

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


def refine_profile_from_guide(profile: JournalProfile, guide_text: str) -> JournalProfile:
    """Extract simple hard requirements from guide text and merge them."""

    if not guide_text:
        return profile

    text = re.sub(r"\s+", " ", guide_text)
    lower = text.lower()
    updates: dict = {}

    abstract_match = re.search(
        r"abstract[^.]{0,160}?(?:not exceed|no more than|maximum of|max(?:imum)?)\s+(\d+)\s+words",
        lower,
    )
    if abstract_match:
        updates["abstract_max_words"] = int(abstract_match.group(1))

    if "highlight" in lower:
        updates["highlights_required"] = profile.highlights_required or (
            "highlights are mandatory" in lower
            or "highlights are required" in lower
            or "highlights should be submitted" in lower
        )
        count_match = re.search(r"(\d+)\s*(?:-|to|–)\s*(\d+)\s+highlight", lower)
        if count_match:
            updates["highlights_min"] = int(count_match.group(1))
            updates["highlights_max"] = int(count_match.group(2))
        char_match = re.search(r"(\d+)\s+characters?", lower)
        if char_match and "highlight" in lower[max(0, char_match.start() - 120):char_match.end() + 120]:
            updates["highlights_max_chars"] = int(char_match.group(1))

    keyword_match = re.search(
        r"(?:keywords?|key words?)[^.]{0,120}?(\d+)\s*(?:-|to|–)\s*(\d+)",
        lower,
    )
    if keyword_match:
        updates["keywords_min"] = int(keyword_match.group(1))
        updates["keywords_max"] = int(keyword_match.group(2))

    graph_match = re.search(
        r"graphical abstract[^.]{0,300}?(\d{3,5})\s*(?:x|×|by)\s*(\d{3,5})",
        lower,
    )
    if graph_match:
        updates["graphical_abstract_min_width_px"] = int(graph_match.group(1))
        updates["graphical_abstract_min_height_px"] = int(graph_match.group(2))

    if "graphical abstract" in lower:
        graphical_required = (
            "graphical abstracts are mandatory" in lower
            or "graphical abstract is mandatory" in lower
            or "graphical abstracts are required" in lower
            or "graphical abstract is required" in lower
            or "graphical abstract must be submitted" in lower
            or "graphical abstracts must be submitted" in lower
            or "graphical abstract should be submitted" in lower
            or "graphical abstracts should be submitted" in lower
        )
        if graphical_required:
            updates["graphical_abstract_required"] = True

    if "template is mandatory" in lower or "template must be used" in lower:
        updates["template_required"] = True
    elif "template is not mandatory" in lower:
        updates["template_required"] = False

    if not updates:
        return profile
    updated = replace(profile, **updates)
    file_requirements = dict(updated.file_requirements)
    if updates.get("highlights_required"):
        file_requirements["highlights"] = "required"
    if updates.get("graphical_abstract_required"):
        file_requirements["graphical_abstract"] = "required"
    return replace(updated, file_requirements=file_requirements)
