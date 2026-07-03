from __future__ import annotations

import argparse
from pathlib import Path

from .checks.docx_checks import ManuscriptFacts, check_manuscript
from .checks.figure_checks import check_artwork
from .checks.highlights_checks import check_highlights
from .checks.package_checks import check_figure_files, check_required_files
from .guide_discovery import discover_author_guide
from .models import CheckItem
from .profiles import (
    load_profile,
    make_base_profile,
    read_guide_text,
    refine_profile_from_guide,
    save_profile,
    slugify,
)
from .report import render_markdown_report, write_report
from .scanner import choose_manuscript, scan_package


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "check":
        run_check(args)
    else:
        parser.print_help()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="paper-preflight",
        description="Check academic manuscript submission packages.",
    )
    sub = parser.add_subparsers(dest="command")
    check = sub.add_parser("check", help="Run submission package checks.")
    check.add_argument("--package", required=True, help="Submission package folder.")
    check.add_argument(
        "--journal",
        default=None,
        help="Target journal name. The tool will try to discover its author guide and generate a local profile.",
    )
    check.add_argument(
        "--profile",
        default=None,
        help="Optional path to an existing generated/custom JSON profile.",
    )
    check.add_argument(
        "--guide",
        default=None,
        help="Optional author guide path or URL. TXT, PDF, DOCX and HTML are supported.",
    )
    check.add_argument(
        "--manuscript",
        default=None,
        help="Optional explicit manuscript DOCX path.",
    )
    check.add_argument(
        "--profile-out",
        default=None,
        help="Where to save the generated local profile JSON. Defaults to generated_profiles/<journal>.json.",
    )
    check.add_argument(
        "--no-save-profile",
        action="store_true",
        help="Do not write the generated profile JSON to disk.",
    )
    check.add_argument(
        "--out",
        default="preflight_report.md",
        help="Markdown report output path.",
    )
    return parser


def run_check(args: argparse.Namespace) -> None:
    profile, guide_source, generated_profile_path = _prepare_profile(args)

    scan = scan_package(args.package)
    manuscript = choose_manuscript(scan, args.manuscript)
    checks: list[CheckItem] = []
    figure_diagnostics = []
    manuscript_facts: ManuscriptFacts | None = None

    checks.extend(
        check_required_files(
            scan,
            profile,
            manuscript.path if manuscript else None,
        )
    )

    if manuscript is None:
        checks.append(
            CheckItem(
                "manuscript.exists",
                "Manuscript file readable",
                "fail",
                "No manuscript DOCX file could be identified.",
                severity="blocking",
            )
        )
    elif manuscript.extension != "docx":
        checks.append(
            CheckItem(
                "manuscript.extension",
                "Manuscript file type",
                "warn",
                f"Manuscript is .{manuscript.extension}. DOCX structural checks only support .docx in this version.",
                severity="major",
                evidence=str(manuscript.path),
            )
        )
    else:
        manuscript_checks, manuscript_facts = check_manuscript(manuscript.path, profile)
        checks.extend(manuscript_checks)

    highlights = scan.first_by_role("highlights")
    checks.extend(check_highlights(highlights.path if highlights else None, profile))

    artwork_checks, figure_diagnostics = check_artwork(scan, profile)
    checks.extend(artwork_checks)

    if manuscript_facts:
        figure_numbers = [num for _, num, _ in manuscript_facts.figure_captions]
        checks.extend(check_figure_files(scan, figure_numbers))

    report = render_markdown_report(
        profile=profile,
        scan=scan,
        checks=checks,
        figure_diagnostics=figure_diagnostics,
        guide_source=guide_source,
    )
    output = write_report(args.out, report)
    counts = {status: sum(1 for item in checks if item.status == status) for status in ["pass", "fail", "warn", "info"]}
    if generated_profile_path:
        print(f"Generated profile written to: {generated_profile_path}")
    print(f"Report written to: {output}")
    print(
        f"Summary: {counts['pass']} pass, {counts['fail']} fail, "
        f"{counts['warn']} warn, {counts['info']} info"
    )


def _prepare_profile(args: argparse.Namespace):
    if args.profile:
        profile = load_profile(args.profile)
        guide_source = args.guide
        if args.guide:
            guide_text = read_guide_text(args.guide)
            profile = refine_profile_from_guide(profile, guide_text, source=args.guide)
        return profile, guide_source, None

    if not args.journal and not args.guide:
        raise SystemExit(
            "Provide --journal for automatic guide discovery, --guide for a local guide, "
            "or --profile for an existing generated JSON profile."
        )

    profile = make_base_profile(args.journal or "Generated journal profile")
    guide_text = ""
    guide_source = args.guide

    if args.guide:
        guide_text = read_guide_text(args.guide)
    elif args.journal:
        discovery = discover_author_guide(args.journal)
        guide_text = discovery.text
        guide_source = discovery.source
        profile.raw["discovery_attempted"] = discovery.attempted
        profile.raw["discovery_errors"] = discovery.errors
        if discovery.found:
            print(f"Discovered author guide: {discovery.source}")
        else:
            print("No reliable author guide was discovered automatically.")
            if discovery.errors:
                print(f"Discovery attempts: {len(discovery.attempted)}; last issue: {discovery.errors[-1]}")

    if guide_text:
        profile = refine_profile_from_guide(profile, guide_text, source=guide_source)
    else:
        profile.raw["source"] = guide_source
        profile.raw["extraction_status"] = "no_guide_text"

    generated_path = None
    if not args.no_save_profile:
        output = Path(args.profile_out) if args.profile_out else _default_profile_path(profile.name)
        generated_path = save_profile(profile, output)

    return profile, guide_source, generated_path


def _default_profile_path(journal_name: str) -> Path:
    return Path("generated_profiles") / f"{slugify(journal_name)}.json"
