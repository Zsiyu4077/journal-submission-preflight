from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path

from .models import CheckItem, FigureInfo, JournalProfile, PackageScan


def render_markdown_report(
    *,
    profile: JournalProfile,
    scan: PackageScan,
    checks: list[CheckItem],
    figure_diagnostics: list[FigureInfo],
    guide_source: str | None,
) -> str:
    counts = Counter(item.status for item in checks)
    lines: list[str] = []
    lines.append("# Journal Submission Preflight Report")
    lines.append("")
    lines.append(f"- Generated: {datetime.now().isoformat(timespec='seconds')}")
    lines.append(f"- Package: `{scan.root}`")
    lines.append(f"- Active profile: `{profile.name}`")
    if guide_source:
        lines.append(f"- Author guide: `{guide_source}`")
    lines.append(
        f"- Summary: {counts.get('pass', 0)} pass, {counts.get('fail', 0)} fail, "
        f"{counts.get('warn', 0)} warn, {counts.get('info', 0)} info"
    )
    lines.append("")

    lines.append("## Submission File Checklist")
    lines.append("")
    _append_table(
        lines,
        [
            item
            for item in checks
            if item.check_id.startswith("package.required_file")
        ],
    )

    lines.append("## Manuscript Structure Checklist")
    lines.append("")
    _append_table(
        lines,
        [
            item
            for item in checks
            if item.check_id.startswith("manuscript.structure")
            or item.check_id.startswith("manuscript.declaration")
        ],
    )

    lines.append("## Detailed Checks")
    lines.append("")
    _append_table(
        lines,
        [
            item
            for item in checks
            if not item.check_id.startswith("package.required_file")
            and not item.check_id.startswith("manuscript.structure")
            and not item.check_id.startswith("manuscript.declaration")
        ],
    )

    if figure_diagnostics:
        lines.append("## Artwork Diagnostics")
        lines.append("")
        lines.append(
            "| File | Role | Format | Pixels | DPI | Size MB | Notes |"
        )
        lines.append("|---|---|---|---:|---:|---:|---|")
        for fig in figure_diagnostics:
            pixels = (
                f"{fig.width_px} x {fig.height_px}"
                if fig.width_px is not None and fig.height_px is not None
                else "n/a"
            )
            dpi = (
                f"{fig.dpi_x:.0f} x {(fig.dpi_y or fig.dpi_x):.0f}"
                if fig.dpi_x is not None
                else "n/a"
            )
            notes = fig.error or ""
            lines.append(
                f"| `{fig.path.name}` | {fig.role} | {fig.format_name or fig.extension} | "
                f"{pixels} | {dpi} | {fig.size_mb:.1f} | {notes} |"
            )
        lines.append("")

    lines.append("## Detected Files")
    lines.append("")
    lines.append("| File | Role | Extension | Size MB |")
    lines.append("|---|---|---:|---:|")
    for file_info in scan.files:
        rel = file_info.path.relative_to(scan.root)
        lines.append(
            f"| `{rel}` | {file_info.role} | {file_info.extension} | {file_info.size_mb:.1f} |"
        )
    lines.append("")

    return "\n".join(lines)


def write_report(path: str | Path, content: str) -> Path:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(content, encoding="utf-8")
    return output


def _append_table(lines: list[str], items: list[CheckItem]) -> None:
    if not items:
        lines.append("_No checks in this section._")
        lines.append("")
        return
    lines.append("| Status | Check | Message | Evidence |")
    lines.append("|---|---|---|---|")
    for item in items:
        lines.append(
            f"| {_status_label(item.status)} | {item.title} | "
            f"{_escape(item.message)} | {_escape(item.evidence or '')} |"
        )
    lines.append("")


def _status_label(status: str) -> str:
    return {
        "pass": "[PASS]",
        "fail": "[FAIL]",
        "warn": "[WARN]",
        "info": "[INFO]",
        "unknown": "[UNKNOWN]",
    }.get(status, status)


def _escape(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")
