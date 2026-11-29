#!/usr/bin/env python3
"""A short call is reported whatever the return type is written as (scripts/tools/8-build/protocheck.py). No game data, no compiler.
Stdlib only.

The definitions and prototypes were recognised only with a basic return type (int, float, void, short, char, double, a Stk structure):
a callee returning a typedef (`Uint32`), a structure pointer or declared `static` was not seen, and a caller passing it too few
arguments was not reported. A statement that only looks like one (`return g(a);`, `else g(a);`) is a call, not a prototype.
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')

CALLER = 'int caller(int a4)\n{\n    return callee(a4);\n}\n'


class TestReturnTypes(unittest.TestCase):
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

    def src(self, definition, prototype, caller=CALLER):
        for name, text in (('def', definition), ('call', prototype + '\n' + caller)):
            with open(os.path.join(self.tmp, name + '.c'), 'w') as f:
                f.write(text)
        import toolpath  # noqa: F401
        import protocheck
        return protocheck

    def short(self, ret, dparams='int a4, int a5', pparams='int'):
        p = self.src('%scallee(%s)\n{\n    return 0;\n}\n' % (ret, dparams), '%scallee(%s);' % (ret, pparams))
        return [(n, os.path.basename(f), calls, pw, dw) for n, f, calls, pw, dw, _ in p.scan_regs(self.tmp)]

    def check(self, ret):
        self.assertEqual(self.short(ret), [('callee', 'call.c', 1, (1, 0), (2, 0))], 'returning %r' % ret)

    def test_basic_type(self):
        self.check('int ')

    def test_typedef(self):
        self.check('Uint32 ')

    def test_structure_pointer(self):
        self.check('struct node *')

    def test_pointer_without_space(self):
        self.check('Sint32* ')

    def test_static(self):
        self.check('static int ')

    def test_stack_words_with_a_typedef_return(self):
        d = 'int a4, int a5, int a6, int a7, int a8'
        p = self.src('Uint32 callee(%s)\n{\n    return 0;\n}\n' % d, 'Uint32 callee(int, int, int, int);')
        self.assertEqual([(n, pw, dw) for n, _, _, pw, dw in p.scan(self.tmp)], [('callee', 0, 1)])

    def test_statements_are_not_prototypes(self):
        caller = 'void caller(int a4)\n{\n    if (a4)\n        callee(a4);\n    else callee(a4);\nreturn callee(a4);\n}\n'
        p = self.src('int callee(int a4, int a5)\n{\n    return 0;\n}\n', 'int callee(int);', caller)
        self.assertEqual([(n, calls, pw) for n, _, calls, pw, _, _ in p.scan_regs(self.tmp)], [('callee', 3, (1, 0))],
                         'one prototype, three calls')


if __name__ == '__main__':
    unittest.main()
