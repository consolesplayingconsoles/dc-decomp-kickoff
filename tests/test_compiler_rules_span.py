"""What a rule counted `over file` names. The file is a guess (functions tied by a `bsr`, a branch or a shared pool), and one
guess can cover more than one original source file. A rule that decides for it names the code from the first function that
shows what the rule looks for to the last one: the functions before and after show nothing, and are left undecided. The
decision itself, and a rule that needs this one, still go by the whole file."""
import os
import struct
import sys
import unittest

TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts', 'tools')
sys.path.insert(0, os.path.join(TOOLS, '1-2-baseline'))
import compiler_rules  # noqa: E402

BASE = 0x8C010000


def code(*words):
    return b''.join(struct.pack('<H', w) for w in words)


def rule(lines, name='r'):
    return compiler_rules.parse(lines + 'over file\nsays -x\nfrom a made-up game\n', name)


class Span(unittest.TestCase):
    # A: bsr C, nop, rts, nop.  B: rts, nop.  C: sett, rts, nop, nop.  A calls C, so A, B and C are one file.
    # D: clrmac, rts, nop, nop, a file of its own.  E: clrt, rts, nop, nop, another.
    WORDS = [0xB004, 0x0009, 0x000B, 0x0009, 0x000B, 0x0009, 0x0018, 0x000B, 0x0009, 0x0009,
             0x0028, 0x000B, 0x0009, 0x0009, 0x0008, 0x000B, 0x0009, 0x0009]
    FUNCS = [(BASE, 8, 'A'), (BASE + 8, 4, 'B'), (BASE + 12, 8, 'C'), (BASE + 20, 8, 'D'), (BASE + 28, 8, 'E')]

    def scan(self, *rules):
        return compiler_rules.scan(list(rules), code(*self.WORDS), BASE, self.FUNCS)

    def test_only_the_function_that_shows_it_is_named(self):
        out = self.scan(rule('find b???\n'))
        self.assertEqual([(r[0], r[1], r[3]) for r in out], [(BASE, BASE + 8, 1)], 'A alone: B and C show nothing')

    def test_from_the_first_to_the_last_function_that_shows_it(self):
        out = self.scan(rule('find b???\nfind 0018\n'))
        self.assertEqual([(r[0], r[1], r[3]) for r in out], [(BASE, BASE + 20, 2)], 'A to C, with B between them')

    def test_the_decision_still_counts_the_whole_file(self):
        out = self.scan(rule('find 000b\nwhen find >= 3\n'))
        self.assertEqual([(r[0], r[1], r[3]) for r in out], [(BASE, BASE + 20, 3)], 'three finds in the file of A, B and C')

    def test_a_rule_that_needs_another_goes_by_the_whole_file(self):
        both = self.scan(rule('find b???\n', 'base'), rule('find 0018\nneeds base\n', 'top'))
        out = [r[:2] for r in both if r[2]['name'] == 'top']
        self.assertEqual(out, [(BASE + 12, BASE + 20)], 'base shows in A only, and still answers for the file C is in')

    def test_files_side_by_side_that_do_not_touch_are_two_stretches(self):
        out = self.scan(rule('find b???\nfind 0028\n'))
        self.assertEqual([(r[0], r[1]) for r in out], [(BASE, BASE + 8), (BASE + 20, BASE + 28)],
                         'A, and D of the next file: B and C lie between them and show nothing')

    def test_a_rule_that_found_nothing_names_the_whole_file(self):
        out = self.scan(rule('find 4f22\nagainst b???\nwhen find == 0 and against >= 1\n'))
        self.assertEqual([(r[0], r[1]) for r in out], [(BASE, BASE + 20)], 'decided on what it found none of: no first or last')


if __name__ == '__main__':
    unittest.main()
