#!/usr/bin/env python3
"""Verify the shipped Recitation 7 notebooks: helpers, starters, references, the demonstrations, and leaks.

Python: the setup cell, then each task's starter (must fail its check cell), the same
cell built around the reference (must pass), and the wrong answers from verify_week7
(must fail); the two two-connection demonstration cells run twice each. Java: the same,
compiled with javac against the pinned SQLite JDBC jar (the jar verify_recitation6.py downloads
into .tmp/week6-jars and checks against Maven Central's pinned SHA-1). This compiles the
notebook code as a Java program; it does not run the IJava kernel. Pass --live to also
execute both notebooks with their kernels (needs .venv's Jupyter and, for Java, internet
access the first time %maven runs).
"""
import contextlib
import io
import json
import re
import shutil
import subprocess
import sys

from build_recitation7 import (CHECKS, ROOT, SQLITE_JDBC, DEMOS, build_recitation7, check_cell, java_name,
                               py_name, stub_cell)
from verify_recitation6 import jar
from verify_week7 import MUTANTS

WORK = ROOT / '.tmp/week7-notebooks'
CONTRACT = json.loads((ROOT / 'material/week7/solutions/expected.json').read_text(encoding='utf-8'))
DEMO_SOURCES = {name: {lang: (CHECKS / path).read_text(encoding='utf-8') for lang, path in files.items()}
                for name, files in DEMOS.items()}
DEMO_OUTPUT = {
    'lock': ['(a) T2 reads account 1: 300', 'database is locked', '(c) T2 reads account 1: 200',
             'succeeds now', 'Temporary database deleted'],
    'reader': ['T2 reads account 2 inside its read transaction: 500',
               '(a) T1: BEGIN IMMEDIATE and its UPDATE on account 1 succeeded.', 'database is locked',
               '(c) T1: COMMIT again succeeds; account 1 holds 200', 'Temporary database deleted'],
}


def source(cell):
    value = cell['source']
    return ''.join(value) if isinstance(value, list) else value


def load(label):
    notebook = json.loads((ROOT / f'site/notebooks/recitation7-{label}.ipynb').read_text())
    cells = {cell['id']: cell for cell in notebook['cells']}
    assert len(cells) == len(notebook['cells']), 'duplicate cell ids'
    assert notebook['nbformat'] == 4 and notebook['nbformat_minor'] == 5
    return notebook, cells


def check_structure(notebook, cells, lang):
    for name in ['er-review', 'tx-review', 'cc-review', 'database', 'setup', 'setup-try', 'exercise-1-response',
                 'exercise-2-response', 'exercise-2-predict-response', 'lock-demo', 'exercise-3-predict-response',
                 'reader-demo', 'exercise-3-response', 'optional-practice-response', 'discussion-response']:
        assert name in cells, name
    if lang == 'java':
        assert source(cells['setup-driver']) == f'%maven {SQLITE_JDBC}\n'
    for task, spec in CONTRACT.items():
        assert source(cells[f'{task}-stub']) == stub_cell(task, lang, spec), task
        assert source(cells[f'{task}-check']) == check_cell(task, lang, spec), task
    for demo, files in DEMO_SOURCES.items():
        assert source(cells[f'{demo}-demo']) == files[lang], f'the {demo} demonstration cell drifted from material/week7/checks'
    answers = [(ROOT / f'material/week7/solutions/{task}.solution.sql').read_text().strip() for task in CONTRACT]
    answers.append((ROOT / 'material/week7/solutions/optional/prereq.solution.sql').read_text().strip())
    for cell in notebook['cells']:
        text = source(cell)
        if cell['cell_type'] == 'code':
            assert cell['execution_count'] is None and cell['outputs'] == []
        for answer in answers:
            assert answer not in text, f'reference SQL leaked into {cell["id"]}'
        for leak in ['Reference explanation', 'Optional practice answers', 'Discussion notes', 'CELLBREAK', 'CELLDEMO',
                     '<!--', '<sub>', '<svg', '<figure', '{{', 'A = 1100 and B = 1100', 'A = 1045 and B = 1155',
                     'A = 1045 and B = 1150', 'account 1 holds 200', '950 and 1000', 'is overwritten',
                     'a lost update. Neither', 'Ana has two advisors', '1950, a total', 'neither upgrade is ever granted',
                     "leaves T1's transaction open", 'waits at most a moment', 'A = 1000 and B = 1000',
                     'T2 is the only holder of B', 'Each holds what the other needs', 'waits for T4 and',
                     'T1 would have to', 'T3 → T4 → T3']:
            assert leak not in text, f'{leak!r} leaked into {cell["id"]}'
    markdown = '\n'.join(source(c) for c in notebook['cells'] if c['cell_type'] == 'markdown')
    assert re.search(r'(?<!\\)\]\(', re.sub(r'`[^`]*`', '', markdown).replace('](https://', '')) is None, \
        'an unescaped ](…) would render as a link'
    assert '| sid | sname | major |' in markdown and '| 6 | Fay | NULL |' in markdown, 'practice tables missing'
    assert '5. **S3**' in markdown and '8. **Recovery**' in markdown, 'optional practice B must keep its numbering'
    for number, title in [(1, 'From the diagram to tables'), (2, 'Transactions in SQLite'), (3, 'Schedules and locks on paper')]:
        assert f'## Exercise {number} · {title}' in markdown, f'Exercise {number} must be titled {title!r}'
    assert '## Exercise 4' not in markdown and 'Exercise 5' not in markdown, 'the core practice has three exercises'
    assert 'complete schema and data as SQL' not in markdown, 'web-only seed block leaked'
    for label in ['### The E-R diagram', '## 3. Concurrency control', 'Predict, then run the cell',
                  '### Your predictions — Exercise 2, part 3', '### Your predictions — Exercise 3, part 6',
                  '6 · If you have time: a reader blocks the writer']:
        assert label in markdown, 'a prompt is missing: ' + label


def run_python(cells):
    def run(code, namespace):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            exec(compile(code, 'notebook-cell', 'exec'), namespace)
        return out.getvalue()

    namespace = {}
    print(run(source(cells['setup']), namespace).strip())
    assert '300' in run(source(cells['setup-try']), namespace)
    for task, spec in CONTRACT.items():
        check = source(cells[f'{task}-check'])
        cases = [('stub', source(cells[f'{task}-stub']), False),
                 ('solution', stub_cell(task, 'py', spec, 'solution'), True)]
        cases += [(f'wrong answer {i}', f'{py_name(task)} = {sql!r}\n', False)
                  for i, sql in enumerate(MUTANTS.get(task, []), 1)]
        for kind, code, should_pass in cases:
            try:
                run(code, namespace)
                out = run(check, namespace)
                passed = True
            except AssertionError:
                passed = False
            assert passed == should_pass, f'Python {task} {kind}: passed={passed}'
            if passed:
                assert 'OK:' in out
        print(f'PASS Recitation 7 python {task}: starter fails, reference passes'
              + (f', {len(cases) - 2} wrong answer(s) rejected' if len(cases) > 2 else ''))
    for demo, sources in DEMO_SOURCES.items():
        for attempt in (1, 2):
            out = run(sources['py'], namespace)
            missing = [piece for piece in DEMO_OUTPUT[demo] if piece not in out]
            assert not missing, f'{demo} demonstration run {attempt} did not print {missing}'
            print(f'PASS Recitation 7 python {demo} demonstration run {attempt}: ' + ' | '.join(line for line in out.splitlines()))


def run_java(cells):
    setup = source(cells['setup']).splitlines()
    imports = [line for line in setup if line.startswith('import ')]
    end = max(i for i, line in enumerate(setup) if line == '}')  # end of class Db
    declarations = '\n'.join(line for line in setup[:end + 1] if not line.startswith('import '))
    statements = '\n'.join(setup[end + 1:])
    methods, calls = [], []
    for task, spec in CONTRACT.items():
        cases = [('stub', source(cells[f'{task}-stub']), False),
                 ('solution', stub_cell(task, 'java', spec, 'solution'), True)]
        cases += [(f'wrong{i}', f'String {java_name(task)} = {json.dumps(sql)};\n', False)
                  for i, sql in enumerate(MUTANTS.get(task, []), 1)]
        for index, (kind, code, should_pass) in enumerate(cases):
            name = f'case_{java_name(task)}_{index}'
            body = code + source(cells[f'{task}-check'])
            methods.append(f'    static void {name}() {{\n{body}\n    }}')
            calls.append(f'        expect("{task} {kind}", {str(should_pass).lower()}, Main::{name});')
    names = list(DEMO_SOURCES)
    demos = [f'    static void demonstration_{demo}() throws Exception {{\n'
             + '\n'.join('        ' + line for line in DEMO_SOURCES[demo]['java'].splitlines()) + '\n    }'
             for demo in names]
    expectations = 'new String[][] {' + ', '.join(
        'new String[] {' + ', '.join(json.dumps(piece) for piece in DEMO_OUTPUT[demo]) + '}' for demo in names) + '}'
    dispatch = ' '.join(f'if (demo == {index}) demonstration_{demo}(); else' for index, demo in enumerate(names)) + ' { }'
    main = ('\n'.join(imports) + f'''
{declarations}

public class Main {{
    static int failures = 0;
    static void expect(String label, boolean shouldPass, Runnable test) {{
        boolean passed;
        try {{ test.run(); passed = true; }} catch (AssertionError e) {{ passed = false; }}
        System.out.println((passed == shouldPass ? "PASS " : "FAIL ") + label + (passed ? " passes" : " fails"));
        if (passed != shouldPass) failures++;
    }}
{chr(10).join(methods)}
{chr(10).join(demos)}
    /** Run one demonstration with its output captured, print it, and check its key lines. */
    static void runDemonstration(int demo, int attempt, String[][] expectations) throws Exception {{
        java.io.PrintStream original = System.out;
        java.io.ByteArrayOutputStream buffer = new java.io.ByteArrayOutputStream();
        System.setOut(new java.io.PrintStream(buffer, true, "UTF-8"));
        try {{ {dispatch} }} finally {{ System.setOut(original); }}
        String output = buffer.toString("UTF-8");
        System.out.print(output);
        for (String piece : expectations[demo]) {{
            if (!output.contains(piece)) throw new AssertionError("demonstration " + demo + " run " + attempt + " did not print: " + piece);
        }}
    }}
    public static void main(String[] args) throws Exception {{
{statements}
{source(cells['setup-try'])}
{chr(10).join(calls)}
        for (int demo = 0; demo < {len(names)}; demo++) {{
            for (int attempt = 1; attempt <= 2; attempt++) runDemonstration(demo, attempt, {expectations});
        }}
        if (failures > 0) throw new AssertionError(failures + " Java case(s) failed");
    }}
}}
''')
    folder = WORK / 'java'
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    (folder / 'Main.java').write_text(main, encoding='utf-8')
    classpath = str(jar())
    subprocess.run(['javac', '-encoding', 'UTF-8', '-cp', classpath, 'Main.java'], cwd=folder, check=True)
    run = subprocess.run(['java', '--enable-native-access=ALL-UNNAMED', '-cp', f'{classpath}:.', 'Main'],
                         cwd=folder, capture_output=True, text=True)
    lines = run.stdout.splitlines()
    assert run.returncode == 0 and not any(line.startswith('FAIL') for line in lines), run.stdout + run.stderr
    assert 'Practice database ready' in run.stdout and '300' in run.stdout
    print(f'PASS Recitation 7 java (javac + sqlite-jdbc, not IJava): {sum(l.startswith("PASS") for l in lines)} cases '
          '(starters fail, references pass, wrong answers rejected)')
    for line in lines:
        if line.startswith('(a)') or line.startswith('(b)') or line.startswith('(c)') or line.startswith('Temporary'):
            print('    ' + line)


def run_live():
    """Execute both notebooks in their real kernels, with each starter replaced by its reference."""
    import nbformat
    from nbclient import NotebookClient
    for lang, label, kernel in [('py', 'python', 'cs301-python'), ('java', 'java', 'java')]:
        notebook = nbformat.read(ROOT / f'site/notebooks/recitation7-{label}.ipynb', as_version=4)
        for cell in notebook.cells:
            task = cell.get('id', '').removesuffix('-stub')
            if cell.get('id', '').endswith('-stub') and task in CONTRACT:
                cell.source = stub_cell(task, lang, CONTRACT[task], 'solution')
        NotebookClient(notebook, kernel_name=kernel, timeout=600, allow_errors=False).execute()
        outputs = [''.join(o.get('text', '') for o in c.get('outputs', [])) for c in notebook.cells]
        okays = sum('OK:' in text for text in outputs)
        assert okays == len(CONTRACT), f'{label}: {okays} OK outputs, expected {len(CONTRACT)}'
        for demo in DEMO_SOURCES:
            shown = next(text for c, text in zip(notebook.cells, outputs) if c.get('id') == f'{demo}-demo')
            missing = [piece for piece in DEMO_OUTPUT[demo] if piece not in shown]
            assert not missing, f'{label} {demo} demonstration lacks {missing}'
        print(f'PASS Recitation 7 {label} notebook executed live in the {kernel} kernel: {okays} checks OK, '
              'both demonstrations printed as expected')


def main():
    build_recitation7()
    for label, lang in [('python', 'py'), ('java', 'java')]:
        notebook, cells = load(label)
        check_structure(notebook, cells, lang)
        print(f'PASS Recitation 7 {label} notebook structure, generated cells, and no answer leaks')
        if lang == 'py':
            run_python(cells)
        else:
            run_java(cells)
    if '--live' in sys.argv:
        run_live()
    print('ALL RECITATION 7 NOTEBOOK CHECKS PASSED')


if __name__ == '__main__':
    main()
