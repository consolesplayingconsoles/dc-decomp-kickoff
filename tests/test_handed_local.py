#!/usr/bin/env python3
"""An address kept in a local and handed on later counts as handed on (scripts/tools/8-build/mbuild.py passed_values). No game data,
no compiler. Stdlib only.

The build's unlisted-routine check looks at the addresses the C hands on. `t5 = 0xC057824;` followed by `f(t5);` was not one, so a
callback passed that way was not checked. A number only put in a local, or overwritten before it is used, still hands nothing on
(number tables read that way decode as code).
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
V = 0x0C057824


class TestHandedLocal(unittest.TestCase):
    def setUp(self):
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        sys.path[:0] = [os.path.join(TOOLS, '8-build'), TOOLS]

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def passed(self, *body):
        import toolpath  # noqa: F401
        import mbuild
        return mbuild.passed_values('void g(int a4)\n{\n    ' + '\n    '.join(body) + '\n}\n')

    def test_passed_to_a_call(self):
        for use in ('f(t5);', 'f(1, t5, 2);', 'r = f((int)t5);'):
            self.assertEqual(self.passed('t5 = 0xC057824;', 'a4 = 1;', use), {V}, use)

    def test_stored_or_returned(self):
        for use in ('*(int *)(a4) = t5;', 'p->v = t5;', 'tab[2] = t5;', 'return t5;'):
            self.assertEqual(self.passed('t5 = 0xC057824;', use), {V}, use)

    def test_only_kept_overwritten_or_tested(self):
        for body in (('t5 = 0xC057824;',), ('t5 = 0xC057824;', 't5 = 1;', 'f(t5);'), ('t5 = 0xC057824;', 'if (t5) a4 = 1;'),
                     ('t5 = 0xC057824;', 'a4 = *(int *)(t5);'), ('t5 = 0xC057824;', 'f(t55);')):
            self.assertEqual(self.passed(*body), set(), body)

    def test_not_followed_into_the_next_function(self):
        self.assertEqual(self.passed('t5 = 0xC057824;\n}\nvoid h(int t5)\n{', 'f(t5);'), set())


if __name__ == '__main__':
    unittest.main()
