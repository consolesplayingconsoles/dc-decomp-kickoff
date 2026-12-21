#!/usr/bin/env python3
"""The native build wraps an address above 2 GB on every line of a macro, not only the `#define` line: a macro's body ends up
inside the functions that use it, and its second line is body too (scripts/tools/A-port/linux-x86-64/native_build.py, high_literals).
From Jet Set Radio FUN_8c03a63c, native port: `*(int *)0x8C108F60` on the second line of a two-line macro was left as it
was, sign-extended on x86-64, and the port faulted; 22 hand-written files had such a line.
No game data, no compiler: the text pass only, loaded as tests/test_port_native_build.py loads it. Stdlib only.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_port_native_build import NativeBuild as _Loaded  # noqa: E402  (its setUpClass imports the tool in a temp repo)

MACRO = ('#define SAVED f(*(int *)0x8C108F54, \\\n'
         '                *(int *)0x8C108F60, 0)\n'
         'int table = 0x8C2B31C4;\n')


class TestMacroLines(unittest.TestCase):
    setUpClass = classmethod(_Loaded.setUpClass.__func__)
    tearDownClass = classmethod(_Loaded.tearDownClass.__func__)

    def test_a_macros_second_line_is_wrapped_and_the_line_after_it_is_not(self):
        out = self.nb.high_literals(MACRO).split('\n')
        self.assertEqual(out[0], '#define SAVED f(*(int *)port_k(0x8C108F54), \\', 'the #define line, as before')
        self.assertEqual(out[1], '                *(int *)port_k(0x8C108F60), 0)', 'the line that continues it')
        self.assertEqual(out[2], 'int table = 0x8C2B31C4;', 'the macro has ended: a data line stays a constant')


del _Loaded          # the loader's own tests are not run again from this file

if __name__ == '__main__':
    unittest.main()
