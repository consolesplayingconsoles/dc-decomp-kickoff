#!/usr/bin/env python3
"""consistency.py lists every caller protocheck finds short (scripts/tools/common/consistency.py). No game data, no compiler. Stdlib
only.

A callee whose argument list grows leaves short callers. `short call`, whose generated C --fix drops, takes only a missing integer
register the original sets: a missing stack word or float was reported by protocheck.py and was on no list of consistency's. They are
listed now, one line each, and nothing more is dropped.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(os.path.dirname(HERE), 'scripts', 'tools', 'common', 'consistency.py')

FILES = {
    'gen_add': 'int add(int a4, int a5, int a6, int a7, int a8)\n{\n    return a4 + a5 + a6 + a7 + a8;\n}\n'
               'int scale(int a4, float f4)\n{\n    return a4 * f4;\n}\n',
    'gen_five': 'int add(int, int, int, int);\nint fifth(void)\n{\n    return add(1, 2, 3, 4);\n}\n',
    'gen_float': 'int scale(int);\nint floating(void)\n{\n    return scale(2);\n}\nint other(void)\n{\n    return 0;\n}\n',
    'gen_none': 'int bare(void)\n{\n    return add(1);\n}\n',
    'gen_full': 'int scale(int, float);\nint full(void)\n{\n    return scale(2, 1.0f);\n}\n',
}


class TestListed(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.repo, True)
        for d in ('src', 'state', 'tests'):
            os.makedirs(os.path.join(self.repo, d))
        for stem, text in FILES.items():
            with open(os.path.join(self.repo, 'src', stem + '.c'), 'w') as f:
                f.write(text)
        names = ['add', 'scale', 'fifth', 'floating', 'other', 'bare', 'full']
        with open(os.path.join(self.repo, 'functions.txt'), 'w') as f:
            f.write(''.join('F %08x 16 %s\n' % (0x8C010000 + 32 * i, n) for i, n in enumerate(names)))

    def run_tool(self, *args):
        return subprocess.run([sys.executable, TOOL] + list(args), cwd=self.repo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              universal_newlines=True, timeout=120).stdout

    def listed(self, out):
        return sorted(l.split()[2] for l in out.splitlines() if l.startswith('short, listed:'))

    def test_every_short_caller_is_listed_and_only_those(self):
        out = self.run_tool()
        self.assertEqual(self.listed(out), ['bare', 'fifth', 'floating'], out)
        self.assertIn('short, listed: fifth calls add in src/gen_five.c', out)

    def test_listed_callers_are_not_dropped_for_being_short(self):
        out = self.run_tool('--fix')
        self.assertNotIn('with fewer arguments than it takes', out)


if __name__ == '__main__':
    unittest.main()
