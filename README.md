# Journal Submission Preflight

[中文说明](README.zh-CN.md)

`journal-submission-preflight` is a lightweight checker for academic manuscript
submission packages. Given a target journal name or an author guide, it attempts
to discover the journal's official author instructions, extracts explicit
submission rules into a local JSON profile, and checks a manuscript package
against that generated profile.

The tool is intentionally conservative:

- It checks compliance; it does not modify user files.
- It reports clear problems and avoids nitpicking stylistic preferences.
- It marks uncertain requirements as `unknown` instead of inventing rules.
- It treats generated profiles as local artifacts that can be inspected, edited,
  and reused.

## Workflow

```text
target journal or author guide
        |
        v
discover/read official author instructions
        |
        v
extract explicit requirements
        |
        v
write a local generated profile JSON
        |
        v
scan manuscript package and generate a report
```

There is no built-in database of fixed journal rules. If a target journal has
special requirements, the tool should learn them from the author guide and save
them locally.

## Scope

The current version focuses on common pre-submission checks:

- required, optional, forbidden, or unknown submission file roles;
- abstract word count;
- keyword count;
- highlights count and character limit when required or supplied;
- graphical abstract format and pixel size when required or supplied;
- figure image format, DPI, pixel size, and file size;
- figure and table numbering continuity;
- in-text figure and table citation consistency;
- reference count and DOI syntax checks;
- required declarations such as competing interests, data availability, funding,
  and CRediT authorship contribution statement when configured;
- obvious typos and non-English punctuation in English manuscripts.

## Install

```bash
python -m pip install -e .
```

## Basic Usage

Check a submission package by target journal name:

```bash
paper-preflight check ^
  --package "D:\path\to\submission_package" ^
  --journal "Journal of the Mechanics and Physics of Solids" ^
  --out "D:\path\to\preflight_report.md"
```

The tool will attempt to find a likely official author guide online. If a guide
is found, a generated profile is written to:

```text
generated_profiles/<journal-name>.json
```

Some publisher sites block automated requests. In that case the generated
profile records the attempted URLs and errors, and you should provide a local
PDF, DOCX, HTML file, or accessible URL with `--guide`.

You can also provide the author guide directly:

```bash
paper-preflight check ^
  --package "D:\path\to\submission_package" ^
  --journal "Sensors and Actuators A: Physical" ^
  --guide "D:\path\to\guide_for_authors.pdf" ^
  --out report.md
```

To reuse a generated or manually edited profile:

```bash
paper-preflight check ^
  --package "D:\path\to\submission_package" ^
  --profile "generated_profiles/journal-of-the-mechanics-and-physics-of-solids.json" ^
  --out report.md
```

## Generated Profile Semantics

Each file role in a generated profile is marked as one of:

- `required`: missing files are reported as failures;
- `optional`: missing files are reported as informational only;
- `forbidden`: detected files are reported as failures;
- `unknown`: the author guide did not clearly specify the requirement, so the
  tool reports what it found without treating missing files as errors.

Example generated profile fragment:

```json
{
  "name": "Example journal",
  "file_requirements": {
    "manuscript": "required",
    "figures": "unknown",
    "highlights": "required",
    "graphical_abstract": "optional",
    "supplementary": "unknown",
    "cover_letter": "required"
  }
}
```

## Example Package Layout

```text
submission_package/
  manuscript.docx
  highlights.docx              # if required by the generated profile
  graphical_abstract.tif       # if required or supplied
  supplementary_material.docx
  figures/
    Figure_1.tif
    Figure_2.tif
    Figure_3.tif
```

## Report Format

The output Markdown report contains:

1. a submission file checklist;
2. a manuscript structure checklist;
3. detailed checks for abstract, keywords, figures, tables, references, and
   declarations;
4. image diagnostics;
5. obvious typo and punctuation findings.

Each check is marked as `[PASS]`, `[FAIL]`, `[WARN]`, or `[INFO]`.

## Design Principles

This project is not a writing assistant and does not revise papers. It acts like
a pre-submission checklist. If a problem is clear, it reports the problem and
where it was found. If a requirement cannot be determined from the journal guide,
it avoids guessing.

## Current Limitations

- Author guide discovery and parsing are heuristic. For important submissions,
  inspect the generated JSON profile before relying on it.
- DOCX checking is supported first; LaTeX support is planned.
- DOI metadata verification is planned but not enabled yet.
- The tool does not judge scientific content, novelty, or argument quality.

See [docs/ROADMAP.md](docs/ROADMAP.md) for planned improvements.
