#!/usr/bin/env python3
"""A word loaded on its own right before a call, never passed (scripts/tools/8-build/protocheck.py scan_discarded). No game data, no
compiler. Stdlib only.

Power Stone 2 FUN_0c013848: the generator wrote `*(volatile int *)0xC309BDC;` and then `FUN_0c187cac(a, 0, 0, 0, b);`. The original
pushed that word for the call, the callee's sixth argument; the call was declared with five.
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')


def function(body):
    return 'int f(int, int, int, int, int);\nint caller(int a4)\n{\n    ' + '\n    '.join(body) + '\n    return 0;\n}\n'


class TestDiscarded(unittest.TestCase):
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

    def found(self, *body):
        with open(os.path.join(self.tmp, 'call.c'), 'w') as f:
            f.write(function(body))
        import toolpath  # noqa: F401
        import protocheck
        return [(n, os.path.basename(f), callee, words) for n, f, callee, words in protocheck.scan_discarded(self.tmp)]

    def test_load_before_a_call_with_four_register_arguments(self):
        self.assertEqual(self.found('*(volatile int *)0xC309BDC;', 'f(0xC30AF7E, 0x0, 0x0, 0x0, 0xC1A5C50);'),
                         [('caller', 'call.c', 'f', 1)])

    def test_other_width_assigned_result_and_two_loads(self):
        self.assertEqual(self.found('*(volatile signed char *)0xC30A3F0;', '*(volatile int *)(a4 + 4);', 'a4 = f(a4, 1, 2, 3);'),
                         [('caller', 'call.c', 'f', 2)])

    def test_passed_word_is_not_listed(self):
        self.assertEqual(self.found('f(1, 0, 0, 0, 2, *(volatile int *)0xC309BDC);'), [])

    def test_call_with_room_in_the_registers_is_not_listed(self):
        self.assertEqual(self.found('*(volatile int *)0xC309BDC;', 'f(1, 2, 3);'), [])

    def test_load_not_followed_by_a_call_is_not_listed(self):
        self.assertEqual(self.found('*(volatile int *)0xC309BDC;', 'a4 = 1;', 'f(1, 2, 3, 4);'), [])
        self.assertEqual(self.found('*(volatile int *)0xC309BDC;', 'if (a4 && a4 && a4 && a4) { a4 = 0; }'), [])
        self.assertEqual(self.found('*(volatile int *)0xC309BDC = 1;', 'f(1, 2, 3, 4);'), [])


if __name__ == '__main__':
    unittest.main()
