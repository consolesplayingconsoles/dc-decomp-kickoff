#!/usr/bin/env python3
"""The consistency report goes to its end when a file's functions were built by more than one compiler
(scripts/tools/common/consistency.py, other_compiler). Asking for such a file's compiler ends a build or a check; the
report is what a person reads to see the repo whole, so it prints the file as one more line and its count. No game data,
no compiler. Stdlib only.

    ends       the report prints its last line, the count, with a mixed file in the repo
    line       each proved function of that file is printed as `other compiler`, saying its file has more than one
    once       the question is asked once for a file, however many entries it has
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
import toolpath  # noqa: E402,F401
import equiv  # noqa: E402

CONSISTENCY = os.path.join(TOOLS, 'common', 'consistency.py')


class MixedFile(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='consistency_mixed')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        for d in ('src', 'tests/gen_a', 'state'):
            os.makedirs(d)
        was = os.environ.pop('SDK_PATH', None)
        if was is not None:
            self.addCleanup(os.environ.__setitem__, 'SDK_PATH', was)
        with open('functions.txt', 'w') as f:
            f.write('F 8c010000 16 f\nF 8c020000 16 g\n')
        with open('src/gen_a.c', 'w') as f:
            f.write('int f(void)\n{\n    return 1;\n}\nint g(void)\n{\n    return 2;\n}\n')
        for n in 'fg':
            with open('tests/gen_a/%s.json' % n, 'w') as f:
                f.write('[]\n')
        with open('tests/equivalent.txt', 'w') as f:
            f.write('f\ng\n')
        with open('compiler_scan.txt', 'w') as f:
            f.write('default game shc 5.1r13\ndefault sdk shc 5.1r13\n')
        line = equiv.proved_with('src/gen_a.c')              # written while the repo had its defaults alone
        equiv.write_evidence({'f': (0x8C010000, 16, 'src/gen_a.c', {'dev': 2}, [line]),
                              'g': (0x8C020000, 16, 'src/gen_a.c', {'dev': 2}, [line])}, set())
        with open('compiler_scan.txt', 'a') as f:
            f.write('8c010000 8c010010 codewarrior r9\n')    # then f turns out to be CodeWarrior's

    def report(self):
        r = subprocess.run([sys.executable, CONSISTENCY], cwd=self.repo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=120)
        return r.stdout

    def test_the_report_goes_to_its_end(self):
        out = self.report()
        self.assertRegex(out.strip().splitlines()[-1], r'^(consistent|\d+ out of step)$', out)

    def test_each_function_of_the_file_is_printed(self):
        out = self.report()
        for n in 'fg':
            self.assertRegex(out, r'(?m)^other compiler: %s in src/gen_a\.c was .* and is built by more than one compiler now' % n)

    def test_the_file_is_asked_about_once(self):
        sys.path.insert(0, os.path.join(TOOLS, 'common'))
        import consistency
        asked = []
        real = equiv.proved_with
        equiv.proved_with = lambda path, said=True: asked.append(path) or real(path, said=said)
        self.addCleanup(setattr, equiv, 'proved_with', real)
        rows = consistency.other_compiler()
        self.assertEqual(asked, ['src/gen_a.c'])
        self.assertEqual(sorted(r[0] for r in rows), ['f', 'g'])


if __name__ == '__main__':
    unittest.main()
