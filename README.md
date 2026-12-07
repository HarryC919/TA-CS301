# COMPSCI 301 — TA Materials

Teaching materials for **COMPSCI 301: Algorithms & Databases** at Duke Kunshan
University. The optional recitation usually has 5–15 students, mostly Data Science
sophomores and juniors who know Python and Java. Student-facing content is in English.

## Repository contents

```text
TA-CS301/
├── site/                              static course website
│   ├── index.html                     home page and Recitation 0–7 directory
│   ├── intro.html                     TA, session, IDE, office-hour, and AI-policy information
│   ├── recitation0.html               environment and Python/Java kernel guide
│   ├── recitation1.html               sorting notes and six exercises, plus notebook downloads
│   ├── recitation2.html               asymptotic notation, divide and conquer, and core practice
│   ├── recitation3.html               dynamic programming, greedy algorithms, and Huffman extra
│   ├── recitation4.html               graph algorithms: search review, MSTs, shortest paths, Floyd–Warshall extra
│   ├── recitation5.html               hash tables and relational algebra, Red-Black Tree extra
│   ├── recitation6.html               relational algebra to SQL: DDL, DML, joins, grouping, subqueries, WITH, NULL
│   ├── recitation7.html               E-R models and transactions: diagram to tables, keys, commit/rollback, serializability, locks
│   ├── notebooks/                     generated Recitation 1–7 Python and Java notebooks
│   └── assets/                        local CSS, JavaScript, icons, and brand marks
├── material/
│   ├── week1/
│   │   ├── Intro.md                   source text for site/intro.html
│   │   └── solutions/
│   │       ├── CONTRACTS.md           function contracts and edge-case requirements
│   │       └── p1 … p6/               solutions, starter templates, and tests in six languages
│   ├── week2/                         approved layout, merge contracts, code, and self-checks
│   ├── week3/                         approved layout, LCS/Huffman contracts, code, and self-checks
│   ├── week4/                         approved layout, cheapest-route/Floyd–Warshall contracts, code, and self-checks
│   ├── week5/                         approved layout, hash-table contract, code, and self-checks
│   ├── week6/                         approved layout, SQLite seed, SQL starters/references/expected rows, notebook helpers
│   ├── week7/                         approved layout, SQLite seed, SQL starters/references/expected rows, schedules and lock plans, notebook helpers
│   ├── WeeklyContent.md               syllabus outline and optional non-exam enrichment
│   └── DesignPrincipal.md             recitation material design principles
├── tools/
│   ├── verify_all.sh                  runner for all 36 solution harnesses
│   ├── verify_week2.sh                runner for the six Recitation 2 merge harnesses
│   ├── verify_week3.sh                runner for the twelve Recitation 3 LCS/Huffman harnesses
│   ├── verify_week4.sh                runner for the twelve Recitation 4 cheapest-route/Floyd–Warshall harnesses
│   ├── verify_week5.sh                runner for the six Recitation 5 hash-table harnesses
│   ├── verify_week6.sh                checks the Recitation 6 SQL references and starters in SQLite
│   ├── verify_week7.sh                checks the Recitation 7 SQL references, starters, schedules, and lock claims
│   ├── verify_notebooks.sh            rebuilds the notebooks and re-runs their self-check cells
│   └── site_src/                      site sources, generators, and structural/browser QA helpers
├── docs/
│   ├── planning/                      course-material planning documents
│   └── superpowers/                   design and implementation records
├── .github/workflows/pages.yml        site deployment workflow
├── application/                       PRIVATE TA application documents; not course material
├── .tmp/                              ignored local screenshots, logs, and previews
├── AGENTS.md                          editing, verification, preview, and publishing instructions
└── CLAUDE.md                          loads AGENTS.md for Claude-style agents
```

## Recitation materials

Recitation materials are generally prepared as **Jupyter Notebooks** and distributed
through Canvas. Recitations 1–7 additionally ship generated Python and Java practice
notebooks in `site/notebooks/`, offered as downloads on their pages; the website
mirrors the same notes and exercises in the browser.

- **Recitation 0** covers uv-managed Python and project-local environments, notebook
  dependencies, Python and Java/IJava kernels, JDK setup, and an IDE-based notebook
  workflow, with a separate optional JupyterLab browser guide. Windows examples use
  PowerShell. Existing JDK 17 or newer installations are accepted; mise can optionally
  install Microsoft JDK 17, 21, or 25 as a global default.
- **Recitation 1** combines sorting concept notes with six practice problems in C,
  C++, C#, Java, Python, and JavaScript, plus Python and Java Jupyter notebooks.
- **Recitation 2** connects asymptotic notation with divide and conquer: three core
  exercises (written bounds, recursion-tree analysis, and a merge implementation),
  optional practice, six-language merge references, and Python/Java notebooks.
- **Recitation 3** reviews a common path for DP problems and when greedy is correct
  (coin change), with two core exercises: an EDD exchange-argument proof for
  `1 || Lmax` and LCS (recurrence, then a six-language implementation that returns the
  string). An optional Extra section introduces Huffman coding
  with pseudocode and a six-language build exercise. Python/Java notebooks included.
- **Recitation 4** covers graph algorithms: a one-table review of BFS, DFS, UCS, and
  IDDFS, then minimum spanning trees and single-source shortest paths. Three core
  exercises: Kruskal/Prim traces with true/false claims about MST edges, a Dijkstra
  trace that fails on a negative edge compared with Bellman-Ford, and a six-language
  "cheapest route with at most k stops" implementation (Bellman-Ford with limited
  rounds). Optional written practice, and an Extra section on Floyd–Warshall as a DP
  with a six-language build exercise. Python/Java notebooks included.
- **Recitation 5** pairs hash tables with relational algebra. It reviews hash
  functions (division, multiplication, universal hashing), open addressing with linear
  and quadratic probing and double hashing, deletion with tombstones, and perfect
  hashing, then the relational model and its operators. Two core exercises: relational
  algebra questions on a small course database (evaluate, write a "no CS course" query
  with set difference, diagnose a wrong query, and judge algebraic rewrites), and an
  open-addressing hash table, first traced by hand and then implemented in six languages
  from plain arrays. Optional written practice, and an Extra section on Red-Black Trees
  with a worked insertion example. Python/Java notebooks included.
- **Recitation 6** moves from relational algebra to SQL. It reviews the algebra
  operators with their SQL forms (and sets versus bags), then DDL and DML, the logical
  order of a query, inner and left joins, aggregates, NULL, subqueries, and `WITH`, on a small
  Student/Course/Takes database. Four core exercises, mostly SQL coding: relational
  algebra translations, `CREATE TABLE` with keys and constraints plus `UPDATE`/`DELETE`,
  a six-query ladder through `GROUP BY`/`HAVING`, `NOT EXISTS`, and `WITH`, and four buggy
  queries to diagnose. Optional practice covers `CASE`, a self-join, ties, and the
  `NOT IN`/NULL trap. SQL runs in SQLite inside the Python/Java notebooks; the page
  shows and copies SQL only.
- **Recitation 7** pairs the E-R model with transactions and concurrency control. It
  reviews how to read an E-R diagram in the lecture's notation (entity and relationship
  sets, complex attributes, mapping cardinalities, participation, keys, weak entity sets,
  and redundant attributes), what ACID means and how to test a schedule with a
  precedence graph, and how shared and exclusive locks with two-phase locking keep a
  schedule conflict-serializable. A small university database is presented as a diagram.
  Three core exercises (about 40 minutes): from the diagram to tables (read off the
  cardinalities, keys, and the weak entity set that the tables need, explain the
  redundant attributes, and write `CREATE TABLE` statements whose keys enforce "exactly
  one advisor" and "several phone numbers"); transactions in SQLite (`BEGIN`, `COMMIT`,
  and `ROLLBACK`, and a prediction of what a second connection sees while the first one
  holds the write lock); and schedules and locks on paper (trace two schedules with the
  precedence graph, rewrite one of them with two-phase locking, say why both phases are
  needed, and trace a deadlock). Optional practice goes further with E-R mapping, a
  third schedule, lock compatibility and a lock-upgrade deadlock, and previews the
  recovery lecture, which comes later in Week 7. SQL runs in SQLite inside the
  Python/Java notebooks; the page shows and copies SQL only.

### Notebooks

`site/notebooks/` holds generated Python and Java practice notebooks. Recitation 1 uses
`recitation1-python.ipynb` (Python (CS301) kernel) and `recitation1-java.ipynb`
(Java/IJava kernel). Both are downloadable from the Recitation 1 page and carry the
concept notes, the six problem briefs with hidden hints, the language's starter
template, and one runnable self-check cell per problem. Reference solutions are not
embedded — they stay on the website. The notebooks are generated from the same
sources as the page.

Recitation 2 uses `recitation2-python.ipynb` and `recitation2-java.ipynb`, with the
same notes and written prompts as its page, response cells, a merge starter, and
runnable self-checks. Reference answers stay on the website.

Recitation 3 uses `recitation3-python.ipynb` and `recitation3-java.ipynb`, with its
notes, written prompts and response cells, the LCS starter and self-check, and the
optional Huffman starter and self-check at the end.

Recitation 4 uses `recitation4-python.ipynb` and `recitation4-java.ipynb`, with its
notes, written prompts and response cells, the cheapest-route starter and self-check,
and the optional Floyd–Warshall starter and self-check at the end. Graph diagrams appear
on the page only; the notebooks give the same edge lists in text.

Recitation 5 uses `recitation5-python.ipynb` and `recitation5-java.ipynb`, with its
notes, written prompts and response cells (relational algebra written in plain-text
bracket notation, such as σ[dept = 'CS'](Course)), and the hash-table starter and
self-check. The Red-Black Tree section has a written trace question only.

Recitation 6 uses `recitation6-python.ipynb` (Python's built-in `sqlite3`) and
`recitation6-java.ipynb` (the SQLite JDBC driver, loaded by one `%maven` cell that
needs internet access the first time). Both build the practice database in memory, so
there is no database file to manage, and each task has a starter cell and a check cell
that compares the result with the expected rows.

Recitation 7 uses `recitation7-python.ipynb` and `recitation7-java.ipynb` (the same
SQLite drivers as Recitation 6). Each task has a starter cell and a check cell that
builds the practice database in memory and tries the statements against the expected
outcome. The two two-connection demonstrations are ready-made cells that build one
table in a temporary file and delete it afterwards. The E-R diagram appears on the page
only; the notebooks list the same facts in words.

A session typically spends about 15 minutes on concept review, 25–40 minutes on core
practice (the length varies by session; Recitations 3, 4, and 7 use about 40,
Recitations 5 and 6 about 45), 10–15 minutes on
discussing approaches, and the remaining time on questions. The recitation and exercises are optional and ungraded.
