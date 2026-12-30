#!/usr/bin/env python3
"""Code between two stretches a compiler rule decided (scripts/tools/1-2-baseline/compiler_rules.py, `bridge`).

A small function shows none of a compiler's habits, so no rule decides for it. When it lies between two stretches the same
rule decided, it was very likely built the same way: a rule with a `bridge` line also answers for that code. The answer is
a guess, so it is kept apart from what the rule saw, and it can never vouch for more code.

    bridge     a rule with a `bridge <bytes>` line answers for the code between two of its stretches
    edges      only when that code is no bigger than either stretch, and no bigger than the bytes of the line
    guess      a bridged stretch is never an edge: what it joins does not count as one bigger stretch
    empty      a space with no function in it is not reported
    border     between a stretch of one rule and a stretch of another nothing is said: either could have built it
    lines      the report and --write say a bridged stretch apart from a decided one; a second --write adds nothing

Every rule and every piece of code here is made up. No game data, no compiler. Stdlib only.
"""
import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools'))
import toolpath  # noqa: E402,F401  (every tools folder on the import path)
import compiler_rules  # noqa: E402

BASE = 0x0C010000
A, B, PLAIN = 0xE101, 0xE202, 0xE303          # mov #1,r1: rule a's tell; mov #2,r2: rule b's; mov #3,r3: nobody's
RTS, NOP = 0x000B, 0x0009


def rule(name, tell, bridge='bridge 0x1000\n'):
    return compiler_rules.parse('find %04x\nover 0x100\n%ssays %s\nfrom a made-up game\n' % (tell, bridge, name), 'family/' + name)


def game(blocks):
    """(exe, funcs): one function at the start of each 0x100 block that has a word; None leaves the block with no function."""
    exe = bytearray(struct.pack('<H', NOP) * (0x80 * len(blocks)))
    funcs = []
    for i, word in enumerate(blocks):
        if word is None:
            continue
        struct.pack_into('<3H', exe, i * 0x100, word, RTS, NOP)
        funcs.append((BASE + i * 0x100, 6, 'f%d' % i))
    return bytes(exe), funcs


def bridged(rules, blocks):
    """[(first block, block after the last, the rule's name)] of what the rules answer for between their stretches."""
    exe, funcs = game(blocks)
    found = compiler_rules.scan(rules, exe, BASE, funcs)
    return [((lo - BASE) // 0x100, (hi - BASE) // 0x100, r['name']) for lo, hi, r in compiler_rules.bridges(found, funcs, BASE)]


class Bridge(unittest.TestCase):
    def test_code_between_two_stretches_of_a_rule_is_answered_for(self):
        self.assertEqual(bridged([rule('shc', A)], [A, A, PLAIN, A, A]), [(2, 3, 'family/shc')],
                         'block 2 shows nothing and lies between two stretches of the rule')

    def test_a_rule_without_the_line_bridges_nothing(self):
        self.assertEqual(bridged([rule('shc', A, '')], [A, A, PLAIN, A, A]), [], 'bridging is asked for, rule by rule')

    def test_the_line_is_a_number_of_bytes(self):
        self.assertEqual(rule('shc', A, 'bridge 0x4000\n')['bridge'], 0x4000)
        with self.assertRaises(SystemExit, msg='a bridge that is not a number is refused'):
            rule('shc', A, 'bridge far\n')


class Edges(unittest.TestCase):
    def test_code_bigger_than_one_of_its_edges_is_not_bridged(self):
        self.assertEqual(bridged([rule('shc', A)], [A, PLAIN, PLAIN, A, A, A]), [],
                         'two blocks between an edge of one block and an edge of three: bigger than the smaller edge')

    def test_code_as_big_as_its_smaller_edge_is_bridged(self):
        self.assertEqual(bridged([rule('shc', A)], [A, A, PLAIN, PLAIN, A, A, A]), [(2, 4, 'family/shc')])

    def test_code_over_the_bytes_of_the_line_is_not_bridged(self):
        self.assertEqual(bridged([rule('shc', A, 'bridge 0x80\n')], [A, A, PLAIN, A, A]), [],
                         'a block of 0x100 is over the 0x80 the rule allows, whatever its edges')


class Guess(unittest.TestCase):
    def test_a_bridged_stretch_is_never_an_edge(self):
        got = bridged([rule('shc', A)], [A, PLAIN, A, PLAIN, PLAIN, A, A])
        self.assertEqual(got, [(1, 2, 'family/shc')],
                         'blocks 3 and 4 have an edge of one block on their left (block 2): blocks 0 to 2 joined by a guess '
                         'are not one edge of three')


class Empty(unittest.TestCase):
    def test_a_space_with_no_function_is_not_reported(self):
        self.assertEqual(bridged([rule('shc', A)], [A, A, None, A, A]), [], 'nothing there to answer for')


class Border(unittest.TestCase):
    def test_code_between_two_rules_is_left_alone(self):
        got = bridged([rule('codewarrior', B), rule('shc', A)], [A, A, PLAIN, B, B])
        self.assertEqual(got, [], 'either could have built it, and naming both says nothing: the code stays undecided')

    def test_a_stretch_of_another_bridging_rule_in_between_ends_the_bridge(self):
        got = bridged([rule('codewarrior', B), rule('shc', A)], [A, A, B, A, A])
        self.assertEqual(got, [], 'block 2 is decided, by the other rule: nothing is left to answer for')

    def test_a_stretch_of_a_rule_that_does_not_bridge_ends_it_too(self):
        got = bridged([rule('codewarrior', B, ''), rule('shc', A)], [A, A, B, PLAIN, A, A])
        self.assertEqual(got, [], 'block 3 lies between another rule\'s stretch and this one\'s: not between two of its own')


class Lines(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp(prefix='compiler_bridge')
        self.addCleanup(shutil.rmtree, self.repo, True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo)
        exe, funcs = game([A, A, PLAIN, A, A, PLAIN, B, B])
        with open('BASE', 'w') as f:
            f.write('8c010000\n')
        with open('1ST_READ.BIN', 'wb') as f:
            f.write(exe)
        with open('functions.txt', 'w') as f:
            f.writelines('F %08x %d %s\n' % (0x8C010000 + a - BASE, size, name) for a, size, name in funcs)
        os.makedirs('rules/family')
        for name, tell in (('shc', A), ('codewarrior', B)):
            with open('rules/family/%s.rule' % name, 'w') as f:
                f.write('find %04x\nover 0x100\nbridge 0x1000\nsays %s\nfrom a made-up game\n' % (tell, name))

    def test_the_report_says_a_bridged_stretch_apart(self):
        lines = compiler_rules.report(compiler_rules.load('rules'))
        mine = [l for l in lines if l.startswith('8c010200-8c010300')]
        self.assertEqual(len(mine), 1, 'one line for the bridged block, got: %r' % lines)
        self.assertIn('family/shc', mine[0])
        self.assertIn('between', mine[0], 'the line says the answer comes from its neighbours')
        self.assertNotIn('find', mine[0], 'nothing was counted there')
        self.assertEqual([l for l in lines if l.startswith('8c010500-8c010600')], [], 'no line for the block at the border')

    def test_write_puts_them_in_as_hints_once(self):
        import compiler_scan
        rules = compiler_rules.load('rules')
        first = compiler_rules.write_hints(rules)
        hints = dict(compiler_scan.hints())
        self.assertEqual(hints[0x0C010200]['options'], ['shc'], 'the bridged block: what its rule says')
        self.assertIn('between', hints[0x0C010200]['note'])
        self.assertNotIn(0x0C010500, hints, 'the block at the border gets no hint')
        with open('compiler_scan.txt') as f:
            before = f.read()
        self.assertEqual(compiler_rules.write_hints(rules), first, 'a second run writes the same hints')
        with open('compiler_scan.txt') as f:
            self.assertEqual(f.read(), before, 'and leaves the file as it was')


if __name__ == '__main__':
    unittest.main()
