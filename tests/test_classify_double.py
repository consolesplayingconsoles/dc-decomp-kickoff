#!/usr/bin/env python3
"""A function that runs double-precision code (scripts/tools/5-generated/classify.py, no_c_form and needs_fpu). The build's
-fpu=single makes double single precision, so such a function cannot be written under the build's own options. That is a need
for another -fpu option, not code C cannot say: a function whose compiler entry carries one (a range of compiler_scan.txt) is
compiled with it and is a function like any other, and one whose entry carries none is told which option it needs.

No game data. Stdlib only.
"""
import os
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '5-generated'))
import classify  # noqa: E402

BASE = 0x0C010000
NOP, RTS = 0x0009, 0x000B
FCNVSD = 0xF0AD                             # fcnvsd fpul,dr0
EXE = b''.join(struct.pack('<H', w) for w in (FCNVSD, RTS, NOP, NOP))


class Double(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        back = os.getcwd()
        self.addCleanup(os.chdir, back)
        os.chdir(tmp.name)
        with open('functions.txt', 'w') as f:      # the classifier reads the function list of the repo it runs in
            f.write('F %08x %d f\n' % (BASE, len(EXE)))

    def ranges(self, text):
        with open('compiler_scan.txt', 'w') as f:
            f.write(text)

    def test_with_no_entry_it_is_told_the_option_it_needs(self):
        self.assertEqual(classify.needs_fpu(EXE, BASE, BASE, len(EXE)), True)
        why = classify.no_c_form(EXE, BASE, BASE, len(EXE))
        self.assertEqual(len(why), 1, why)
        self.assertIn('needs another -fpu option (-fpu=double or -fpu=mixed)', why[0])
        self.assertIn('compiler_scan.txt', why[0], 'and where the option is written')

    def test_an_entry_that_carries_the_option_makes_it_a_function_like_any_other(self):
        for option in ('-fpu=double', '-fpu=mixed'):
            self.ranges('0c010000 0c010100 shc 5.1r11 %s\n' % option)
            self.assertEqual(classify.no_c_form(EXE, BASE, BASE, len(EXE)), [], option)
            self.assertEqual(classify.needs_fpu(EXE, BASE, BASE, len(EXE)), False, option)

    def test_an_entry_with_other_options_does_not(self):
        self.ranges('0c010000 0c010100 shc 5.1r11 -speed\n')
        self.assertEqual(len(classify.no_c_form(EXE, BASE, BASE, len(EXE))), 1)

    def test_an_entry_of_another_range_does_not(self):
        self.ranges('0c020000 0c020100 shc 5.1r11 -fpu=double\n')
        self.assertEqual(len(classify.no_c_form(EXE, BASE, BASE, len(EXE))), 1)

    def test_the_default_that_carries_the_option_counts_where_no_range_answers(self):
        for option in ('-fpu=double', '-fpu=mixed'):
            self.ranges('default game shc 5.1r11 %s\n' % option)
            self.assertEqual(classify.needs_fpu(EXE, BASE, BASE, len(EXE)), False, option)

    def test_a_range_without_the_option_answers_before_the_default(self):
        self.ranges('0c010000 0c010100 shc 5.1r11 -speed\ndefault game shc 5.1r11 -fpu=double\n')
        self.assertEqual(classify.needs_fpu(EXE, BASE, BASE, len(EXE)), True)

    def test_library_code_is_answered_by_the_default_of_the_sdk(self):
        with open('sdk.txt', 'w') as f:
            f.write('range %08x %08x lib\n' % (BASE, BASE + 0x100))
        self.ranges('default game shc 5.1r11 -fpu=double\ndefault sdk shc 5.1r11\n')
        self.assertEqual(classify.needs_fpu(EXE, BASE, BASE, len(EXE)), True)

    def test_single_precision_code_needs_nothing(self):
        exe = b''.join(struct.pack('<H', w) for w in (NOP, RTS, NOP, NOP))
        self.assertEqual(classify.needs_fpu(exe, BASE, BASE, len(exe)), False)


if __name__ == '__main__':
    unittest.main()
