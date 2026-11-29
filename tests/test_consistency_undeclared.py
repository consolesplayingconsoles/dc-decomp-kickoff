#!/usr/bin/env python3
"""Callers with no declaration, or a wrong `(...)` one, are on the list of callers to write again (scripts/tools/8-build/protocheck.py
scan_lost, which scripts/tools/common/consistency.py reads as `short call`). No game data, no compiler: the original's call sites and
reads are given. Stdlib only.

A callee that gains an argument leaves its callers short. Those with a short prototype were listed for rewriting; those with none, or
with `(int, ...)`, were not. The condition is the same: the original writes the missing register before every such call and the
callee's C uses the parameter.
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')

ADD = 'int add(int a4, int a5)\n{\n    return a4 + a5;\n}\n'
SHORT = 'int one(void)\n{\n    return add(1);\n}\n'
FULL = 'int two(void)\n{\n    return add(1, 2);\n}\n'


class TestLost(unittest.TestCase):
    def setUp(self):
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        sys.path[:0] = [os.path.join(TOOLS, '8-build'), TOOLS]
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def lost(self, callers, definition=ADD, written=('r4', 'r5'), reads=('r4', 'r5')):
        for name, text in (('add', definition), ('call', callers)):
            with open(os.path.join(self.tmp, name + '.c'), 'w') as f:
                f.write(text)
        import toolpath  # noqa: F401
        import protocheck
        out = protocheck.scan_lost(self.tmp, sites_of=lambda c: [('add', set(written))], reads_of=lambda n: frozenset(reads))
        return [(c, os.path.basename(f), n, regs) for c, f, n, regs in out]

    def test_no_declaration(self):
        self.assertEqual(self.lost(SHORT), [('one', 'call.c', 'add', ['r5'])])

    def test_wrong_variadic_declaration(self):
        self.assertEqual(self.lost('int add(int, ...);\n' + SHORT), [('one', 'call.c', 'add', ['r5'])])

    def test_only_the_short_caller_of_the_file(self):
        self.assertEqual(self.lost(SHORT + FULL), [('one', 'call.c', 'add', ['r5'])])

    def test_original_did_not_give_the_register(self):
        self.assertEqual(self.lost(SHORT, written=('r4',)), [])

    def test_callee_does_not_use_the_parameter(self):
        self.assertEqual(self.lost(SHORT, definition='int add(int a4, int a5)\n{\n    return a4;\n}\n'), [])

    def test_callee_does_not_read_the_register(self):
        self.assertEqual(self.lost(SHORT, reads=('r4',)), [])

    def test_missing_float_is_not_an_integer_register(self):
        d = 'int add(int a4, float f4)\n{\n    return a4 + (int)f4;\n}\n'
        self.assertEqual(self.lost(SHORT, definition=d), [])


if __name__ == '__main__':
    unittest.main()
