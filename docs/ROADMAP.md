# Roadmap

## MVP: implemented

- Scan a submission package folder.
- Classify likely manuscript, highlights, graphical abstract, figure, cover
  letter, supplementary, and other files.
- Discover likely official author guides from a target journal name.
- Generate local JSON profiles from author guides.
- Load existing generated/custom local profiles.
- Distinguish required, optional, forbidden, and unknown submission file roles.
- Read simple author guides from TXT, PDF, DOCX, HTML, or URL.
- Heuristically extract common requirements from author guide text.
- Check DOCX manuscript structure:
  - title;
  - authors;
  - abstract;
  - keywords;
  - main text;
  - figures;
  - tables;
  - references;
  - declaration sections.
- Check abstract word count and keyword count.
- Check highlights count and character limit.
- Check figure and table numbering continuity.
- Check that figure and table captions are cited in the manuscript.
- Check that in-text figure and table references have matching captions.
- Check reference list presence, in-text citation range, and DOI-like strings.
- Inspect artwork file format, file size, pixel size, and DPI metadata.
- Generate a Markdown report.

## Near-term improvements

- Add a profile schema validator.
- Add duplicate figure detection, for example both `fig1.jpg` and
  `Figure_1.tif` in the same submission package.
- Add an explicit `--strict` mode for journal office-style checks and a
  default lenient mode for author-side preflight checks.
- Add optional DOI metadata verification through Crossref.
- Add support for LaTeX manuscripts.
- Add detection of tracked changes and comments in DOCX manuscripts.
- Add figure type classification:
  - line art;
  - halftone;
  - combination artwork;
  - graphical abstract.
- Improve author-guide discovery across publishers without adding fixed
  journal-specific rule presets.
- Add confidence scores and extracted evidence snippets to generated profiles.
- Add HTML report output.

## Deliberate non-goals

- The tool should not rewrite, polish, or edit manuscripts.
- The tool should not judge scientific novelty or correctness.
- The tool should not flag tiny stylistic preferences as problems.
- The tool should not upload or transmit private manuscripts unless the user
  explicitly enables an online check such as DOI verification.
