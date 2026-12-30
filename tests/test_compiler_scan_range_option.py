#!/usr/bin/env python3
"""A unit header with an option and no release, in a range another compiler than SHC built (scripts/tools/common/compiler_scan.py):
the option goes to that compiler. SHC is not run in its place, by the build or by the check.

No game data, no compiler. Stdlib only.
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401
import compiler_scan  # noqa: E402


class Temp(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)

    def write(self, path, text):
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        with open(path, 'w') as f:
            f.write(text)


class Range(Temp):
    def setUp(self):
        super().setUp()
        self.write('compiler_scan.txt', '0c010000 0c020000 codewarrior r9 -O4\ndefault game shc 5.1r13\ndefault sdk shc 5.1r13\n')
        self.write('src/u.c', '/* @unit 0C010000-0C010040 -inline off */\nint f(void) { return 1; }\n')

    def test_an_option_in_the_header_goes_to_the_ranges_compiler(self):
        said = compiler_scan.candidates(0x0C010000, 'src/u.c', ['-cpu=sh4'])
        self.assertEqual([(c['compiler'], c['release'], c['flags']) for c in said],
                         [('codewarrior', 'r9', ['-O4', '-inline', 'off'])])

    def test_the_build_and_the_check_get_the_same(self):
        said = compiler_scan.settled('src/u.c', ['-cpu=sh4'])
        self.assertEqual((said['compiler'], said['release']), ('codewarrior', 'r9'))


if __name__ == '__main__':
    unittest.main()
