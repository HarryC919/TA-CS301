# AGENTS.md — COMPSCI 301 working rules

Course-materials repository for Duke Kunshan University. Student-facing content
must be in English. Preserve existing user edits and unrelated content.

## Scope and safety

- `README.md` describes repository contents and course materials only. Keep editing,
  verification, and publishing instructions here; update each document when its scope changes.
- Publish only `site/`. Never commit `application/` (private records) or `.tmp/`,
  copy private files into `site/`, or publish the repository root. Leave `.tmp/ta_ps` alone.
- Introduction contact information is approved; ask before adding other personal data.
- Commit and push only when explicitly authorized, after rebuilding and verification.

## Local workflow

For weekly content preparation through an authorized commit, use
[prepare-recitation](.agents/skills/prepare-recitation/SKILL.md).

## Sources of truth

Never hand-edit generated HTML or notebooks. Paths below are relative to the root;
site builders live in `tools/site_src/`.

- **Introduction:** edit `site/intro.html` and keep `material/week1/Intro.md` in sync.
  The builder updates its navigation only.
- **Recitation 0:** edit `tools/site_src/recitation0-content.html`. Keep uv-managed
  project environments, project-local kernels (`--sys-prefix`), IDE-first notebook
  usage, and a separate optional JupyterLab section. Documentation checks do not
  establish successful installation on student machines.
- **Recitation 1:** edit `tools/site_src/recitation1-notes.html` for concepts,
  `tools/site_src/problems.py` for statements/examples/hints/signatures, and
  `material/week1/solutions/pN/` for solutions and stubs. These generate
  `site/recitation1.html`; preserve the combined Notes/Exercises anchors and drafts.
- **Recitation 2:** edit `tools/site_src/recitation2-content.html` for shared notes,
  prompts, hints, and explanations; merge code/contracts live in `material/week2/solutions/`,
  notebook checks in `material/week2/checks/`. `build_recitation2.py` generates the
  page and Python/Java notebooks; it reuses existing tabs and markdown conversion.
- **Recitation 3:** edit `tools/site_src/recitation3-content.html` for shared notes,
  prompts, hints, and explanations (`data-web-only` elements stay out of notebooks).
  LCS and Huffman code/contracts live in `material/week3/solutions/{lcs,huffman}/`,
  notebook checks in `material/week3/checks/`. `build_recitation3.py` generates the
  page and Python/Java notebooks. The Huffman section is optional Extra Content.
- **Recitation 4:** edit `tools/site_src/recitation4-content.html` for shared notes,
  prompts, hints, explanations, and the inline SVG graph figures (`figure.graph-figure`
  with `data-web-only`; prose must list the same edges because notebooks omit figures).
  Cheapest-route and Floyd–Warshall code/contracts live in
  `material/week4/solutions/{stops,floyd}/`, notebook checks in `material/week4/checks/`.
  `build_recitation4.py` generates the page and Python/Java notebooks. The Floyd–Warshall
  section is optional Extra Content.
- **Recitation 5:** edit `tools/site_src/recitation5-content.html` for shared notes,
  prompts, hints, explanations, and the inline SVG Red-Black Tree figure (`data-web-only`;
  prose must describe the same tree in text). Write relational algebra subscripts as
  `σ<sub>…</sub>` (also π, ρ, ⋈): the builder turns them into `σ[…]` in notebooks.
  Hash-table code/contracts live in `material/week5/solutions/hashtable/` (a class,
  `HashTable`, in every language; reference code must not use library hash structures),
  notebook checks in `material/week5/checks/`. `build_recitation5.py` generates the page
  and Python/Java notebooks. The Red-Black Tree section is optional Extra Content.
- **Notebooks (Recitation 1):** `tools/site_src/build_notebooks.py` generates the Python/Java files
  under `site/notebooks/` from the same notes, problems, and stubs. Edit notebook-only
  prose and self-check cells in that script. Do not embed reference solutions or
  advertise downloads before the files exist. Notebooks are also distributed via Canvas.
- **Navigation:** edit `tools/site_src/site_layout.py`, then run `build_site.py`.
  Keep Home → Introduction → native details/summary Recitation 0–7 dropdown
  and the Home directory.
- **Recitation 6:** edit `tools/site_src/recitation6-content.html` for shared notes,
  prompts, hints, and explanations; `<!-- EDITOR:task -->` and `<!-- SOLUTION:task -->`
  markers place SQL starters and references. The practice database is
  `material/week6/sql/seed.sql` (its `[base]`/`[takes-schema]`/`[takes-data]` markers
  split it for Exercise 2); SQL starters, references, and `expected.json` (the single
  contract for page, notebooks, and harness) live in `material/week6/solutions/`;
  notebook helpers (`py.setup.py`, `java.setup.java`) in `material/week6/checks/`.
  Engine: SQLite (Python `sqlite3`; Java uses the pinned `SQLITE_JDBC` version in
  `build_recitation6.py` via IJava `%maven`; change it only after a live IJava test).
  SQL editors are single-panel `.tabs` groups with no language buttons; they never
  touch the stored language. `build_recitation6.py` generates the page and notebooks.
- **Recitation 7:** edit `tools/site_src/recitation7-content.html` for shared notes,
  prompts, hints, explanations, and the inline SVG E-R and precedence-graph figures
  (`figure.graph-figure` with `data-web-only`; prose must list the same diagram facts
  because notebooks omit figures). `<!-- EDITOR:task -->`, `<!-- SOLUTION:task -->`,
  `<!-- DEMO:lock -->`, and `<!-- DEMO:reader -->` markers place SQL starters, references,
  and the two ready-made two-connection demonstrations. The practice database is
  `material/week7/sql/seed.sql` (its `[account]` marker splits off the table both
  demonstrations build in a temporary file); SQL starters, references, `expected.json`,
  and `schedules.json` (paper schedules, lock schedules, expected outcomes, and the page
  strings that must quote them) live in `material/week7/solutions/`; notebook helpers
  (`py.setup.py`, `java.setup.java`) and the demonstration cells (`py.lock-demo.py`,
  `java.lock-demo.java`, `py.reader-demo.py`, `java.reader-demo.java`) in
  `material/week7/checks/`. `build_recitation7.py` generates the page and notebooks
  and pins `SQLITE_JDBC` for IJava `%maven` exactly as Recitation 6 does.
  `docs/planning/` is not course content.

Notebook Markdown fences must declare a language (`text` if unspecified,
`pseudocode` for pseudocode). Written-answer placeholders must be Markdown cells.

## Site behavior

- Plain static HTML/CSS/JS; no frameworks, CDN, external fonts, or publish-time build.
  Use relative internal links (support `file://` and GitHub Pages subpaths);
  external HTTP(S)/mailto links are allowed, `javascript:` links are not.
- Every page needs `lang="en"`, a title, `assets/style.css`, shared header/footer,
  `<main>`, and exactly one active navigation link. Reuse the design system:
  shared styles in `style.css`, notes-only styles in `notes.css`; resolve QA warnings.
- Drafts stay temporary: never persist or transmit code. Only the language choice
  (`localStorage["cs301-week1-lang"]`) and the header theme switch
  (`localStorage["cs301-theme"]`: `light` or `dark`; absent means follow the system)
  may use storage. Load/pageshow restores templates; reset
  restores the current template; copy reads the current starter textarea.
- Default to Java; synchronize language across all code tab groups (12 in Recitation 1,
  two each in Recitations 2 and 5, four each in Recitations 3 and 4; Recitation 6's 15 and
  Recitation 7's four SQL editors have no language tabs). Without JavaScript, reveal all panels. Keep highlighting/copy functional on pages without exercise tabs.
- Setup blocks use `.code-block[data-language]`, an explicit shell/notebook language
  label, and a copy button. Preserve literal command comments; escape all source text
  before adding highlight spans. Highlighting is lexical, not syntax validation.
- Keep all brand icons/logos local. The AI-tools section has visually equal
  “US models” and “Chinese models” groups with eight official colored SVG marks;
  do not add rankings, comparisons, or qualitative claims.
- Re-derive sorting trace states and check pseudocode before changing them.
  Keep `#comparison` complexity columns at `white-space: nowrap`.

## Solutions and harnesses

- Keep six languages: `c`, `cpp`, `cs`, `java`, `py`, `js`. Signatures must match
  the relevant builder/content signatures (`problems.py` for Recitation 1),
  `CONTRACTS.md`, solutions, stubs, and harnesses exactly.
- Code changes must keep solutions and stubs aligned. Use beginner-readable code,
  short complexity headers, and algorithm-step comments. No library sorts in solutions;
  harnesses may use them as oracles. Honor all contract edge cases, performance limits,
  duplicates, allowed empty inputs, and input-not-mutated checks.
- Stubs: C/C++ TODO plus placeholder return; C# `NotImplementedException`;
  Java `UnsupportedOperationException`; Python `pass`; JS empty body plus `module.exports`.
- Keep `csproj/Solution.cs` byte-identical to `cs.solution.cs`. Each `pN/` retains
  exactly 20 source files. `tools/verify_all.sh` contains individual harness commands
  and cleans binaries, Java copies/classes, .NET build directories, and Python caches;
  clean these artifacts after manual runs too.

## Verification

Run checks appropriate to the changed files; report exact commands and results.
Never claim an unrun check passed. Repository-doc edits alone need no site rebuild.

- Generated content/navigation: `python3 tools/site_src/build_site.py` rebuilds all
  pages and notebooks. For Recitation 1 only, use `build_exercises.py`; for notebooks
  only, use `build_notebooks.py` for Recitation 1; `build_recitation2.py`,
  `build_recitation3.py`, `build_recitation4.py`, `build_recitation5.py`, `build_recitation6.py`, and `build_recitation7.py` rebuild those recitations and their
  notebooks (all under `tools/site_src/`).
- Site changes: `python3 tools/site_src/check_site.py --strict-links`
  → `OK: 0 errors, 0 warning(s)`.
- Editor changes: `node tools/site_src/test_code_ui.cjs`
  → `ALL CODE UI CHECKS PASSED`.
- Solutions/stubs/harnesses: `bash tools/verify_all.sh`
  → `ALL 36 HARNESSES PASSED` for Recitation 1. For Recitation 2, run
  `bash tools/verify_week2.sh` → `ALL 6 WEEK 2 HARNESSES PASSED`. For Recitation 3,
  run `bash tools/verify_week3.sh` → `ALL 12 WEEK 3 HARNESSES PASSED`. For Recitation 4,
  run `bash tools/verify_week4.sh` → `ALL 12 WEEK 4 HARNESSES PASSED`. For Recitation 5,
  run `bash tools/verify_week5.sh` → `ALL 6 WEEK 5 HARNESSES PASSED`. For Recitation 6,
  run `bash tools/verify_week6.sh` → `ALL WEEK 6 SQL CHECKS PASSED` (references pass,
  starters and known wrong answers fail, in SQLite). For Recitation 7, run
  `bash tools/verify_week7.sh` → `ALL WEEK 7 CHECKS PASSED` (the same, with the
  schedules re-derived from `schedules.json`, the lock claims of Exercise 3 and optional
  practice 7 replayed by a small lock engine, and the page's stated results checked).
- Notebook inputs (problems, stubs, notes, notebook prose):
  `bash tools/verify_notebooks.sh` → `ALL NOTEBOOK CHECKS PASSED`. Its Recitation 6 and 7
  steps compile the Java cells with javac against the pinned SQLite JDBC jar (downloaded to
  `.tmp/week6-jars/` and checked by SHA-1); run
  `cd tools/site_src && ../../.venv/bin/python verify_recitation6.py --live` (or
  `verify_recitation7.py --live`) to also execute both notebooks in the real Python and
  IJava kernels.
- Visually inspect changed pages in headless Chrome, including mobile; recapture after
  layout changes. Use `--user-data-dir=<tmp dir>` and `--disable-gpu-sandbox`.
  Store screenshots only in `.tmp/`; helpers: `shot_page.py` and `page_offsets.py`.
- Keep `site/` free of scratch/build artifacts: currently 10 HTML pages, fourteen generated
  notebooks (Python/Java for Recitations 1–7), and 22 assets (two CSS, one JS, favicon,
  eight logos, ten icons).

## Publishing

`https://harryc919.github.io/TA-CS301/` is deployed by `.github/workflows/pages.yml`
from `site/` on pushes to `main` or manual dispatch. Pages Source must be **GitHub
Actions**. The workflow does not generate files: rebuild and verify before publishing.
Check `git status` before publishing or changing repository visibility; never use
**Deploy from a branch** to expose the workspace root.
