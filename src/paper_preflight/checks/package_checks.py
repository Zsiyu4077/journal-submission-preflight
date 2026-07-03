from __future__ import annotations

import re
from pathlib import Path

from paper_preflight.models import CheckItem, JournalProfile, PackageScan


def check_required_files(
    scan: PackageScan,
    profile: JournalProfile,
    manuscript_path: Path | None = None,
) -> list[CheckItem]:
    items: list[CheckItem] = []

    role_present = {}
    for role in profile.file_requirements:
        if role == "figures":
            role_present[role] = bool(scan.by_role("figure"))
        else:
            role_present[role] = bool(scan.by_role(role))
    if manuscript_path:
        role_present["manuscript"] = True
    elif scan.first_by_role("manuscript"):
        role_present["manuscript"] = True

    for role, level in profile.file_requirements.items():
        present = role_present.get(role, False)
        label = role.replace("_", " ")
        title = f"Submission file: {label}"
        if level == "required" and not present:
            items.append(
                CheckItem(
                    f"package.required_file.{role}",
                    title,
                    "fail",
                    f"Missing required file role: {role}.",
                    severity="major",
                )
            )
        elif level == "forbidden" and present:
            matches = scan.by_role("figure") if role == "figures" else scan.by_role(role)
            evidence = ", ".join(f.name for f in matches[:5])
            items.append(
                CheckItem(
                    f"package.required_file.{role}",
                    title,
                    "fail",
                    f"Detected {label} file, but the active profile marks it as forbidden.",
                    severity="major",
                    evidence=evidence,
                )
            )
        elif present:
            matches = scan.by_role("figure") if role == "figures" else scan.by_role(role)
            evidence = ", ".join(f.name for f in matches[:5])
            items.append(
                CheckItem(
                    f"package.required_file.{role}",
                    title,
                    "pass",
                    f"Detected {label} file.",
                    evidence=evidence,
                )
            )
        elif level == "unknown":
            items.append(
                CheckItem(
                    f"package.required_file.{role}",
                    title,
                    "info",
                    f"No {label} file detected. The active profile does not specify whether this file is required.",
                )
            )
        else:
            items.append(
                CheckItem(
                    f"package.required_file.{role}",
                    title,
                    "info",
                    f"No {label} file detected; this role is optional in the active profile.",
                )
            )

    return items


def check_figure_files(scan: PackageScan, expected_figures: list[int]) -> list[CheckItem]:
    items: list[CheckItem] = []
    figure_files = scan.by_role("figure")
    detected_numbers: set[int] = set()

    for info in figure_files:
        matches = re.findall(r"(?:fig(?:ure)?[_\-\s]*)(\d+)", info.path.stem.lower())
        if matches:
            detected_numbers.add(int(matches[-1]))

    if not expected_figures:
        return [
            CheckItem(
                "package.figure_files.no_expected",
                "Separate figure files",
                "info",
                "No figure captions were detected in the manuscript, so separate figure file matching was skipped.",
            )
        ]

    missing = [num for num in expected_figures if num not in detected_numbers]
    if missing:
        items.append(
            CheckItem(
                "package.figure_files.matching",
                "Separate figure files match manuscript figures",
                "warn",
                "Some manuscript figures do not have matching separate files named like Figure_1.*.",
                severity="minor",
                evidence=", ".join(f"Figure {n}" for n in missing),
            )
        )
    else:
        items.append(
            CheckItem(
                "package.figure_files.matching",
                "Separate figure files match manuscript figures",
                "pass",
                "Detected separate figure files for all manuscript figure numbers.",
            )
        )

    return items
