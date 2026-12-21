#!/usr/bin/env python3
"""The check compiles a file whatever the length of its path (scripts/tools/sim/equiv.py).
No game data, no compiler. Stdlib only.

The compiler stops with "Command parameter buffer overflow" when its command line is long, and the path of the file is in it
twice (the source and -object). The check hands the compiler its source, its output and its options in a command file, so the
command line stays the same length for every file.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
sys.path.insert(0, TOOLS)
import toolpath  # noqa: E402,F401  (every tools folder on the import path: sim/, common/, the steps)
import equiv  # noqa: E402

LONG = 'src/game/actor/a_file_with_a_long_name_for_what_its_functions_do_together.c'


class EquivLongPath(unittest.TestCase):
    def test_source_and_options_go_in_the_command_file(self):
        lines, command = equiv.shc_call(LONG, 'unit.1', 'shc', 'build\\equiv\\unit.obj')
        self.assertIn(equiv.compiler_path(LONG), lines, 'the source path is a line of the command file')
        self.assertIn('-object=build\\equiv\\unit.obj', lines, 'the output is a line of the command file')
        for flag in equiv.FLAGS.split():
            self.assertIn(flag, lines, 'every compile option is a line of the command file: %s' % flag)

    def test_command_line_does_not_grow_with_the_path(self):
        _, short = equiv.shc_call('src/a.c', 'unit.1', 'shc', 'build\\equiv\\unit.obj')
        _, long = equiv.shc_call(LONG, 'unit.1', 'shc', 'build\\equiv\\unit.obj')
        self.assertEqual(short, long, 'the command line is the same for a short path and a long one')
        self.assertNotIn(equiv.compiler_path(LONG), long, 'the source path is not on the command line')
        self.assertIn('-subcommand="build\\equiv\\unit.1.shc.sub"', long, 'the compiler is pointed at its command file')

    def test_extra_option_for_assembly_output(self):
        lines, _ = equiv.shc_call(LONG, 'unit.1', 'shc', 'build\\equiv\\unit.s', '-code=asm')
        self.assertIn('-code=asm', lines, 'an extra option is a line of the command file')
        self.assertIn('-object=build\\equiv\\unit.s', lines, 'the assembly output is the object named')


if __name__ == '__main__':
    unittest.main()
