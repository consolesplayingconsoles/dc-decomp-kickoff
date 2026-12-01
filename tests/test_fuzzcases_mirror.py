#!/usr/bin/env python3
"""fuzzcases.py never pokes a function's code or literal pool, whichever mirror of RAM the game is linked at
(scripts/tools/6-agentic/fuzzcases.py code_ranges, is_code). No game data, no simulator run. Stdlib only.

The ranges were kept as functions.txt gives them (8C... on a game linked there) and asked with the simulator's addresses (0C...),
so on such a game nothing was ever code: a case poked a constant of the function's own pool, which changes the original only, and
a correct C differed.
"""
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '6-agentic'))
import fuzzcases  # noqa: E402

POOL = 0x0C0101B8            # a word of the first function's pool, after its last instruction, as the simulator reports it
FAR = 0x0C800000             # a word of game state


class TestMirror(unittest.TestCase):
    def setUp(self):
        saved = list(fuzzcases.CODE)
        self.addCleanup(lambda: fuzzcases.CODE.__setitem__(slice(None), saved))

    def ranges(self, top):
        fuzzcases.CODE[:] = fuzzcases.code_ranges({'f': (top | 0x010000, 0x1B4), 'g': (top | 0x0102FC, 0x40)})

    def test_a_pool_word_is_code_at_either_mirror(self):
        for top in (0x0C000000, 0x8C000000, 0xAC000000):
            self.ranges(top)
            self.assertTrue(fuzzcases.is_code(POOL & 0x1FFFFFFF), '%08X' % top)
            self.assertFalse(fuzzcases.is_code(FAR & 0x1FFFFFFF), '%08X' % top)

    def test_no_mutation_pokes_it(self):
        self.ranges(0x8C000000)
        run = {'calls': [], 'reads': [POOL, FAR]}
        rng = random.Random(3)
        poked = set()
        for _ in range(400):
            poked |= {int(a, 16) & ~3 for a in fuzzcases.mutate({'regs': {}}, run, rng).get('poke', {})}
        self.assertNotIn(POOL & ~3, poked)
        self.assertIn(FAR, poked)


if __name__ == '__main__':
    unittest.main()
