#!/usr/bin/env python3
"""A pass holds for the compiler that produced it: the check records it, and a later change is reported.

    line       scripts/tools/sim/equiv.py, proved_with: the line of a function's entry in docs/equivalent.md that says what
               compiled its file: the compiler and release its header, its range or the repo's default names, and the flags
    entry      write_evidence keeps that line in the entry
    report     scripts/tools/common/consistency.py: a function whose entry was written with one compiler and whose file is
               compiled with another now is printed (`other compiler`), not counted and not dropped: it keeps its pass.
               An entry without the line (written before the line existed) is not reported, and one
               written before the repo named its default ("the repo's `shc`") is compared by its flags

No game data, no compiler. Stdlib only.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
sys.path.insert(0, TOOLS)
import toolpath  # noqa: E402,F401  (every tools folder on the import path)
import equiv  # noqa: E402

CONSISTENCY = os.path.join(TOOLS, 'common', 'consistency.py')


class Repo(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='equiv_proved_with')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        for d in ('src', 'tests/u', 'state'):
            os.makedirs(d)
        was = os.environ.pop('SDK_PATH', None)
        if was is not None:
            self.addCleanup(os.environ.__setitem__, 'SDK_PATH', was)
        with open('functions.txt', 'w') as f:
            f.write('F 8c010000 64 f\n')
        with open('compiler_scan.txt', 'w') as f:
            f.write('default game shc 5.1r13\ndefault sdk shc 5.1r13\n')
        with open('tests/u/f.json', 'w') as f:
            f.write('[]\n')
        with open('tests/equivalent.txt', 'w') as f:
            f.write('f\n')

    def unit(self, words=''):
        with open('src/u.c', 'w') as f:
            f.write('/* @unit 0C010000-0C010040%s */\nint f(void) { return 1; }\n' % (' ' + words if words else ''))
        return 'src/u.c'

    def entry(self, line):
        equiv.write_evidence({'f': (0x8C010000, 64, 'src/u.c', {'dev': 2}, [line])}, set())

    def consistency(self):
        r = subprocess.run([sys.executable, CONSISTENCY], cwd=self.repo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=120)
        return r.stdout


class Line(Repo):
    def test_a_plain_file_names_the_repos_default_and_the_flags(self):
        self.assertEqual(equiv.proved_with(self.unit()), "compiled with `shc` 5.1r13, `%s`" % equiv.FLAGS)

    def test_the_line_is_the_repos_default_whatever_compiler_the_sdk_at_hand_holds(self):
        os.makedirs('sdk/bin')
        with open('sdk/bin/SHC.EXE', 'wb') as f:
            f.write(b'SH SERIES C/C++ Compiler Ver. 9.9(Release11)')
        os.environ['SDK_PATH'] = os.path.join(self.repo, 'sdk')
        self.addCleanup(os.environ.pop, 'SDK_PATH', None)
        self.assertEqual(equiv.proved_with(self.unit()), "compiled with `shc` 5.1r13, `%s`" % equiv.FLAGS)

    def test_a_release_named_by_the_header_is_the_release(self):
        self.assertTrue(equiv.proved_with(self.unit('@shc 5.0r26')).startswith('compiled with `shc` 5.0r26, `'))

    def test_the_entry_keeps_the_line(self):
        self.entry(equiv.proved_with(self.unit()))
        self.assertIn("- compiled with `shc` 5.1r13, `%s`\n" % equiv.FLAGS, open('docs/equivalent.md').read())


class Report(Repo):
    def test_the_same_compiler_is_not_reported(self):
        self.entry(equiv.proved_with(self.unit()))
        self.assertNotIn('other compiler', self.consistency())

    def test_an_entry_written_before_the_repo_named_its_default_is_not_a_difference(self):
        self.unit()
        for line in ("compiled with the repo's `shc` (9.9r11), `%s`", "compiled with the repo's `shc`, `%s`"):
            self.entry(line % equiv.FLAGS)
            self.assertNotIn('other compiler', self.consistency())

    def test_such_an_entry_with_other_flags_is_reported(self):
        self.unit()
        self.entry("compiled with the repo's `shc` (9.9r11), `-cpu=sh4 -speed`")
        self.assertIn('other compiler: f in src/u.c', self.consistency())

    def test_a_range_changed_afterwards_is_reported_and_the_pass_stays(self):
        self.entry(equiv.proved_with(self.unit()))
        with open('compiler_scan.txt', 'a') as f:
            f.write('8c010000 8c020000 shc 5.1r04 -round=zero\n')
        out = self.consistency()
        self.assertIn('other compiler: f in src/u.c', out)
        self.assertIn('5.1r04', out)
        self.assertEqual(open('tests/equivalent.txt').read(), 'f\n')
        self.assertIn('### f ', open('docs/equivalent.md').read())

    def test_an_entry_without_the_line_is_not_reported(self):
        self.unit('@shc 5.0r26')
        self.entry('the cases run 80% of its instructions')
        self.assertNotIn('other compiler', self.consistency())


if __name__ == '__main__':
    unittest.main()
