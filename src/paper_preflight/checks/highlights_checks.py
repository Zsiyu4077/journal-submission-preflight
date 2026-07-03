from __future__ import annotations

import re
from pathlib import Path

from paper_preflight.models import CheckItem, JournalProfile


def check_highlights(path: str | Path | None, profile: JournalProfile) -> list[CheckItem]:
    items: list[CheckItem] = []
    required = (
        profile.highlights_required
        or profile.file_requirements.get("highlights") == "required"
    )
    if path is None:
        status = "fail" if required else "info"
        items.append(
            CheckItem(
                "highlights.exists",
                "Highlights file present",
                status,
                "No highlights file was detected.",
                severity="major" if status == "fail" else "info",
            )
        )
        return items

    lines = _read_lines(Path(path))
    clean = [_clean_bullet(line) for line in lines if _clean_bullet(line)]
    items.append(
        CheckItem(
            "highlights.exists",
            "Highlights file present",
            "pass",
            f"Detected highlights file with {len(clean)} non-empty items.",
            evidence=Path(path).name,
        )
    )

    if profile.highlights_min is not None and profile.highlights_max is not None:
        status = (
            "pass"
            if profile.highlights_min <= len(clean) <= profile.highlights_max
            else "fail"
        )
        items.append(
            CheckItem(
                "highlights.count",
                "Highlights count",
                status,
                f"Detected {len(clean)} highlights; configured range is {profile.highlights_min}-{profile.highlights_max}.",
                severity="major" if status == "fail" else "info",
            )
        )

    if profile.highlights_max_chars is not None:
        too_long = [
            (idx + 1, len(text), text)
            for idx, text in enumerate(clean)
            if len(text) > profile.highlights_max_chars
        ]
        if too_long:
            evidence = "; ".join(
                f"item {idx}: {length} chars" for idx, length, _ in too_long
            )
            items.append(
                CheckItem(
                    "highlights.character_limit",
                    "Highlights character limit",
                    "fail",
                    f"Some highlights exceed {profile.highlights_max_chars} characters.",
                    severity="major",
                    evidence=evidence,
                )
            )
        else:
            items.append(
                CheckItem(
                    "highlights.character_limit",
                    "Highlights character limit",
                    "pass",
                    f"All highlights are within {profile.highlights_max_chars} characters.",
                )
            )

    return items


def _read_lines(path: Path) -> list[str]:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        from docx import Document

        return [p.text.strip() for p in Document(str(path)).paragraphs if p.text.strip()]
    return path.read_text(encoding="utf-8", errors="ignore").splitlines()


def _clean_bullet(text: str) -> str:
    return re.sub(r"^[\s\-\*\u2022]+", "", text).strip()
