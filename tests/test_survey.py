#!/usr/bin/env python3
"""What today's generator would write differently from a project's generated C (scripts/tools/9-runtime/survey.py). No game data, no
compiler: synthetic machine code, and the compile step is a stand-in. Stdlib only.

A generator fix reaches no function already written. The survey lists the functions to look at again; it changes nothing in the
project, and its only output is stdout and build/survey/.
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
B = 0x8C010000
RTS, NOP, PUSH_PR, POP_PR = 0x000B, 0x0009, 0x4F22, 0x4F26
CALLER, CALLEE, ADDER, ODD = 0, 0x40, 0x60, 0x80


def image():
    img = bytearray(b'\x09\x00' * 0x80)

    def put(o, *ws):
        img[o:o + 2 * len(ws)] = b''.join(struct.pack('<H', w) for w in ws)

    bsr = 0xB000 | ((CALLEE - (CALLER + 4 + 4)) // 2)
    put(CALLER, PUSH_PR, 0xE407, bsr, NOP, POP_PR, RTS, NOP)      # callee(7)
    put(CALLEE, 0x6043, RTS, NOP)                                 # return a4
    put(ADDER, 0x6043, 0x7005, RTS, NOP)                          # return a4 + 5
    put(ODD, 0xFFFD, RTS, NOP)                                    # an instruction the generator does not read
    return bytes(img)


FUNCTIONS = ''.join('F %08x %d %s\n' % (B + o, n, name) for o, n, name in
                    ((CALLER, 14, 'caller'), (CALLEE, 6, 'callee'), (ADDER, 8, 'adder'), (ODD, 6, 'odd')))

# the generator's own text for the named functions, written to src/gen_a.c as a run writes a batch
GENERATE = '''import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools']
import toolpath, survey
survey.setup()
items = []
for name in sys.argv[1:]:
    text, protos = next(survey.candidates(name))
    items.append((name, text, None, protos))
open('src/gen_a.c', 'w').write(survey.unit(items))
'''

# survey.main with the compiler's step replaced: "compiled code" is the text without its spaces, or one constant (all the same)
SURVEY = '''import os, re, sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools']
import toolpath, equiv, survey
def compile_link(cfile, defines):
    text = open(cfile).read()
    name = re.search(r'/\\* survey (\\w+) \\*/', text).group(1)
    same = os.environ.get('SAME_CODE')
    body = text[re.search(r'^[\\w \\*]+\\b%s\\s*\\([^;{]*\\)\\s*\\{' % name, text, re.M).start():]
    return (b'x' if same else re.sub(r'\\s', '', body).encode()), {'_' + name: equiv.SCRATCH}
equiv.compile_link = compile_link
equiv.sdk_env = lambda: ('/nowhere', '.')
survey.main(sys.argv[1:])
'''


class Repo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(self.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        for d in ('src', 'docs', 'tests', 'state'):
            os.makedirs(os.path.join(self.tmp, d))
        self.write('1ST_READ.BIN', image())
        self.write('BASE', b'%08X\n' % B)
        self.write('functions.txt', FUNCTIONS.encode())
        self.write('generate.py', GENERATE.encode())
        self.write('run.py', SURVEY.encode())
        self.py('generate.py', 'caller', 'adder')

    def write(self, name, data):
        with open(os.path.join(self.tmp, name), 'wb') as f:
            f.write(data)

    def read(self, name):
        with open(os.path.join(self.tmp, name)) as f:
            return f.read()

    def py(self, *args, **env):
        r = subprocess.run([sys.executable] + list(args), cwd=self.tmp, capture_output=True, text=True, timeout=300,
                           env=dict(os.environ, **env))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def edit(self, old, new):
        text = self.read(os.path.join('src', 'gen_a.c'))
        self.assertIn(old, text)
        self.write(os.path.join('src', 'gen_a.c'), text.replace(old, new).encode())

    def survey(self, *args, **env):
        out = self.py('run.py', '--jobs', '2', *args, **env)
        counts = {}
        for line in self.read(os.path.join('build', 'survey', 'report.txt')).splitlines():
            if line.startswith('  ') and line.split()[-1].isdigit():
                counts[' '.join(line.split()[:-1])] = int(line.split()[-1])
        return counts, out

    def tree(self):
        got = {}
        for d, dirs, files in os.walk(self.tmp):
            if os.path.relpath(d, self.tmp) == os.path.join('build', 'survey'):
                dirs[:] = []
                continue
            for x in dirs + files:
                p = os.path.join(d, x)
                got[os.path.relpath(p, self.tmp)] = None if os.path.isdir(p) else (os.path.getmtime(p), os.path.getsize(p))
        got.pop('build', None)
        got.pop(os.path.join('build', 'survey'), None)
        return got


class TestSurvey(Repo):
    def test_freshly_generated_c_is_the_same(self):
        counts, out = self.survey()
        self.assertEqual(counts['same'], 2, out)
        self.assertEqual(counts.get('differs: calls', 0) + counts.get('differs: code', 0), 0, out)

    def test_other_temporary_names_are_the_same(self):
        self.write('peek.py', b"import sys\nsys.dont_write_bytecode = True\nsys.path[:0] = ['tools']\nimport toolpath, survey\n"
                              b"n = survey.normal\nprint(n('t3 = a4; t7 = t3;') == n('t0 = a4; t1 = t0;'))\n"
                              b"print(n('t3 = a4; t7 = t3;') == n('t0 = a4; t1 = t1;'))\n")
        self.assertEqual(self.py('peek.py').split(), ['True', 'False'])

    def test_a_call_written_otherwise_is_listed_as_calls(self):
        self.edit('callee(0x7)', 'callee()')
        counts, out = self.survey()
        self.assertEqual(counts['differs: calls'], 1, out)
        self.assertRegex(out, r'caller\b.*callee')

    def test_other_code_is_listed_as_code(self):
        self.edit('0x5', '0x6')
        counts, out = self.survey()
        self.assertEqual(counts['differs: code'], 1, out)

    def test_other_text_with_the_same_compiled_code(self):
        self.edit('0x5', '0x6')
        counts, out = self.survey(SAME_CODE='1')
        self.assertEqual(counts['same compiled code'], 1, out)

    def test_what_is_not_generated_or_not_readable_is_counted(self):
        self.write(os.path.join('src', 'mine.c'), b'int callee(int a4)\n{\n    return a4;\n}\n')
        self.write(os.path.join('src', 'gen_b.c'), b'void odd(void)\n{\n}\n')
        counts, out = self.survey()
        self.assertEqual((counts['hand-written'], counts['not surveyed']), (1, 1), out)
        total = counts.pop('functions with C')
        self.assertEqual(sum(counts.values()), total, out)

    def test_nothing_outside_build_survey_changes(self):
        self.edit('callee(0x7)', 'callee()')
        shutil.rmtree(os.path.join(self.tmp, 'state'))
        before = self.tree()
        self.survey()
        self.assertEqual(self.tree(), before)

    def test_the_output_says_where_the_report_is(self):
        counts, out = self.survey()
        self.assertEqual(out.strip().splitlines()[-1], 'report: build/survey/report.txt')

    def test_one_function_shows_the_new_c(self):
        self.edit('callee(0x7)', 'callee()')
        counts, out = self.survey('caller')
        self.assertEqual(counts['functions with C'], 1, out)
        self.assertIn('callee(0x7)', out)
        self.assertIn('callee(0x7)', self.read(os.path.join('build', 'survey', 'report.txt')))
        self.assertNotIn('callee(0x7)', self.read(os.path.join('src', 'gen_a.c')))

    def test_a_function_does_not_see_its_own_definition(self):
        self.write('peek.py', b"import sys\nsys.dont_write_bytecode = True\nsys.path[:0] = ['tools']\nimport toolpath, survey, gen_core\n"
                              b"survey.setup()\nprint(gen_core.def_arity('caller'))\nsurvey.hide('caller')\nprint(gen_core.def_arity('caller'))\n")
        first, second = self.py('peek.py').split('\n')[:2]
        self.assertNotEqual(first, 'None')
        self.assertEqual(second, 'None')


if __name__ == '__main__':
    unittest.main()
