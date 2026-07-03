from __future__ import annotations

from pathlib import Path

from paper_preflight.models import CheckItem, FigureInfo, JournalProfile, PackageScan

COMMON_UPLOAD_PIXEL_LIMIT = 40_000_000


def inspect_artwork(path: Path, role: str) -> FigureInfo:
    ext = path.suffix.lower().lstrip(".")
    info = FigureInfo(
        path=path,
        role=role,
        extension=ext,
        size_bytes=path.stat().st_size,
    )
    if ext in {"pdf", "eps"}:
        info.format_name = ext.upper()
        return info

    try:
        from PIL import Image

        Image.MAX_IMAGE_PIXELS = None
        with Image.open(path) as image:
            info.format_name = image.format
            info.width_px, info.height_px = image.size
            info.mode = image.mode
            dpi = image.info.get("dpi")
            if dpi:
                info.dpi_x = float(dpi[0])
                info.dpi_y = float(dpi[1])
            info.compression = image.info.get("compression")
    except Exception as exc:  # pragma: no cover - diagnostic path
        info.error = str(exc)
    return info


def check_artwork(scan: PackageScan, profile: JournalProfile) -> tuple[list[CheckItem], list[FigureInfo]]:
    items: list[CheckItem] = []
    diagnostics: list[FigureInfo] = []
    artwork_files = [
        *scan.by_role("figure"),
        *scan.by_role("artwork"),
        *scan.by_role("graphical_abstract"),
    ]

    for file_info in artwork_files:
        fig = inspect_artwork(file_info.path, file_info.role)
        diagnostics.append(fig)
        items.extend(_check_one_artwork(fig, profile))

    if not artwork_files:
        items.append(
            CheckItem(
                "artwork.detected",
                "Artwork files detected",
                "warn",
                "No separate artwork files were detected in the package.",
                severity="major",
            )
        )
    return items, diagnostics


def _check_one_artwork(fig: FigureInfo, profile: JournalProfile) -> list[CheckItem]:
    items: list[CheckItem] = []
    title_name = fig.path.name
    allowed = (
        profile.graphical_abstract_formats
        if fig.role == "graphical_abstract"
        else profile.figure_formats
    )

    if not allowed:
        items.append(
            CheckItem(
                f"artwork.format.{title_name}",
                f"Artwork format: {title_name}",
                "info",
                f"Artwork format is .{fig.extension}. No allowed format list was extracted from the active profile.",
            )
        )
    elif fig.extension not in allowed:
        items.append(
            CheckItem(
                f"artwork.format.{title_name}",
                f"Artwork format: {title_name}",
                "fail",
                f"File extension .{fig.extension} is not in allowed formats: {', '.join(allowed)}.",
                severity="major",
            )
        )
    else:
        items.append(
            CheckItem(
                f"artwork.format.{title_name}",
                f"Artwork format: {title_name}",
                "pass",
                f"Artwork format .{fig.extension} is acceptable for role {fig.role}.",
            )
        )

    if profile.max_individual_file_mb and fig.size_mb > profile.max_individual_file_mb:
        items.append(
            CheckItem(
                f"artwork.size.{title_name}",
                f"Artwork file size: {title_name}",
                "fail",
                f"File size is {fig.size_mb:.1f} MB, above {profile.max_individual_file_mb:.1f} MB.",
                severity="major",
            )
        )
    else:
        items.append(
            CheckItem(
                f"artwork.size.{title_name}",
                f"Artwork file size: {title_name}",
                "pass",
                f"File size is {fig.size_mb:.1f} MB.",
            )
        )

    if fig.error:
        items.append(
            CheckItem(
                f"artwork.read.{title_name}",
                f"Artwork readable: {title_name}",
                "warn",
                f"Could not inspect image metadata: {fig.error}",
                severity="minor",
            )
        )
        return items

    if fig.width_px is not None and fig.height_px is not None:
        pixel_count = fig.width_px * fig.height_px
        if pixel_count > COMMON_UPLOAD_PIXEL_LIMIT:
            items.append(
                CheckItem(
                    f"artwork.pixel_count.{title_name}",
                    f"Artwork pixel count: {title_name}",
                    "warn",
                    f"Image contains {pixel_count:,} pixels. Some submission systems have trouble converting images above 40 megapixels.",
                    severity="minor",
                )
            )

    if fig.role == "graphical_abstract":
        min_w = profile.graphical_abstract_min_width_px
        min_h = profile.graphical_abstract_min_height_px
        if fig.width_px is not None and min_w and min_h:
            orientation_ok = (fig.width_px >= min_w and fig.height_px >= min_h) or (
                fig.width_px >= min_h and fig.height_px >= min_w
            )
            if orientation_ok:
                items.append(
                    CheckItem(
                        f"artwork.graphical_abstract.pixels.{title_name}",
                        "Graphical abstract pixel size",
                        "pass",
                        f"Graphical abstract is {fig.width_px} x {fig.height_px} px.",
                    )
                )
            else:
                items.append(
                    CheckItem(
                        f"artwork.graphical_abstract.pixels.{title_name}",
                        "Graphical abstract pixel size",
                        "fail",
                        f"Graphical abstract is {fig.width_px} x {fig.height_px} px, below the configured minimum.",
                        severity="major",
                    )
                )

    if fig.extension not in {"pdf", "eps"} and fig.dpi_x is None:
        items.append(
            CheckItem(
                f"artwork.dpi.{title_name}",
                f"Artwork DPI metadata: {title_name}",
                "warn",
                "No DPI metadata was found. Inspect visual clarity manually or export with explicit DPI.",
                severity="minor",
            )
        )
    elif fig.dpi_x is not None:
        status = "pass" if min(fig.dpi_x, fig.dpi_y or fig.dpi_x) >= 300 else "warn"
        items.append(
            CheckItem(
                f"artwork.dpi.{title_name}",
                f"Artwork DPI metadata: {title_name}",
                status,
                f"DPI metadata is {fig.dpi_x:.0f} x {(fig.dpi_y or fig.dpi_x):.0f}.",
                severity="minor" if status == "warn" else "info",
            )
        )

    return items
