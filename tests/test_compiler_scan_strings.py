#!/usr/bin/env python3
"""The functions a C file defines (scripts/tools/common/compiler_scan.py, defined), when its text holds comment marks inside
strings or quotes inside comments. A function missed there is compiled with another compiler than its range says.

    slashes    `//` in a string (a web address) starts no comment: the function after it is found
    star       the same for `/*`
    quote      a quote in a comment starts no string

No game data. Stdlib only.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401
import compiler_scan  # noqa: E402


class Strings(unittest.TestCase):
    def test_slashes_in_a_string_are_no_comment(self):
        self.assertEqual(compiler_scan.defined('int f(void) { g("a://b"); }\nint h(void) { return 1; }\n'), ['f', 'h'])

    def test_slashes_in_a_table_before_a_function(self):
        self.assertEqual(compiler_scan.defined('char *s = "//"; int h(void) { return 1; }\n'), ['h'])

    def test_a_comment_mark_in_a_string(self):
        self.assertEqual(compiler_scan.defined('char *s = "/*";\nint f(void) { return 1; }\nchar *e = "*/";\n'), ['f'])

    def test_a_quote_in_a_comment_starts_no_string(self):
        self.assertEqual(compiler_scan.defined("/* the game's */ int f(void) { return 1; } // it's\nint h(void) { return 1; }\n"),
                         ['f', 'h'])


if __name__ == '__main__':
    unittest.main()
