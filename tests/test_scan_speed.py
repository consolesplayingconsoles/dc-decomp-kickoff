#!/usr/bin/env python3
"""A check over a few thousand functions does not pay once per function for what it can do once (tools/5-generated/gen_equiv/gen_core.py,
tools/common/consistency.py, tools/8-build/protocheck.py). consistency.py ran so long that it was skipped. No game data. Stdlib only.

The code a function reads at its entry is disassembled without starting a process; the C files are listed a few times in a report, not
once for each function; a definition's short callers are the same with the files that never mention it left unsearched.
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
sys.path.insert(0, TOOLS)
import toolpath  # noqa: E402,F401
import consistency  # noqa: E402
import layout  # noqa: E402
import protocheck  # noqa: E402


class Repo(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        self.repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.repo, True)
        for d in ('src', 'state', 'tests'):
            os.makedirs(os.path.join(self.repo, d))
        os.chdir(self.repo)

    def write(self, path, text):
        with open(path, 'w') as f:
            f.write(text)


class TestSpeed(Repo):
    def test_entry_reads_starts_no_process(self):
        with open('1ST_READ.BIN', 'wb') as f:
            f.write(struct.pack('<4H', 0x6043, 0x000B, 0x305C, 0x0009))     # mov r4,r0; rts; add r5,r0
        self.write('BASE', '8c010000\n')
        self.write('functions.txt', 'F 8c010000 6 f_speed\n')
        import gen_core                                                     # reads the executable as it is imported
        with mock.patch.object(subprocess, 'run', side_effect=AssertionError('a process was started')):
            self.assertEqual(gen_core.entry_reads('f_speed'), frozenset({'r4', 'r5'}))

    def test_the_files_are_not_listed_once_per_function(self):
        names = ['f%d' % i for i in range(50)]
        self.write('src/gen_a.c', ''.join('int %s(int a4)\n{\n    return a4;\n}\n' % n for n in names))
        self.write('functions.txt', ''.join('F %08x 16 %s\n' % (0x8C010000 + 16 * i, n) for i, n in enumerate(names)))
        with mock.patch.object(layout, 'c_files', side_effect=layout.c_files) as listed:
            consistency.survey()
        self.assertLess(listed.call_count, 8)

    def test_short_callers_are_found_in_the_files_that_mention_the_callee(self):
        self.write('src/gen_a.c', 'int add(int a4, int a5)\n{\n    return a4 + a5;\n}\n')
        self.write('src/gen_b.c', 'int caller(void)\n{\n    return add(1);\n}\n')
        self.write('src/gen_c.c', 'int other(void)\n{\n    return 0;\n}\n')
        self.assertEqual(protocheck.scan_undeclared('src'), [('add', 'src/gen_b.c', 1, 1, 2)])
        self.assertEqual([x[:2] for x in protocheck._lost_undeclared('src')], [('caller', 'src/gen_b.c')])


class TestDiscoverRounds(Repo):
    """boundaries.py: a round's plan does not walk every entry for every candidate, and each round says what it did."""
    TOOL = os.path.join(TOOLS, 'common', 'boundaries.py')

    def run_tool(self, *args):
        return subprocess.run([sys.executable, self.TOOL] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True, timeout=30)

    def executable(self, functions):
        with open('1ST_READ.BIN', 'wb') as f:
            f.write(struct.pack('<4H', 0x000B, 0x0009, 0x0009, 0x0009) * functions)     # rts; nop, then padding
        self.write('BASE', '8c010000\n')

    def test_many_candidates_on_many_entries(self):
        self.executable(8000)
        self.write('functions.txt', ''.join('F %08x 4 f%d\n' % (0x8C010000 + 8 * i, i) for i in range(8000)))
        self.write('candidates.txt', ''.join('%08x\n' % (0x0C010004 + 8 * i) for i in range(7000, 7400)))
        out = self.run_tool('candidates.txt').stdout              # 400 candidates near the end: within the 30 s of run_tool
        self.assertIn('0 entries cut', out)
        self.assertIn('f7000', out)

    def test_each_round_is_reported(self):
        self.executable(4)
        self.write('functions.txt', 'F 8c010000 4 f0\n')
        out = self.run_tool('--discover', '--apply').stdout
        for line in ('round 1: 1 functions listed, discovering', 'round 1: judging 0 candidates', 'round 1: 0 function(s) added'):
            self.assertIn(line, out)


if __name__ == '__main__':
    unittest.main()
