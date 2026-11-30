#!/usr/bin/env python3
"""Build Recitation 6 HTML and practice notebooks from shared prose and the SQL tasks.

Sources: recitation6-content.html (prose, prompts, hints, explanations),
material/week6/sql/seed.sql (the practice database), material/week6/solutions/
(<task>.stub.sql, <task>.solution.sql, expected.json), and material/week6/checks/
(the notebook setup helpers). `<!-- EDITOR:task -->` marks a starter editor and
`<!-- SOLUTION:task [label] -->` a reference query; both become notebook cells or
nothing, never notebook Markdown.
"""
from pathlib import Path
from copy import deepcopy
import json
import re

from build_exercises import BuildError, NOSCRIPT_STYLE, esc
from build_notebooks import (KERNELS, Node, code_cell, collapse, md_cell, parse_fragment,
                             render_block, render_inline, render_section, SITE_URL)
from build_recitation4 import math_scripts, restore_math, strip_web_only
from site_layout import jump_bar, page

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).with_name('recitation6-content.html')
WEEK = ROOT / 'material/week6'
SOL = WEEK / 'solutions'
CHECKS = WEEK / 'checks'
# Pinned SQLite JDBC driver for the Java notebook; change only after testing in IJava.
SQLITE_JDBC = 'org.xerial:sqlite-jdbc:3.53.4.0'
TITLE = 'From Relational Algebra to SQL'
SECTION_IDS = ['overview', 'ra-review', 'sql-review', 'database', 'exercises', 'exercise-1',
               'exercise-2', 'exercise-3', 'exercise-4', 'optional-practice', 'discussion', 'references']
EDITOR = re.compile(r'<!-- EDITOR:([a-z0-9-]+) -->')
SOLUTION = re.compile(r'<!-- SOLUTION:([a-z0-9-]+)(?: ([^>]*?))? -->')
COPY_BUTTON = ('<button class="copy-btn icon-btn" type="button" aria-label="Copy code" '
               'data-tooltip="Copy code" hidden><img src="assets/icons/file-copy-2-line.svg" alt=""></button>')
LABELS = {'e1-distinct': 'Exercise 1 · part 1', 'e1-except': 'Exercise 1 · part 2a', 'e1-notin': 'Exercise 1 · part 2b',
          'e2-ddl': 'Exercise 2 · CREATE TABLE', 'e2-dml': 'Exercise 2 · UPDATE and DELETE',
          'q1': 'Q1', 'q2': 'Q2', 'q3': 'Q3', 'q4': 'Q4', 'q5': 'Q5', 'q6': 'Q6',
          'd1': 'Bug 1', 'd2': 'Bug 2', 'd3': 'Bug 3', 'd4': 'Bug 4',
          'o1': 'Optional 1 · GPA', 'o2': 'Optional 2 · classmates', 'o3': 'Optional 3 · most popular',
          'o4': 'Optional 4 · NOT EXISTS', 'exit': 'Exit check'}

WRITTEN_RESPONSES = {
    'exercise-1': """### Your answer — Exercise 1

- **Names that appear twice without DISTINCT, and why:**
- **Why π needs DISTINCT in SQL:**
""",
    'exercise-2-predict': """### Your predictions — Exercise 2, part 2 (before running the check)

| Insertion | Accepted or rejected? | By which constraint? |
|---|---|---|
| (a) `(7, 'CS101', 'A')` | | |
| (b) `(1, 'CS101', 'B')` | | |
| (c) `(2, 'PH101', 'E')` | | |
| (d) `(2, 'PH101', NULL)` | | |
""",
    'exercise-2': """### Your answer — Exercise 2

- **Why (d) is accepted:**
- **A primary key on sid alone:**
- **An UPDATE without WHERE:**
""",
    'exercise-3': """### Your answer — Exercise 3

- **Q3: why the LEFT JOIN, and why COUNT of a Takes column:**
- **Q4: why the condition goes in HAVING, and why CS is left out:**
- **Q5: which form you used, and why it is a set difference:**
- **Q6: what the WITH clause names, and why Fay changes the average:**
""",
    'exercise-4': """### Your answer — Exercise 4

1. **Bug 1:**
2. **Bug 2:**
3. **Bug 3** (which students are wrong, and why):
4. **Bug 4:**
5. **Prediction** (rows returned by `grade <> 'A'`, and why):
""",
    'optional-practice': """### Your answer — Optional practice (optional)

- **3. Why LIMIT 1 is not correct:**
- **4. Why the NOT IN version returns no rows:**
""",
    'discussion': """### Your reflection

**One row at a time:** Why can a row filter never express "has no CS course"? Which operator does?

**Test data:** Which query would have looked correct without Fay, without PH101, or without the NULL grade?

**Exit check:** Your query for "courses that no Math major has taken", and one row a `<>`-based attempt gets wrong.
""",
}


def read_sql(task, kind):
    folder = SOL / 'optional' if (SOL / 'optional' / f'{task}.{kind}.sql').exists() else SOL
    path = folder / f'{task}.{kind}.sql'
    text = path.read_text(encoding='utf-8').strip('\n') + '\n'
    if not text.strip():
        raise BuildError(f'empty SQL file: {path}')
    return text


def seed_parts():
    text = (WEEK / 'sql/seed.sql').read_text(encoding='utf-8')
    parts = re.split(r'^-- \[(base|takes-schema|takes-data)\]\n', text, flags=re.M)
    found = dict(zip(parts[1::2], parts[2::2]))
    if list(found) != ['base', 'takes-schema', 'takes-data']:
        raise BuildError('seed.sql must contain the [base], [takes-schema], [takes-data] markers in order')
    return {key: value.strip() + '\n' for key, value in found.items()}


# ---------------------------------------------------------------- webpage parts

def render_editor(task, sql):
    """A temporary SQL editor: same markup as the language tabs, with one SQL panel and no tab buttons."""
    panel = f'r6-{task}-stub-sql'
    return (f'<div class="tabs sql-editor" data-tabs data-editable>\n'
            f'  <div class="tab-bar"><span class="code-title">{esc(LABELS[task])} · SQL starter</span>\n'
            '    <div class="code-actions">\n'
            '      <button class="copy-btn icon-btn" type="button" aria-label="Copy code" '
            'data-tooltip="Copy code"><img src="assets/icons/file-copy-2-line.svg" alt=""></button>\n'
            '    </div>\n  </div>\n'
            f'  <div class="tab-panels"><div class="tab-panel" role="region" id="{panel}" '
            f'aria-label="{esc(LABELS[task])} SQL starter" data-lang="sql">'
            f'<pre><code>{esc(sql)}</code></pre></div></div>\n</div>')


def render_sql_block(label, sql):
    return (f'<div class="code-block" data-language="sql"><div class="code-head">'
            f'<span class="lang-tag">SQL · {esc(label)}</span>{COPY_BUTTON}</div>'
            f'<pre><code>{esc(sql.rstrip())}</code></pre></div>')


# ---------------------------------------------------------------- notebook cells

def py_name(task):
    return task.replace('-', '_')


def java_name(task):
    head, *rest = task.split('-')
    return head + ''.join(part.capitalize() for part in rest)


def py_literal(value):
    return 'None' if value is None else repr(value)


def java_literal(value):
    if value is None:
        return 'null'
    return json.dumps(value) if isinstance(value, str) else str(value)


def row_text(row):
    return ' | '.join('NULL' if v is None else str(v) for v in row)


def stub_cell(task, lang, spec, kind='stub'):
    """The starter cell; kind='solution' builds the same cell around the reference (for verification only)."""
    sql = read_sql(task, kind)
    if '"""' in sql or '\\' in sql:
        raise BuildError(f'{task}: starter SQL cannot contain """ or backslashes')
    query = 'kind' not in spec
    if lang == 'py':
        name = py_name(task)
        return f'{name} = """\n{sql}"""\n' + (f'show({name})\n' if query else '')
    name = java_name(task)
    body = ''.join(('    ' + line if line.strip() else '') + '\n' for line in sql.splitlines())
    return f'String {name} = """\n{body}    """;\n' + (f'Db.show({name});\n' if query else '')


def check_cell(task, lang, spec):
    intro = ('# Run after the starter cell above. The check fails until your answer is right.\n' if lang == 'py'
             else '// Run after the starter cell above. The check fails until your answer is right.\n')
    if spec.get('kind') == 'ddl':
        # The trials live in the setup cell, so this cell does not reveal the predictions.
        return intro + (f'check_takes_ddl({py_name(task)})\n' if lang == 'py' else f'Db.checkTakesDdl({java_name(task)});\n')
    if spec.get('kind') == 'dml':
        if lang == 'py':
            rows = ''.join(f'    ({", ".join(py_literal(v) for v in r)}),\n' for r in spec['takes'])
            return intro + f'check_takes_dml({py_name(task)}, changes={spec["changes"]}, expected_takes=[\n{rows}])\n'
        rows = ',\n'.join(f'    "{row_text(r)}"' for r in spec['takes'])
        return intro + f'Db.checkTakesDml({java_name(task)}, {spec["changes"]},\n{rows});\n'
    requires = spec.get('requires', [])
    if lang == 'py':
        rows = ''.join(f'    ({", ".join(py_literal(v) for v in r)}{"," if len(r) == 1 else ""}),\n' for r in spec['rows'])
        extra = f', requires={requires!r}' if requires else ''
        return intro + f'check({py_name(task)}, ordered={spec["ordered"]}{extra}, expected=[\n{rows}])\n'
    rows = ',\n'.join(f'    "{row_text(r)}"' for r in spec['rows'])
    req = ', '.join(json.dumps(w) for w in requires)
    return intro + f'Db.check({java_name(task)}, {str(spec["ordered"]).lower()}, new String[] {{{req}}},\n{rows});\n'


def setup_cells(lang, seed):
    template = (CHECKS / ('py.setup.py' if lang == 'py' else 'java.setup.java')).read_text(encoding='utf-8')
    for key, marker in [('base', 'SEED_BASE'), ('takes-schema', 'SEED_TAKES_SCHEMA'), ('takes-data', 'SEED_TAKES_DATA')]:
        if '"""' in seed[key] or '\\' in seed[key]:
            raise BuildError('seed.sql cannot contain """ or backslashes')
        template = template.replace('{{' + marker + '}}', seed[key])
    ddl = json.loads((SOL / 'expected.json').read_text(encoding='utf-8'))['e2-ddl']
    if lang == 'py':
        key = '(' + ', '.join(repr(k) for k in ddl['primary_key']) + ')'
        trials = '[\n' + ''.join(f'    (({", ".join(py_literal(v) for v in t["row"])}), {py_literal(t["rejected_by"])}, {t["shown"]}),\n'
                                  for t in ddl['trials']) + ']'
    else:
        key = '{' + ', '.join(json.dumps(k) for k in ddl['primary_key']) + '}'
        trials = '{\n' + ''.join(f'        {{new Object[] {{{", ".join(java_literal(v) for v in t["row"])}}}, '
                                  f'{java_literal(t["rejected_by"])}, {str(t["shown"]).lower()}}},\n' for t in ddl['trials']) + '    }'
    template = template.replace('{{TAKES_PRIMARY_KEY}}', key).replace('{{TAKES_TRIALS}}', trials)
    if '{{' in template:
        raise BuildError(f'unfilled placeholder in the {lang} setup template')
    cells = []
    if lang == 'java':
        cells.append(md_cell('setup-intro', '## Setup\n\nRun the next two cells first. The `%maven` cell downloads the SQLite JDBC '
                             'driver the first time (it needs internet access once; later runs use the local copy). '
                             'The setup cell defines `Db.show(sql)` and the checks.'))
        cells.append(code_cell('setup-driver', f'%maven {SQLITE_JDBC}\n'))
    else:
        cells.append(md_cell('setup-intro', '## Setup\n\nRun the next cell first. It defines `show(sql)`, which prints a '
                             "query's result on a fresh copy of the practice database, and the checks."))
    cells.append(code_cell('setup', template))
    scratch = '-- Try any query here. Every run uses a fresh copy of the database.\nSELECT *\nFROM Course;\n'
    if lang == 'py':
        cells.append(code_cell('setup-try', f'scratch = """\n{scratch}"""\nshow(scratch)\n'))
    else:
        body = ''.join('    ' + line + '\n' for line in scratch.splitlines())
        cells.append(code_cell('setup-try', f'String scratch = """\n{body}    """;\nDb.show(scratch);\n'))
    return cells


# Notebook Markdown has no subscripts outside math, so σ<sub>c</sub>(R) becomes σ[c](R),
# the same plain-text notation the page suggests for typing answers.
RA_SUBSCRIPT = re.compile(r'([σπρ⋈])<sub>(.*?)</sub>')
CELL_BREAK = re.compile(r'\n*CELLBREAK:([a-z0-9-]+)\n*')


def notebook_section(section):
    section = deepcopy(section)
    strip_web_only(section)
    formulas = []
    math_scripts(section, formulas)
    for link in section.find_all('a'):
        if link.attrs.get('href', '').startswith('#'):
            link.tag = 'span'
            link.attrs = {}
    result = render_section(section)
    for detail in section.find_all('details'):
        if detail.attrs.get('data-kind') != 'hint':
            continue
        summary = collapse(render_inline(detail.find_all('summary')[0]))
        blocks = []
        for child in detail.children:
            if isinstance(child, Node) and child.tag != 'summary':
                blocks.extend(render_block(child))
        result += f'\n\n<details><summary>{summary}</summary>\n\n' + '\n\n'.join(blocks) + '\n\n</details>'
    result = restore_math(result, formulas)
    result = re.sub(r'\]\((recitation\d+\.html(?:#[^)]+)?)\)', lambda m: f']({SITE_URL}/{m[1]})', result)
    return result


def build_notebook(lang, sections, contract, seed):
    label = 'Python' if lang == 'py' else 'Java'
    intro = f'''# Recitation 6 — {TITLE} ({label})

Save this notebook in your `cs301-notebooks` project and open it in your IDE.
Use the {'project .venv Python / Python (CS301)' if lang == 'py' else 'Java (IJava)'} kernel.
See [Recitation 0]({SITE_URL}/recitation0.html) for setup.

Run the setup cell{'s' if lang == 'java' else ''} under "The practice database" first. Then, for each task,
write SQL inside the string in the starter cell, run it to see the result, and run the
check cell below it. An untouched starter fails its check; that is expected.
Write your reasoning in the Markdown answer cells (double-click to edit, Shift+Enter to render).
Reference answers are not in this notebook; they are on the
[Recitation 6 page]({SITE_URL}/recitation6.html). Nothing is submitted or graded.
'''
    if lang == 'java':
        intro += ('\nIJava runs statements and class definitions directly, without a main method. '
                  'Re-running a starter cell redefines its string. A check failure throws an AssertionError.\n')
    cells = [md_cell('intro', intro)]
    for section_id in SECTION_IDS:
        # Each starter/check pair goes right after the prose that introduces it.
        pieces = CELL_BREAK.split(notebook_section(sections[section_id]))
        cells.append(md_cell(section_id, pieces[0]))
        if section_id == 'database':
            cells.extend(setup_cells(lang, seed))
        for number, (task, prose) in enumerate(zip(pieces[1::2], pieces[2::2]), 1):
            cells.append(code_cell(f'{task}-stub', stub_cell(task, lang, contract[task])))
            if task == 'e2-ddl':
                cells.append(md_cell('exercise-2-predict-response', WRITTEN_RESPONSES['exercise-2-predict']))
            cells.append(code_cell(f'{task}-check', check_cell(task, lang, contract[task])))
            if prose.strip():
                cells.append(md_cell(f'{section_id}-part-{number}', prose.strip('\n')))
        if section_id == 'optional-practice':
            scratch = '-- Optional practice: write a query here.\nSELECT *\nFROM Takes;\n'
            if lang == 'py':
                cells.append(code_cell('optional-scratch', f'optional = """\n{scratch}"""\nshow(optional)\n'))
            else:
                body = ''.join('    ' + line + '\n' for line in scratch.splitlines())
                cells.append(code_cell('optional-scratch', f'String optional = """\n{body}    """;\nDb.show(optional);\n'))
        if section_id in WRITTEN_RESPONSES:
            cells.append(md_cell(f'{section_id}-response', WRITTEN_RESPONSES[section_id]))
    return {'cells': cells, 'metadata': KERNELS[lang], 'nbformat': 4, 'nbformat_minor': 5}


def split_sections(source):
    """Section id -> raw HTML, in order."""
    chunks = re.findall(r'<section class="section" id="([a-z0-9-]+)">(.*?)</section>', source, flags=re.S)
    if [c[0] for c in chunks] != SECTION_IDS:
        raise BuildError('Recitation 6 sections are missing, duplicated, or out of order')
    return dict(chunks)


def build_recitation6():
    source = SOURCE.read_text(encoding='utf-8')
    contract = json.loads((SOL / 'expected.json').read_text(encoding='utf-8'))
    seed = seed_parts()
    split_sections(source)
    editors = EDITOR.findall(source)
    if sorted(editors) != sorted(contract) or len(set(editors)) != len(editors):
        raise BuildError(f'EDITOR markers {editors} do not match expected.json tasks {sorted(contract)}')
    # Notebook prose: RA subscripts in bracket form; markers vanish because comments are not rendered.
    # Escaped brackets: unescaped, σ[c](R) would render as a Markdown link.
    notebook_source = RA_SUBSCRIPT.sub(lambda m: f'{m[1]}\\[{m[2]}\\]', source)
    notebook_source = EDITOR.sub(lambda m: f'<p>CELLBREAK:{m[1]}</p>', notebook_source)
    root = parse_fragment(notebook_source)
    sections = {node.attrs.get('id'): node for node in root.find_all('section')}
    notebooks = ROOT / 'site/notebooks'
    notebooks.mkdir(exist_ok=True)
    for lang, name in [('py', 'python'), ('java', 'java')]:
        notebook = build_notebook(lang, sections, contract, seed)
        (notebooks / f'recitation6-{name}.ipynb').write_text(json.dumps(notebook, indent=1, ensure_ascii=False) + '\n')

    # Webpage: notebook-only paragraphs out, markers replaced.
    source = re.sub(r'<p data-notebook-only>.*?</p>\n?', '', source)
    source = EDITOR.sub(lambda m: render_editor(m[1], read_sql(m[1], 'stub')), source)
    source = SOLUTION.sub(lambda m: render_sql_block(m[2] or LABELS[m[1]] + ' · reference', read_sql(m[1], 'solution')), source)
    full_seed = '\n'.join(seed[key] for key in ['base', 'takes-schema', 'takes-data'])
    if source.count('<!-- SEED -->') != 1:
        raise BuildError('expected exactly one <!-- SEED --> marker')
    source = source.replace('<!-- SEED -->', render_sql_block('practice database (seed.sql)', full_seed))
    if '<!--' in source:
        raise BuildError('unreplaced marker in Recitation 6 source')
    hero = f'''<section class="page-hero" id="top"><div class="container">
<span class="eyebrow">Recitation 6 · Notes &amp; practice</span><h1>{esc(TITLE)}</h1>
<p class="subtitle">Translate relational algebra into SQL, define tables with keys and constraints, climb a ladder of joins, grouping, and subqueries, and track down the bugs that NULL and "no" cause.</p>
<div class="hero-actions"><a class="btn primary" href="#notes">Notes</a><a class="btn ghost" href="#exercises">Core practice</a><a class="btn ghost" href="#database">Practice database</a><a class="btn ghost" href="#notebooks">Notebooks</a></div>
</div></section>'''
    downloads = '''<section class="section" id="notebooks"><div class="section-title"><h2>Practice notebooks</h2></div>
<p>Choose Python or Java; both run the same SQL on SQLite and contain these notes, a starter and a check cell for every task, and written-response cells. Reference answers stay on this page. Save the notebook in your course project and open it directly in your IDE with the matching kernel. The Java notebook downloads the SQLite JDBC driver once, so run its first cell while you have internet access.</p>
<div class="hero-actions"><a class="btn primary" href="notebooks/recitation6-python.ipynb" download>Download Python notebook (.ipynb)</a><a class="btn ghost" href="notebooks/recitation6-java.ipynb" download>Download Java notebook (.ipynb)</a></div></section>'''
    split = source.index('<section class="section" id="exercises">')
    jump = jump_bar([('overview', 'Overview'), ('ra-review', 'Algebra'), ('sql-review', 'SQL'), ('database', 'Database'),
                     ('exercise-1', 'Ex 1'), ('exercise-2', 'Ex 2'), ('exercise-3', 'Ex 3'), ('exercise-4', 'Ex 4'),
                     ('optional-practice', 'Optional'), ('discussion', 'Discussion'), ('notebooks', 'Notebooks')])
    body = hero + '<div class="container">' + jump + '<div id="notes">' + source[:split] + '</div>' + source[split:] + downloads + '</div>'
    head = '<link rel="stylesheet" href="assets/notes.css"><noscript><style>' + NOSCRIPT_STYLE + '</style></noscript>'
    (ROOT / 'site/recitation6.html').write_text(page('recitation6.html', 'Recitation 6 · ' + TITLE, body, head))
    print('Built Recitation 6 notes, SQL exercises, and Python/Java notebooks.')


if __name__ == '__main__':
    build_recitation6()
