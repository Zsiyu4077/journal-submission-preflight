# Journal Submission Preflight

[中文说明](README.zh-CN.md)

`journal-submission-preflight` is a lightweight checker for academic manuscript
submission packages. It inspects a manuscript folder against journal author
instructions and produces a report of missing files, missing manuscript
sections, figure problems, reference problems, and obvious surface-level errors.

The tool is intentionally conservative:

- It checks compliance; it does not modify user files.
- It reports clear problems and avoids nitpicking stylistic preferences.
- It marks uncertain requirements as warnings instead of inventing rules.
- It can use a built-in journal profile or extract simple rules from an author
  guide supplied as a text, PDF, DOCX, or URL.

## Scope

The first version focuses on common journal submission checks:

- manuscript package file checklist;
- abstract word count;
- keyword count;
- highlights count and character limit when required or supplied;
- graphical abstract format and pixel size when required or supplied;
- figure image format, DPI, pixel size, and file size;
- figure and table numbering continuity;
- in-text figure and table citation consistency;
- reference count and DOI syntax checks;
- required declarations such as competing interests, data availability, funding,
  and CRediT authorship contribution statement;
- obvious typos and non-English punctuation in English manuscripts.

## Install

```bash
python -m pip install -e .
```

## Basic Usage

```bash
paper-preflight check ^
  --package "D:\path\to\submission_package" ^
  --journal-profile sensors-actuators-a ^
  --out "D:\path\to\preflight_report.md"
```

You can also provide an author guide. The guide is used to refine the built-in
profile when simple requirements are detectable.

```bash
paper-preflight check ^
  --package "D:\path\to\submission_package" ^
  --guide "D:\path\to\guide_for_authors.pdf" ^
  --journal-profile elsevier-general ^
  --out report.md
```

## Journal-Specific File Requirements

Submission files are controlled by the active journal profile. A file role can
be marked as:

- `required`: missing files are reported as failures;
- `optional`: missing files are reported as informational only;
- `forbidden`: detected files are reported as failures;
- `unknown`: the tool reports whether the file was found but does not invent a
  requirement.

For example, a general Elsevier-style profile can leave `highlights` and
`graphical_abstract` as `unknown`, while a journal-specific profile such as
Sensors and Actuators A: Physical can mark both as `required`.

Custom profiles can be supplied as JSON:

```json
{
  "name": "Example journal",
  "file_requirements": {
    "manuscript": "required",
    "figures": "required",
    "highlights": "optional",
    "graphical_abstract": "unknown",
    "supplementary": "optional",
    "cover_letter": "required"
  }
}
```

## Example Package Layout

```text
submission_package/
  manuscript.docx
  highlights.docx              # if required by the target journal
  graphical_abstract.tif       # if required by the target journal
  supplementary_material.docx
  figures/
    Figure_1.tif
    Figure_2.tif
    Figure_3.tif
```

## Report Format

The output Markdown report contains:

1. a required file checklist;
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

- Author guide parsing is heuristic. For high-stakes submission checks, use a
  built-in profile or a custom JSON profile.
- DOCX checking is supported first; LaTeX support is planned.
- DOI metadata verification is planned but not enabled in the MVP.
- The tool does not judge scientific content, novelty, or argument quality.

See [docs/ROADMAP.md](docs/ROADMAP.md) for planned improvements.
