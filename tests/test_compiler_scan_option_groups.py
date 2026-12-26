#!/usr/bin/env python3
"""Functions whose ranges differ only in an option go to separate files (scripts/tools/common/compiler_scan.py, by_compiler).

A tool about to write functions to C files writes one file per group, and a file of functions said to be compiled in two
ways is refused by settled(). The two must agree for every option, one with no `=` in it (-nosize) included, with or
without the build's own flags given to by_compiler.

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

BUILD = ['-cpu=sh4', '-size']


class OptionGroups(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        os.mkdir('src')
        with open('compiler_scan.txt', 'w') as f:
            f.write('8c010000 8c020000 shc 5.1r13 -nosize\ndefault game shc 5.1r13\n')
        with open('functions.txt', 'w') as f:
            f.write('F 8c010000 16 fast_one\nF 8c010010 16 fast_two\nF 8c040000 16 plain_one\nF 8c040010 16 plain_two\n')

    def test_an_option_with_no_value_separates_two_functions(self):
        self.assertEqual(compiler_scan.by_compiler(['fast_one', 'plain_one', 'fast_two', 'plain_two']),
                         [['fast_one', 'fast_two'], ['plain_one', 'plain_two']])

    def test_every_group_is_a_file_the_check_takes(self):
        for i, names in enumerate(compiler_scan.by_compiler(['fast_one', 'plain_one', 'fast_two'])):
            path = 'src/gen_%d.c' % i
            with open(path, 'w') as f:
                f.write(''.join('int %s(int a)\n{\n    return a;\n}\n' % n for n in names))
            self.assertEqual('-size' in compiler_scan.settled(path, BUILD)['flags'], names[0] == 'plain_one', names)


if __name__ == '__main__':
    unittest.main()
