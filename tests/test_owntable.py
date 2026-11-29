#!/usr/bin/env python3
"""C that calls what it reads from inside its own function does not pass and is listed (scripts/tools/common/consistency.py
calls_own_table, used by scripts/tools/sim/equiv.py). No game data, no compiler. Stdlib only.

A jump table read into another register was once written as a call through the function's own table. The check passed it: the call
is answered the same way on both sides.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
A, SIZE = 0x8C010000, 0x80


def c(*body):
    return 'int f(int a4)\n{\n    int t0;\n    int t1;\n    ' + '\n    '.join(body) + '\n    return 0;\n}\n'


FROM_TABLE = c('t0 = *(int *)((a4 << 2) + 0x8C010020);', '((int (*)(int))(t0))(a4);')


class TestOwnTable(unittest.TestCase):
    def setUp(self):
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        sys.path[:0] = [TOOLS]
        import toolpath  # noqa: F401
        import consistency
        self.found = lambda text: consistency.calls_own_table(text, 'f', A, SIZE)

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def test_value_read_from_the_function_and_called(self):
        for text in (FROM_TABLE,
                     c('t1 = (a4 << 2) + 0x0C010020;', 't0 = *(int *)t1;', '((int (*)(int))t0)(a4);'),
                     c('((void (*)(void))(*(int *)(0xAC010020 + a4)))();')):
            self.assertTrue(self.found(text), text)

    def test_other_calls_and_reads_stay(self):
        for text in (c('t0 = *(int *)0x8C010020;', 'return t0;'),                              # a constant read, not called
                     c('t0 = *(int *)((a4 << 2) + 0x8C200000);', '((int (*)(int))(t0))(a4);'),       # another table
                     c('t0 = 0x8C010020;', '((int (*)(int))(t0))(a4);'),                                # not read: calls_itself's case
                     c('t0 = *(int *)0x8C010020;', 't0 = *(int *)a4;', '((int (*)(int))(t0))(a4);')):   # set again from elsewhere
            self.assertFalse(self.found(text), text)

    def test_consistency_lists_it(self):
        for stem, dropped in (('gen_f', True), ('hand', False)):
            tmp = tempfile.mkdtemp()
            self.addCleanup(shutil.rmtree, tmp, True)
            for d in ('src', 'state', 'tests'):
                os.makedirs(os.path.join(tmp, d))
            with open(os.path.join(tmp, 'functions.txt'), 'w') as f:
                f.write('F %08x %d f\n' % (A, SIZE))
            with open(os.path.join(tmp, 'src', stem + '.c'), 'w') as f:
                f.write(FROM_TABLE)
            out = subprocess.run([sys.executable, os.path.join(TOOLS, 'common', 'consistency.py')], cwd=tmp, capture_output=True,
                                 text=True, timeout=120).stdout
            self.assertIn('own table: f calls what it reads from inside itself', out)
            stale = next(l for l in out.splitlines() if l.startswith('stale size'))
            self.assertEqual(stale.split()[2], '1' if dropped else '0', out)


if __name__ == '__main__':
    unittest.main()
