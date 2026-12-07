#!/usr/bin/env python3
"""Build Recitation 7 HTML and practice notebooks from shared prose and the SQL tasks.

Sources: recitation7-content.html (prose, prompts, hints, explanations),
material/week7/sql/seed.sql (the practice database), material/week7/solutions/
(<task>.stub.sql, <task>.solution.sql, expected.json), and material/week7/checks/
(the notebook setup helpers and the ready-made two-connection demonstrations).
`<!-- EDITOR:task -->` marks a starter editor, `<!-- SOLUTION:task [label] -->` a
reference, and `<!-- DEMO:lock -->` / `<!-- DEMO:reader -->` a ready-made demonstration
cell. Each becomes notebook cells or nothing, never notebook Markdown.
"""
from pathlib import Path
from copy import deepcopy
import json
import pprint
import re

from build_exercises import BuildError, NOSCRIPT_STYLE, esc
from build_notebooks import (KERNELS, Node, code_cell, collapse, md_cell, parse_fragment,
                             render_block, render_inline, render_section, SITE_URL)
from build_recitation4 import math_scripts, restore_math, strip_web_only
from site_layout import jump_bar, page

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).with_name('recitation7-content.html')
WEEK = ROOT / 'material/week7'
SOL = WEEK / 'solutions'
CHECKS = WEEK / 'checks'
# Pinned SQLite JDBC driver for the Java notebook; change only after testing in IJava.
SQLITE_JDBC = 'org.xerial:sqlite-jdbc:3.53.4.0'
TITLE = 'E-R Models & Transactions'
SECTION_IDS = ['overview', 'er-review', 'tx-review', 'cc-review', 'database', 'exercises', 'exercise-1',
               'exercise-2', 'exercise-3', 'optional-practice', 'discussion', 'references']
EDITOR = re.compile(r'<!-- EDITOR:([a-z0-9-]+) -->')
SOLUTION = re.compile(r'<!-- SOLUTION:([a-z0-9-]+)(?: ([^>]*?))? -->')
DEMO = re.compile(r'<!-- DEMO:([a-z0-9-]+) -->')
CELL_MARK = re.compile(r'\n*CELL(BREAK|DEMO):([a-z0-9-]+)\n*')
COPY_BUTTON = ('<button class="copy-btn icon-btn" type="button" aria-label="Copy code" '
               'data-tooltip="Copy code" hidden><img src="assets/icons/file-copy-2-line.svg" alt=""></button>')
LABELS = {'advisor': 'Exercise 1 · CREATE TABLE Advisor', 'phone': 'Exercise 1 · Fix StudentPhone',
          'tx-rollback': 'Exercise 2 · part 1', 'tx-commit': 'Exercise 2 · part 2',
          'prereq': 'Optional 1 · Prereq'}
# A demonstration marker becomes its prediction Markdown cell and then its code cell.
DEMOS = {'lock': {'py': 'py.lock-demo.py', 'java': 'java.lock-demo.java'},
         'reader': {'py': 'py.reader-demo.py', 'java': 'java.reader-demo.java'}}
DEMO_PREDICTIONS = {'lock': 'exercise-2-predict-response', 'reader': 'exercise-3-predict-response'}

WRITTEN_RESPONSES = {
    'exercise-1': """### Your answer — Exercise 1

1. **Read the diagram:** (a) the mapping cardinality and the primary key of `takes`, `advisor`, and `stud_dept`; (b) why `section` is weak, its identifying relationship and discriminator, and the schema of Section with its primary key and foreign key.
2. **Redundant attributes:** why `dept_name` and `iid` are redundant in the E-R design, and why `major` is back in the Student table.
3. **`CREATE TABLE Advisor`:** keep your statement in the starter cell, or paste it here.
4. **Fix StudentPhone:** why the starter rejects a second number, your fix, and why Student stores the address in three columns and has no age column.
- **Why `(sid, phone)`:**
- **`PRIMARY KEY (iid)` would:**
- **"Exactly one":** the two marks on the diagram, and the two constraints in the table.
""",
    'exercise-2': """### Your answer — Exercise 2

- **Part 1:** what the two `SELECT`s printed, and what `ROLLBACK` did.
- **Part 2:** the Account table after your `COMMIT`.
- **ACID:** which property each part showed, and which one this notebook cannot demonstrate.
""",
    'exercise-2-predict-response': """### Your predictions — Exercise 2, part 3 (before running the demonstration cell)

T1 has begun and subtracted 100 from account 1, without committing.

- **(a) T2's `SELECT` shows:**
- **(b) When T2 runs `BEGIN IMMEDIATE`:**
- **(c) After T1 commits, T2's `SELECT` shows, and whether `BEGIN IMMEDIATE` succeeds:**
""",
    'exercise-3': """### Your answer — Exercise 3

1. **S1:** the final A and B; what happened to T1; the edges of the precedence graph.
2. **S2:** the edges; conflict-serializable or not; the equivalent serial order.
3. **S1 under two-phase locking:** your schedule with lock and unlock requests; where T2 waits; the final A and B and the serial schedule with the same result; T1's growing and shrinking phases.
4. **Why two phases:** the early unlock and the lock requested after it; the rule it breaks and what it lets happen.
5. **Deadlock:** the two waiting requests; what the DBMS does and how it finds out; the final A and B.
- **Explain:** what T2 must do next when its request waits (part 3), and what it must do when SQLite refuses it with an error (Exercise 2, part 3).
""",
    'exercise-3-predict-response': """### Your predictions — Exercise 3, part 6 (before running the demonstration cell)

T2 has an open read transaction on account 2. T1 has started a write transaction and subtracted 100 from account 1, without committing.

- **(a) T1's `BEGIN IMMEDIATE` and its `UPDATE`:**
- **(b) T1's `COMMIT`, while T2 still reads:**
- **(c) After T2 commits, T1's `COMMIT` again, and account 1:**
""",
    'optional-practice': """### Your answer — Optional practice (optional)

**A. More E-R mapping**

1. **Prereq:** the schema, and the `CHECK` you would add.
2. **One-to-one:** the key of the relationship, and your declaration.
3. **Combined or separate:** (a) the separate schema of stud_dept, and when it is necessary; (b) the student schema with advisor combined, and the two constraints.
4. **Classrooms:** redundant or not; the combined section schema.

**B. More schedules, locks, and recovery**

5. **S3:** the edges, and your decision.
6. **Dirty read:** what T3 reads; what must happen if T1 aborts.
7. **Locks:** (a) granted or waiting for each request; (b) why both upgrades wait, and what would prevent it.
8. **Recovery:** (a) and (b).
""",
    'discussion': """### Your reflection

**The two keys:** Which E-R rule does each of `PRIMARY KEY (sid)` and `PRIMARY KEY (iid)` enforce?

**Round trip:** `major` is redundant in the diagram and present in the table. Which lecture attributes make the same trip?

**One lock for everything:** What does SQLite's file-wide lock cost, and what do larger DBMSs do instead?

**Exit check:** (1) With `Advisor(sid, iid)` created without a primary key, two insertions the DBMS wrongly accepts, and the one-line fix. (2) The rule a transaction breaks by unlocking A and later locking it again, and what that lets happen.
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
    """The whole seed, and the Account block that the lock demonstration builds alone."""
    text = (WEEK / 'sql/seed.sql').read_text(encoding='utf-8')
    if text.count('-- [account]') != 1:
        raise BuildError('seed.sql must contain exactly one -- [account] marker')
    head, tail = text.split('-- [account]', 1)
    if '\n' not in tail:
        raise BuildError('the -- [account] marker must be followed by the Account block')
    return {'seed': text.strip() + '\n', 'account': tail.split('\n', 1)[1].strip() + '\n'}


# ---------------------------------------------------------------- webpage parts

def render_editor(task, sql):
    """A temporary SQL editor: same markup as the language tabs, with one SQL panel and no tab buttons."""
    panel = f'r7-{task}-stub-sql'
    return (f'<div class="tabs sql-editor" data-tabs data-editable>\n'
            f'  <div class="tab-bar"><span class="code-title">{esc(LABELS[task])} · SQL starter</span>\n'
            '    <div class="code-actions">\n'
            '      <button class="copy-btn icon-btn" type="button" aria-label="Copy code" '
            'data-tooltip="Copy code"><img src="assets/icons/file-copy-2-line.svg" alt=""></button>\n'
            '    </div>\n  </div>\n'
            f'  <div class="tab-panels"><div class="tab-panel" role="region" id="{panel}" '
            f'aria-label="{esc(LABELS[task])} SQL starter" data-lang="sql">'
            f'<pre><code>{esc(sql)}</code></pre></div></div>\n</div>')


def render_sql_block(label, sql, language='sql'):
    return (f'<div class="code-block" data-language="{language}"><div class="code-head">'
            f'<span class="lang-tag">{"SQL" if language == "sql" else "Text"} · {esc(label)}</span>{COPY_BUTTON}</div>'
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


def java_array(values):
    return 'new String[] {' + ', '.join(json.dumps(v) for v in values) + '}'


def java_rows(rows):
    return 'new String[] {' + ', '.join(json.dumps(row_text(r)) for r in rows) + '}'


def py_spec(spec):
    if spec['kind'] == 'ddl':
        value = {'table': spec['table'], 'columns': spec['columns'], 'primary_key': spec['primary_key'],
                 'ok': spec['ok'], 'trials': [tuple([t['row'], t['rejected_by'], t['shown']]) for t in spec['trials']]}
    else:
        value = {'table': spec['table'], 'columns': spec['columns'], 'requires': spec['requires'],
                 'ok': spec['ok'], 'at_end': [tuple(r) for r in spec['at_end']],
                 'after': [tuple(r) for r in spec['after']]}
    return pprint.pformat(value, width=96, sort_dicts=False)


def java_spec(spec):
    if spec['kind'] == 'ddl':
        trials = ',\n'.join(f'            {{new Object[] {{{", ".join(java_literal(v) for v in t["row"])}}}, '
                            f'{java_literal(t["rejected_by"])}, {str(t["shown"]).lower()}}}' for t in spec['trials'])
        return (f'new DdlSpec({json.dumps(spec["table"])}, {java_array(spec["columns"])}, '
                f'{java_array(spec["primary_key"])},\n            {json.dumps(spec["ok"])}, '
                f'new Object[][] {{\n{trials}}})')
    return (f'new TxSpec({json.dumps(spec["table"])}, {java_array(spec["columns"])}, '
            f'{java_array(spec["requires"])},\n            {json.dumps(spec["ok"])},\n'
            f'            {java_rows(spec["at_end"])},\n            {java_rows(spec["after"])})')


def stub_cell(task, lang, spec, kind='stub'):
    """The starter cell; kind='solution' builds the same cell around the reference (for verification only)."""
    sql = read_sql(task, kind)
    if '"""' in sql or '\\' in sql:
        raise BuildError(f'{task}: starter SQL cannot contain """ or backslashes')
    if lang == 'py':
        name = py_name(task)
        show = f'\nrun({name})\n' if spec['kind'] == 'transaction' else '\n'
        return f'{name} = """\n{sql}"""' + show
    name = java_name(task)
    body = ''.join(('    ' + line if line.strip() else '') + '\n' for line in sql.splitlines())
    show = f'\nDb.run({name});\n' if spec['kind'] == 'transaction' else '\n'
    return f'String {name} = """\n{body}    """;\n' + show


def check_cell(task, lang, spec):
    intro = ('# Run after the starter cell above. The check fails until your answer is right.\n' if lang == 'py'
             else '// Run after the starter cell above. The check fails until your answer is right.\n')
    constant = {task: name for task, name in [('advisor', 'ADVISOR'), ('phone', 'PHONE'),
                                              ('tx-rollback', 'TX_ROLLBACK'), ('tx-commit', 'TX_COMMIT')]}[task]
    if spec['kind'] == 'ddl':
        return intro + (f'check_ddl({py_name(task)}, {constant})\n' if lang == 'py'
                        else f'Db.checkDdl({java_name(task)}, Db.{constant});\n')
    return intro + (f'check_transaction({py_name(task)}, {constant})\n' if lang == 'py'
                    else f'Db.checkTransaction({java_name(task)}, Db.{constant});\n')


def setup_cells(lang, seed, contract):
    template = (CHECKS / ('py.setup.py' if lang == 'py' else 'java.setup.java')).read_text(encoding='utf-8')
    fills = {'SEED': seed['seed'], 'ACCOUNT': seed['account']}
    fills.update({name: (py_spec if lang == 'py' else java_spec)(contract[task]) for task, name in
                  [('advisor', 'ADVISOR'), ('phone', 'PHONE'), ('tx-rollback', 'TX_ROLLBACK'), ('tx-commit', 'TX_COMMIT')]})
    for key, value in fills.items():
        if lang == 'java' and ('"""' in value or '\\' in value):
            raise BuildError(f'{key} cannot contain """ or backslashes in the Java setup')
        template = template.replace('{{' + key + '}}', value.rstrip('\n') if key in ('SEED', 'ACCOUNT') else value)
    if '{{' in template:
        raise BuildError(f'unfilled placeholder in the {lang} setup template')
    cells = []
    if lang == 'java':
        cells.append(md_cell('setup-intro', '## Setup\n\nRun the next two cells first. The `%maven` cell downloads the SQLite JDBC '
                             'driver the first time (it needs internet access once; later runs use the local copy). '
                             'The setup cell defines the checks and `Db.run(script)` for trying statements.'))
        cells.append(code_cell('setup-driver', f'%maven {SQLITE_JDBC}\n'))
    else:
        cells.append(md_cell('setup-intro', '## Setup\n\nRun the next cell first. It defines the checks and `run(script)`, '
                             'which runs statements on a fresh copy of the practice database and prints every `SELECT`.'))
    cells.append(code_cell('setup', template))
    scratch = '-- Try anything here. Every run starts from a fresh copy of the practice database.\nSELECT *\nFROM Account;\n'
    if lang == 'py':
        cells.append(code_cell('setup-try', f'scratch = """\n{scratch}"""\nrun(scratch)\n'))
    else:
        body = ''.join('    ' + line + '\n' for line in scratch.splitlines())
        cells.append(code_cell('setup-try', f'String scratch = """\n{body}    """;\nDb.run(scratch);\n'))
    return cells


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
    intro = f'''# Recitation 7 — {TITLE} ({label})

Save this notebook in your `cs301-notebooks` project and open it in your IDE.
Use the {'project .venv Python / Python (CS301)' if lang == 'py' else 'Java (IJava)'} kernel.
See [Recitation 0]({SITE_URL}/recitation0.html) for setup.

Run the setup cell under "The practice database" first. Then, for each task,
write SQL inside the string in the starter cell, run the cell to see what it does,
and run the check cell below it. An untouched starter fails its check; that is expected.
Exercise 2, part 3 and Exercise 3, part 6 have a ready-made cell: write your predictions first, then run it.
The E-R diagram is on the course page; this notebook lists the same facts in words.
Write your reasoning in the Markdown answer cells (double-click to edit, Shift+Enter to render).
Reference answers are not in this notebook; they are on the
[Recitation 7 page]({SITE_URL}/recitation7.html). Nothing is submitted or graded.
'''
    if lang == 'java':
        intro += ('\nIJava runs statements and class definitions directly, without a main method. '
                  'Re-running a starter cell redefines its string. A check failure throws an AssertionError.\n')
    cells = [md_cell('intro', intro)]
    for section_id in SECTION_IDS:
        # Each starter/check pair, and each demonstration, goes right after the prose that introduces it.
        pieces = CELL_MARK.split(notebook_section(sections[section_id]))
        cells.append(md_cell(section_id, pieces[0]))
        if section_id == 'database':
            cells.extend(setup_cells(lang, seed, contract))
        for number, (mark, task, prose) in enumerate(zip(pieces[1::3], pieces[2::3], pieces[3::3]), 1):
            if mark == 'DEMO':
                if task not in DEMOS:
                    raise BuildError(f'unknown demonstration {task}')
                cells.append(md_cell(DEMO_PREDICTIONS[task], WRITTEN_RESPONSES[DEMO_PREDICTIONS[task]]))
                cells.append(code_cell(f'{task}-demo', (CHECKS / DEMOS[task][lang]).read_text(encoding='utf-8')))
            else:
                if task not in contract:
                    raise BuildError(f'EDITOR marker {task} is not a task in expected.json')
                cells.append(code_cell(f'{task}-stub', stub_cell(task, lang, contract[task])))
                cells.append(code_cell(f'{task}-check', check_cell(task, lang, contract[task])))
            if prose.strip():
                cells.append(md_cell(f'{section_id}-part-{number}', prose.strip('\n')))
        if section_id in WRITTEN_RESPONSES and not section_id.endswith('-predict-response'):
            cells.append(md_cell(f'{section_id}-response', WRITTEN_RESPONSES[section_id]))
    return {'cells': cells, 'metadata': KERNELS[lang], 'nbformat': 4, 'nbformat_minor': 5}


def split_sections(source):
    """Section id -> raw HTML, in order."""
    chunks = re.findall(r'<section class="section" id="([a-z0-9-]+)">(.*?)</section>', source, flags=re.S)
    if [c[0] for c in chunks] != SECTION_IDS:
        raise BuildError(f'Recitation 7 sections are missing, duplicated, or out of order: {[c[0] for c in chunks]}')
    return dict(chunks)


def build_recitation7():
    source = SOURCE.read_text(encoding='utf-8')
    contract = json.loads((SOL / 'expected.json').read_text(encoding='utf-8'))
    seed = seed_parts()
    split_sections(source)
    editors = EDITOR.findall(source)
    if sorted(editors) != sorted(contract) or len(set(editors)) != len(editors):
        raise BuildError(f'EDITOR markers {editors} do not match expected.json tasks {sorted(contract)}')
    if sorted(DEMO.findall(source)) != sorted(DEMOS):
        raise BuildError(f'DEMO markers {DEMO.findall(source)} do not match the demonstrations {sorted(DEMOS)}')
    # Notebook prose: markers become cell breaks because comments are not rendered.
    notebook_source = EDITOR.sub(lambda m: f'<p>CELLBREAK:{m[1]}</p>', source)
    notebook_source = DEMO.sub(lambda m: f'<p>CELLDEMO:{m[1]}</p>', notebook_source)
    root = parse_fragment(notebook_source)
    sections = {node.attrs.get('id'): node for node in root.find_all('section')}
    notebooks = ROOT / 'site/notebooks'
    notebooks.mkdir(exist_ok=True)
    for lang, name in [('py', 'python'), ('java', 'java')]:
        notebook = build_notebook(lang, sections, contract, seed)
        (notebooks / f'recitation7-{name}.ipynb').write_text(json.dumps(notebook, indent=1, ensure_ascii=False) + '\n')

    # Webpage: notebook-only paragraphs out, markers replaced.
    source = re.sub(r'<p data-notebook-only>.*?</p>\n?', '', source)
    source = EDITOR.sub(lambda m: render_editor(m[1], read_sql(m[1], 'stub')), source)
    source = SOLUTION.sub(lambda m: render_sql_block(m[2] or LABELS[m[1]] + ' · reference', read_sql(m[1], 'solution')), source)
    source = DEMO.sub('', source)
    if source.count('<!-- SEED -->') != 1:
        raise BuildError('expected exactly one <!-- SEED --> marker')
    source = source.replace('<!-- SEED -->', render_sql_block('practice database (seed.sql)', seed['seed']))
    if '<!--' in source:
        raise BuildError('unreplaced marker in Recitation 7 source')
    hero = f'''<section class="page-hero" id="top"><div class="container">
<span class="eyebrow">Recitation 7 · Notes &amp; practice</span><h1>{esc(TITLE)}</h1>
<p class="subtitle">Read an E-R diagram, turn it into tables whose keys enforce the rules, then keep those tables correct when two connections run at once: commit, roll back, and lock.</p>
<div class="hero-actions"><a class="btn primary" href="#notes">Notes</a><a class="btn ghost" href="#exercises">Core practice</a><a class="btn ghost" href="#database">Practice database</a><a class="btn ghost" href="#notebooks">Notebooks</a></div>
</div></section>'''
    downloads = '''<section class="section" id="notebooks"><div class="section-title"><h2>Practice notebooks</h2></div>
<p>Choose Python or Java; both run the same SQL on SQLite and contain these notes, a starter and a check cell for every task, a prediction cell and a ready-made cell for each of the two two-connection demonstrations, and written-response cells. Reference answers stay on this page. The E-R diagram appears on this page only; the notebooks list the same facts in words. Save the notebook in your course project and open it directly in your IDE with the matching kernel. The Java notebook downloads the SQLite JDBC driver once, so run its first cell while you have internet access.</p>
<div class="hero-actions"><a class="btn primary" href="notebooks/recitation7-python.ipynb" download>Download Python notebook (.ipynb)</a><a class="btn ghost" href="notebooks/recitation7-java.ipynb" download>Download Java notebook (.ipynb)</a></div></section>'''
    split = source.index('<section class="section" id="exercises">')
    jump = jump_bar([('overview', 'Overview'), ('er-review', 'E-R model'), ('tx-review', 'Transactions'),
                     ('cc-review', 'Concurrency'), ('database', 'Database'),
                     ('exercise-1', 'Ex 1'), ('exercise-2', 'Ex 2'), ('exercise-3', 'Ex 3'),
                     ('optional-practice', 'Optional'), ('discussion', 'Discussion'), ('notebooks', 'Notebooks')])
    body = hero + '<div class="container">' + jump + '<div id="notes">' + source[:split] + '</div>' + source[split:] + downloads + '</div>'
    head = '<link rel="stylesheet" href="assets/notes.css"><noscript><style>' + NOSCRIPT_STYLE + '</style></noscript>'
    (ROOT / 'site/recitation7.html').write_text(page('recitation7.html', 'Recitation 7 · ' + TITLE, body, head), encoding='utf-8')
    print('Built Recitation 7 notes, SQL exercises, and Python/Java notebooks.')


if __name__ == '__main__':
    build_recitation7()
