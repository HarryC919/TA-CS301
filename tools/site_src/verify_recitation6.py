#!/usr/bin/env python3
"""Verify the shipped Recitation 6 notebooks: helpers, starters, references, and leaks.

Python: the setup cell, then each task's starter (must fail its check cell), the same
cell built around the reference (must pass), and the wrong answers from verify_week6
(must fail). Java: the same, compiled with javac against the pinned SQLite JDBC jar
(downloaded once into .tmp/week6-jars and checked against Maven Central's pinned SHA-1).
This compiles the notebook code as a Java program; it does not run the IJava kernel.
Pass --live to also execute both notebooks with their kernels (needs .venv's Jupyter
and, for Java, internet access the first time %maven runs).
"""
import contextlib
import hashlib
import io
import re
import json
import shutil
import subprocess
import sys

from build_recitation6 import (ROOT, SOL, SQLITE_JDBC, build_recitation6, check_cell, java_name,
                               py_name, stub_cell)
from verify_week6 import MUTANTS

WORK = ROOT / '.tmp/week6-notebooks'
JARS = ROOT / '.tmp/week6-jars'
CONTRACT = json.loads((SOL / 'expected.json').read_text(encoding='utf-8'))


def source(cell):
    value = cell['source']
    return ''.join(value) if isinstance(value, list) else value


def load(label):
    notebook = json.loads((ROOT / f'site/notebooks/recitation6-{label}.ipynb').read_text())
    cells = {cell['id']: cell for cell in notebook['cells']}
    assert len(cells) == len(notebook['cells']), 'duplicate cell ids'
    assert notebook['nbformat'] == 4 and notebook['nbformat_minor'] == 5
    return notebook, cells


def check_structure(notebook, cells, lang):
    for name in ['ra-review', 'sql-review', 'database', 'setup', 'setup-try', 'exercise-1-response',
                 'exercise-2-predict-response', 'exercise-2-response', 'exercise-3-response',
                 'exercise-4-response', 'optional-practice-response', 'discussion-response', 'optional-scratch']:
        assert name in cells, name
    if lang == 'java':
        assert source(cells['setup-driver']) == f'%maven {SQLITE_JDBC}\n'
    for task in CONTRACT:
        assert source(cells[f'{task}-stub']) == stub_cell(task, lang, CONTRACT[task])
        assert source(cells[f'{task}-check']) == check_cell(task, lang, CONTRACT[task])
    answers = [(SOL / f'{task}.solution.sql').read_text().strip() for task in CONTRACT]
    answers += [(SOL / 'optional' / f'{t}.solution.sql').read_text().strip() for t in ['o1', 'o2', 'o3', 'o4', 'exit']]
    for cell in notebook['cells']:
        text = source(cell)
        if cell['cell_type'] == 'code':
            assert cell['execution_count'] is None and cell['outputs'] == []
        for answer in answers:
            # The setup must build Takes, so it necessarily contains Exercise 2's CREATE TABLE (and says so).
            if cell['id'] == 'setup' and answer == answers[list(CONTRACT).index('e2-ddl')]:
                continue
            assert answer not in text, f"reference SQL leaked into {cell['id']}"
        for leak in ['Reference explanation', 'Optional practice answers', 'Discussion notes', 'Ana, Ana, Chen, Chen',
                     'misses PH101', '44 / 12', 'CELLBREAK', '<!--', '<sub>', '<svg']:
            assert leak not in text, f"{leak!r} leaked into {cell['id']}"
    markdown = '\n'.join(source(c) for c in notebook['cells'] if c['cell_type'] == 'markdown')
    assert "π\\[sname\\](Student ⋈ Takes ⋈ σ\\[dept = 'CS'\\](Course))" in markdown, 'RA subscripts must use escaped brackets'
    assert re.search(r'(?<!\\)\]\(', re.sub(r'`[^`]*`', '', markdown).replace('](https://', '')) is None, 'an unescaped ](…) would render as a link'
    assert '| sid | sname | major |' in markdown and '| 6 | Fay | NULL |' in markdown, 'practice tables missing'
    assert 'complete schema and data as SQL' not in markdown, 'web-only seed block leaked'
    for label in ['Exercise 1 · relational algebra to SQL', 'Exercise 4 · diagnose and fix']:
        assert label in source(cells['exercises']), 'core-path label lost: ' + label


def run_python(cells):
    def run(code, namespace):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            exec(compile(code, 'notebook-cell', 'exec'), namespace)
        return out.getvalue()

    namespace = {}
    print(run(source(cells['setup']), namespace).strip())
    assert 'Intro to Programming' in run(source(cells['setup-try']), namespace)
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
                assert out.rstrip().endswith('OK: matches the expected rows.') or 'OK:' in out
        print(f'PASS Recitation 6 python {task}: starter fails, reference passes'
              + (f', {len(cases) - 2} wrong answer(s) rejected' if len(cases) > 2 else ''))


# SHA-1 published by Maven Central for the pinned driver jar.
JAR_SHA1 = '47e21dd53efe1524fe0df6965cb65003ffe17172'


def jar():
    group, artifact, version = SQLITE_JDBC.split(':')
    path = JARS / f'{artifact}-{version}.jar'
    if not path.exists():
        JARS.mkdir(parents=True, exist_ok=True)
        url = f'https://repo1.maven.org/maven2/{group.replace(".", "/")}/{artifact}/{version}/{path.name}'
        subprocess.run(['curl', '-sSfL', '-o', str(path), url], check=True)
    if hashlib.sha1(path.read_bytes()).hexdigest() != JAR_SHA1:
        path.unlink()
        raise SystemExit('sqlite-jdbc jar checksum mismatch; removed it')
    return path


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
    main = '\n'.join(imports) + f'''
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
    public static void main(String[] args) {{
{statements}
{source(cells['setup-try'])}
{chr(10).join(calls)}
        if (failures > 0) throw new AssertionError(failures + " Java case(s) failed");
    }}
}}
'''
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
    assert 'Practice database helpers ready' in run.stdout and 'Intro to Programming' in run.stdout
    print(f'PASS Recitation 6 java (javac + sqlite-jdbc, not IJava): {sum(l.startswith("PASS") for l in lines)} cases '
          '(starters fail, references pass, wrong answers rejected)')


def run_live():
    """Execute both notebooks in their real kernels, with each starter replaced by its reference."""
    import nbformat
    from nbclient import NotebookClient
    for lang, label, kernel in [('py', 'python', 'cs301-python'), ('java', 'java', 'java')]:
        notebook = nbformat.read(ROOT / f'site/notebooks/recitation6-{label}.ipynb', as_version=4)
        for cell in notebook.cells:
            task = cell.get('id', '').removesuffix('-stub')
            if cell.get('id', '').endswith('-stub') and task in CONTRACT:
                cell.source = stub_cell(task, lang, CONTRACT[task], 'solution')
        NotebookClient(notebook, kernel_name=kernel, timeout=600, allow_errors=False).execute()
        okays = sum('OK:' in ''.join(o.get('text', '') for o in c.get('outputs', [])) for c in notebook.cells)
        assert okays == len(CONTRACT), f'{label}: {okays} OK outputs, expected {len(CONTRACT)}'
        print(f'PASS Recitation 6 {label} notebook executed live in the {kernel} kernel: {okays} checks OK')


def main():
    build_recitation6()
    for label, lang in [('python', 'py'), ('java', 'java')]:
        notebook, cells = load(label)
        check_structure(notebook, cells, lang)
        print(f'PASS Recitation 6 {label} notebook structure, generated cells, and no answer leaks')
        if lang == 'py':
            run_python(cells)
        else:
            run_java(cells)
    if '--live' in sys.argv:
        run_live()
    print('ALL RECITATION 6 NOTEBOOK CHECKS PASSED')


if __name__ == '__main__':
    main()
