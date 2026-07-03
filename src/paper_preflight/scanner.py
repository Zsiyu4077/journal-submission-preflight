from __future__ import annotations

from pathlib import Path

from .models import FileInfo, PackageScan

FIGURE_EXTENSIONS = {".tif", ".tiff", ".jpg", ".jpeg", ".png", ".eps", ".pdf"}
RASTER_EXTENSIONS = {".tif", ".tiff", ".jpg", ".jpeg", ".png"}
DOC_EXTENSIONS = {".doc", ".docx", ".rtf", ".tex", ".pdf"}


def scan_package(root: str | Path) -> PackageScan:
    """Scan a submission package folder and assign simple file roles."""

    root_path = Path(root).expanduser().resolve()
    if not root_path.exists():
        raise FileNotFoundError(root)
    if not root_path.is_dir():
        raise NotADirectoryError(root)

    files: list[FileInfo] = []
    for path in sorted(p for p in root_path.rglob("*") if p.is_file()):
        if any(part.startswith(".") for part in path.relative_to(root_path).parts):
            continue
        role = classify_file(path)
        files.append(
            FileInfo(
                path=path,
                role=role,
                extension=path.suffix.lower().lstrip("."),
                size_bytes=path.stat().st_size,
            )
        )

    return PackageScan(root=root_path, files=files)


def classify_file(path: Path) -> str:
    name = path.stem.lower().replace("-", "_").replace(" ", "_")
    ext = path.suffix.lower()

    if "highlight" in name:
        return "highlights"
    if "graphic" in name and "abstract" in name:
        return "graphical_abstract"
    if "graphical" in name and "abstract" in name:
        return "graphical_abstract"
    if "cover" in name and ("letter" in name or "leter" in name):
        return "cover_letter"
    if "biograph" in name or "vitae" in name:
        return "biography"
    if "photo" in name and ("author" in name or "passport" in name):
        return "author_photo"
    if "supplement" in name or name.startswith("si") or "supporting" in name:
        return "supplementary"
    if (name.startswith("figure") or name.startswith("fig_") or name.startswith("fig")) and ext in FIGURE_EXTENSIONS:
        return "figure"
    if ext in {".doc", ".docx", ".tex"}:
        return "manuscript_candidate"
    if ext in RASTER_EXTENSIONS:
        return "artwork"
    return "other"


def choose_manuscript(scan: PackageScan, explicit: str | Path | None = None) -> FileInfo | None:
    """Choose the most likely manuscript file."""

    if explicit:
        explicit_path = Path(explicit).expanduser().resolve()
        for item in scan.files:
            if item.path.resolve() == explicit_path:
                return item
        return FileInfo(
            path=explicit_path,
            role="manuscript",
            extension=explicit_path.suffix.lower().lstrip("."),
            size_bytes=explicit_path.stat().st_size,
        )

    candidates = scan.by_role("manuscript_candidate")
    if not candidates:
        return None

    def score(info: FileInfo) -> tuple[int, int]:
        name = info.path.stem.lower()
        value = 0
        if "manuscript" in name:
            value += 10
        if "main" in name:
            value += 6
        if "paper" in name:
            value += 4
        if "highlight" in name or "cover" in name or "supplement" in name:
            value -= 20
        return value, info.size_bytes

    chosen = max(candidates, key=score)
    chosen.role = "manuscript"
    return chosen
