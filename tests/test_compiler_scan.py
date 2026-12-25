#!/usr/bin/env python3
"""Which compiler built a part of the game: the entries of compiler_scan.txt and of a C unit's header
(scripts/tools/common/compiler_scan.py). The tools that compile ask this one place, so what it answers for a repo with
no entry, and which entry wins, must not move. No game data, no compiler. Stdlib only.

    none       a repo with no compiler_scan.txt and a file with no @shc has no entry
    range      an address inside a range gets that range's entry; its end and an address outside get none
    mirror     a range written in one mirror answers for an address in the other
    header     @shc <release> in a unit's header wins over a range
    comment    a comment line and a trailing comment are not part of an entry
    unreadable a line that cannot be read is refused with its line number
    overlap    two ranges that overlap are refused
    other      a CodeWarrior range is an entry like any other
    nested     a range inside another answers for its addresses, the wide one for the rest; two that cross, or the same
               range twice, are refused
    hint       a hint line is an address, a quirk and one or more options; it never answers for an address
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401  (every tools folder on the import path: sim/, common/, the steps)
import compiler_scan  # noqa: E402

SCAN = '''# which compiler built what
0c010000 0c020000 shc 5.1r13
0c020000 0c030000 shc 5.0r26 -fpu=double -speed    # a library's own flags
8c040000 8c050000 codewarrior r9
'''


class CompilerScan(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='compiler_scan')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)

    def scan(self, text=SCAN):
        with open('compiler_scan.txt', 'w') as fp:
            fp.write(text)

    def unit(self, head):
        os.makedirs('src', exist_ok=True)
        with open('src/u.c', 'w') as fp:
            fp.write(head + '\nint f(void) { return 0; }\n')
        return 'src/u.c'

    def test_no_file_and_no_header_is_no_entry(self):
        self.assertIsNone(compiler_scan.entry(address=0x0C010000), 'a repo with no compiler_scan.txt has no entry')
        c = self.unit('/* @unit 0C010000-0C010040 */')
        self.assertIsNone(compiler_scan.entry(cfile=c), 'a unit with no @shc has no entry')
        self.assertIsNone(compiler_scan.entry(), 'nothing asked, nothing answered')

    def test_address_inside_a_range_gets_its_entry(self):
        self.scan()
        e = compiler_scan.entry(address=0x0C010040)
        self.assertEqual((e['compiler'], e['release'], e['options']), ('shc', '5.1r13', []), 'the first range')
        self.assertEqual(e['from'], 'compiler_scan.txt line 2', 'where the answer came from')
        e = compiler_scan.entry(address=0x0C020000)
        self.assertEqual((e['release'], e['options']), ('5.0r26', ['-fpu=double', '-speed']),
                         'a range starts at its start, with its options in the order written')

    def test_range_end_and_outside_are_no_entry(self):
        self.scan()
        self.assertIsNone(compiler_scan.entry(address=0x0C030000), 'the end of a range is not inside it')
        self.assertIsNone(compiler_scan.entry(address=0x0C00FFFE), 'an address before every range')

    def test_range_in_one_mirror_answers_the_other(self):
        self.scan()
        self.assertEqual(compiler_scan.entry(address=0x8C010040)['release'], '5.1r13', 'a 0C range asked at 8C')
        self.assertEqual(compiler_scan.entry(address=0x0C040010)['compiler'], 'codewarrior', 'an 8C range asked at 0C')

    def test_header_wins_over_a_range(self):
        self.scan()
        c = self.unit('/* @unit 0C010000-0C010040 @shc 5.1r11 -speed */')
        e = compiler_scan.entry(address=0x0C010000, cfile=c)
        self.assertEqual((e['compiler'], e['release']), ('shc', '5.1r11'), 'the header names the release')
        self.assertEqual(e['from'], c, 'where the answer came from')
        c = self.unit('/* @unit 0C010000-0C010040 -speed */')
        self.assertEqual(compiler_scan.entry(address=0x0C010000, cfile=c)['release'], '5.1r13',
                         'a header with no @shc leaves the range to answer')

    def test_comments_are_not_part_of_an_entry(self):
        self.scan()
        self.assertEqual(len(compiler_scan.ranges()), 3, 'the comment line is not a range')
        self.assertEqual(compiler_scan.entry(address=0x0C020000)['options'], ['-fpu=double', '-speed'],
                         'a trailing comment is not an option')

    def test_unreadable_line_is_refused_with_its_number(self):
        for bad, why in (('0c010000 shc 5.1r13\n', 'no end'), ('0c010000 0c020000 shc\n', 'no release'),
                         ('0c010000 0c020000 gcc 9\n', 'a compiler it does not know'),
                         ('0c020000 0c010000 shc 5.1r13\n', 'an end before its start'),
                         ('0c01zz00 0c020000 shc 5.1r13\n', 'a start that is not hex')):
            self.scan('# head\n0c050000 0c060000 shc 5.1r13\n' + bad)
            with self.assertRaises(SystemExit, msg=why) as stop:
                compiler_scan.ranges()
            self.assertIn('compiler_scan.txt line 3', str(stop.exception), why + ': the message names the line')

    def test_overlapping_ranges_are_refused(self):
        self.scan('0c010000 0c020000 shc 5.1r13\n8c01fff0 8c030000 shc 5.0r26\n')
        with self.assertRaises(SystemExit) as stop:
            compiler_scan.ranges()
        self.assertIn('line 2', str(stop.exception), 'the message names the second of the two lines')
        self.assertIn('line 1', str(stop.exception), 'and the one it overlaps')

    def test_codewarrior_range_is_an_entry(self):
        self.scan()
        e = compiler_scan.entry(address=0x8C040000)
        self.assertEqual((e['compiler'], e['release'], e['options']), ('codewarrior', 'r9', []), 'the CodeWarrior range')


NESTED = '''0c010000 0c300000 shc 5.1r08                # the game
0c2b9000 0c2ba000 shc 5.0r26                # one library file
8c2b9400 8c2b9800 shc 5.0r28 -speed         # one function of it
0c2d0000 0c2e0000 shc 5.1r13
'''


class Nested(unittest.TestCase):
    setUp, scan = CompilerScan.setUp, CompilerScan.scan

    def release(self, address):
        return compiler_scan.entry(address=address)['release']

    def test_the_narrowest_range_around_an_address_answers(self):
        self.scan(NESTED)
        self.assertEqual(self.release(0x0C2B9000), '5.0r26', 'a range inside the wide one')
        self.assertEqual(self.release(0x0C2B9400), '5.0r28', 'a range inside that one, written in the other mirror')
        self.assertEqual(self.release(0x0C2B9800), '5.0r26', 'past the innermost, back to the one around it')

    def test_the_wide_range_answers_around_the_narrow_ones(self):
        self.scan(NESTED)
        self.assertEqual(self.release(0x0C010000), '5.1r08', 'before every narrow range')
        self.assertEqual(self.release(0x0C2BA000), '5.1r08', 'between two narrow ranges')
        self.assertEqual(self.release(0x0C2E0000), '5.1r08', 'after the last')

    def test_the_order_of_the_lines_does_not_matter(self):
        self.scan(''.join(reversed(NESTED.splitlines(True))))
        self.assertEqual(self.release(0x0C2B9400), '5.0r28', 'the narrow range written before the wide one')
        self.assertEqual(self.release(0x0C010000), '5.1r08')

    def test_a_narrow_range_may_share_an_edge_with_the_wide_one(self):
        self.scan('0c010000 0c300000 shc 5.1r08\n0c010000 0c010100 shc 5.0r26\n0c2f0000 0c300000 shc 5.1r13\n')
        self.assertEqual(self.release(0x0C010000), '5.0r26', 'same start')
        self.assertEqual(self.release(0x0C2FFFFE), '5.1r13', 'same end')

    def test_two_ranges_that_cross_inside_a_wide_one_are_refused(self):
        self.scan('0c010000 0c300000 shc 5.1r08\n0c020000 0c030000 shc 5.0r26\n0c028000 0c038000 shc 5.1r13\n')
        with self.assertRaises(SystemExit) as stop:
            compiler_scan.ranges()
        self.assertIn('line 3', str(stop.exception), 'the later of the two lines')
        self.assertIn('line 2', str(stop.exception), 'and the one it crosses')

    def test_the_same_range_twice_is_refused(self):
        self.scan('0c010000 0c300000 shc 5.1r08\n8c010000 8c300000 shc 5.1r13\n')
        with self.assertRaises(SystemExit) as stop:
            compiler_scan.ranges()
        self.assertIn('line 2', str(stop.exception), 'neither is narrower: which answers is not said')


HINTS = '''0c010000 0c300000 shc 5.1r08
hint 8c2b97fc small-integer-from-pool codewarrior/r9          # a small integer loaded with mov.l
hint 0c0a1200 nop-under-mov-r0 shc/5.1r13 -extra=a=400 shc/5.1r11
'''


class Hints(unittest.TestCase):
    setUp, scan = CompilerScan.setUp, CompilerScan.scan

    def test_a_hint_is_an_address_a_quirk_and_its_options(self):
        self.scan(HINTS)
        self.assertEqual([(a, h['quirk'], h['options']) for a, h in compiler_scan.hints()],
                         [(0x0C0A1200, 'nop-under-mov-r0', ['shc/5.1r13', '-extra=a=400', 'shc/5.1r11']),
                          (0x0C2B97FC, 'small-integer-from-pool', ['codewarrior/r9'])],
                         'in address order, in the 0C mirror, the options in the order written')

    def test_a_hint_keeps_its_note_and_its_line(self):
        self.scan(HINTS)
        h = dict(compiler_scan.hints())
        self.assertEqual(h[0x0C2B97FC]['note'], 'a small integer loaded with mov.l')
        self.assertEqual(h[0x0C0A1200]['note'], '', 'a hint with no note')
        self.assertEqual(h[0x0C2B97FC]['from'], 'compiler_scan.txt line 2')

    def test_hints_inside_a_stretch(self):
        self.scan(HINTS)
        self.assertEqual([a for a, _ in compiler_scan.hints(0x8C2B0000, 0x8C2C0000)], [0x0C2B97FC], 'asked in the other mirror')
        self.assertEqual(compiler_scan.hints(0x0C2B9800, 0x0C300000), [], 'a stretch holds its start and not its end')

    def test_a_hint_is_not_a_range(self):
        self.scan(HINTS)
        self.assertEqual(len(compiler_scan.ranges()), 1, 'the two hint lines are not ranges')
        self.assertEqual(compiler_scan.entry(address=0x0C2B97FC)['release'], '5.1r08', 'a hint never answers for an address')

    def test_no_file_is_no_hints(self):
        self.assertEqual(compiler_scan.hints(), [])

    def test_a_compiler_with_no_release_is_the_family(self):
        self.scan('hint 0c010000 any-release shc\nhint 0c010010 one-of-two shc/5.0r31 shc/5.0r32\n')
        self.assertEqual([h['options'] for _, h in compiler_scan.hints()], [['shc'], ['shc/5.0r31', 'shc/5.0r32']],
                         'a compiler alone says its family and names no release; a list of releases stays a list')

    def test_an_unreadable_hint_is_refused_with_its_number(self):
        for bad, why in (('hint 0c010000 quirk\n', 'no option'), ('hint 0c01zz00 quirk shc/5.1r13\n', 'an address that is not hex'),
                         ('hint 0c010000 quirk gcc/9\n', 'a compiler it does not know'),
                         ('hint 0c010000 quirk 5.1r13\n', 'an option that is neither <compiler>/<release> nor a flag'),
                         ('hint 0c010000 quirk shc/\n', 'a compiler with no release')):
            self.scan('# head\n0c050000 0c060000 shc 5.1r13\n' + bad)
            for read in (compiler_scan.hints, compiler_scan.ranges):
                with self.assertRaises(SystemExit, msg=why) as stop:
                    read()
                self.assertIn('compiler_scan.txt line 3', str(stop.exception), why + ': the message names the line')


if __name__ == '__main__':
    unittest.main()
