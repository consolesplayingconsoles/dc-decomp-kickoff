#!/usr/bin/env python3
"""A short call in a file that does not declare the callee is reported (scripts/tools/8-build/protocheck.py scan_undeclared). No game
data, no compiler. Stdlib only.

protocheck compared a file's prototype with the callee's definition: a file with no declaration at all had nothing to compare, and its
call passing fewer arguments than the definition takes was not listed.

scan_variadic: a file that declares a callee `(int, ...)` while its definition takes a fixed list was left alone for the dots, and its
short call was not listed. The generator has written such a declaration for a plain function (docs/evidence.md).
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')

ADD = 'int add(int a4, int a5)\n{\n    return a4 + a5;\n}\n'


def caller(body, before=''):
    return before + 'int caller(int a4)\n{\n    ' + body + '\n}\n'


class TestUndeclared(unittest.TestCase):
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

    def found(self, call_file, definition=ADD, scan='scan_undeclared'):
        for name, text in (('add', definition), ('call', call_file)):
            with open(os.path.join(self.tmp, name + '.c'), 'w') as f:
                f.write(text)
        import toolpath  # noqa: F401
        import protocheck
        return [(n, os.path.basename(f), calls, passed, takes) for n, f, calls, passed, takes in getattr(protocheck, scan)(self.tmp)]

    def test_short_call_with_no_declaration(self):
        self.assertEqual(self.found(caller('return add(1);')), [('add', 'call.c', 1, 1, 2)])

    def test_nested_call_and_commas_inside_an_argument(self):
        self.assertEqual(self.found(caller('return add(pick(a4, 2));')), [('add', 'call.c', 1, 1, 2)])

    def test_full_call_is_not_listed(self):
        self.assertEqual(self.found(caller('return add(1, pick(a4, 2));')), [])

    def test_declared_files_are_left_to_the_prototype_check(self):
        for declaration in ('int add(int);\n', 'int add();\n', 'extern int add(int, ...);\n'):
            self.assertEqual(self.found(caller('return add(1);', declaration)), [], declaration)

    def test_short_declaration_inside_the_function(self):
        self.assertEqual(self.found(caller('int add(int);\n    return add(1);')), [('add', 'call.c', 1, 1, 2)])
        self.assertEqual(self.found(caller('int add();\n    return add(1);')), [], 'empty () says nothing')

    def cast(self, call_file, definition=ADD):
        return self.found(call_file, definition, 'scan_cast')

    def test_short_call_through_a_cast(self):
        for body in ('return ((int (*)(int))add)(1);', 'return ((int (*)(int))(add))(1);'):
            self.assertEqual(self.cast(caller(body)), [('add', 'call.c', 1, 1, 2)], body)

    def test_complete_cast_and_variadic_callee_are_not_listed(self):
        self.assertEqual(self.cast(caller('return ((int (*)(int, int))add)(1, a4);', 'int add(int);\n')), [])
        self.assertEqual(self.cast(caller('return ((int (*)(int))add)(1);'), 'int add(int a4, ...)\n{\n    return a4;\n}\n'), [])

    def test_cast_comment_string_and_variadic_are_not_listed(self):
        self.assertEqual(self.found(caller('return ((int (*)(int))add)(1);')), [])
        self.assertEqual(self.found(caller('/* add(1) */\n    puts("add(1)");\n    return 0; // add(1)')), [])
        self.assertEqual(self.found(caller('return add(1);'), 'int add(int a4, ...)\n{\n    return a4;\n}\n'), [])

    def variadic(self, call_file, definition=ADD):
        return self.found(call_file, definition, 'scan_variadic')

    def test_short_call_through_a_variadic_prototype(self):
        self.assertEqual(self.variadic(caller('return add(1);', 'int add(int, ...);\n')), [('add', 'call.c', 1, 1, 2)])
        self.assertEqual(self.variadic(caller('return add();', 'extern int add(...);\n')), [('add', 'call.c', 1, 0, 2)])

    def test_enough_arguments_through_the_dots_are_not_listed(self):
        self.assertEqual(self.variadic(caller('return add(1, a4);', 'int add(int, ...);\n')), [])

    def test_variadic_definition_is_left_alone(self):
        self.assertEqual(self.variadic(caller('return add(1);', 'int add(int, ...);\n'),
                                       'int add(int a4, ...)\n{\n    return a4;\n}\n'), [])

    def test_other_declarations_are_not_this_check(self):
        for declaration in ('', 'int add(int);\n', 'int add();\n', 'int add(int, ...);\nint add(int, int);\n'):
            self.assertEqual(self.variadic(caller('return add(1);', declaration)), [], declaration)


if __name__ == '__main__':
    unittest.main()
