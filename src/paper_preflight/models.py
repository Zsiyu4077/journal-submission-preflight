from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

Status = Literal["pass", "fail", "warn", "info", "unknown"]
Severity = Literal["blocking", "major", "minor", "info"]
RequirementLevel = Literal["required", "optional", "forbidden", "unknown"]


@dataclass(slots=True)
class CheckItem:
    """One reportable finding."""

    check_id: str
    title: str
    status: Status
    message: str
    severity: Severity = "minor"
    evidence: str | None = None


@dataclass(slots=True)
class FileInfo:
    """A file detected in the submission package."""

    path: Path
    role: str
    extension: str
    size_bytes: int

    @property
    def name(self) -> str:
        return self.path.name

    @property
    def size_mb(self) -> float:
        return self.size_bytes / (1024 * 1024)


@dataclass(slots=True)
class FigureInfo:
    """Image diagnostics for one artwork file."""

    path: Path
    role: str
    extension: str
    size_bytes: int
    width_px: int | None = None
    height_px: int | None = None
    dpi_x: float | None = None
    dpi_y: float | None = None
    mode: str | None = None
    format_name: str | None = None
    compression: str | None = None
    error: str | None = None

    @property
    def size_mb(self) -> float:
        return self.size_bytes / (1024 * 1024)


@dataclass(slots=True)
class JournalProfile:
    """Machine-readable journal requirements."""

    name: str
    file_requirements: dict[str, RequirementLevel] = field(default_factory=dict)
    manuscript_sections: list[str] = field(default_factory=list)
    required_declarations: list[str] = field(default_factory=list)
    abstract_max_words: int | None = None
    keywords_min: int | None = None
    keywords_max: int | None = None
    highlights_required: bool = False
    highlights_min: int | None = None
    highlights_max: int | None = None
    highlights_max_chars: int | None = None
    graphical_abstract_required: bool = False
    graphical_abstract_min_width_px: int | None = None
    graphical_abstract_min_height_px: int | None = None
    graphical_abstract_formats: list[str] = field(default_factory=list)
    figure_formats: list[str] = field(default_factory=list)
    max_individual_file_mb: float | None = None
    template_required: bool | None = None
    reference_style: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class PackageScan:
    """Detected package structure."""

    root: Path
    files: list[FileInfo]

    def by_role(self, role: str) -> list[FileInfo]:
        return [f for f in self.files if f.role == role]

    def first_by_role(self, role: str) -> FileInfo | None:
        matches = self.by_role(role)
        return matches[0] if matches else None
