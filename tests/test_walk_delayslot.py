#!/usr/bin/env python3
"""A branch that lands on a delay slot goes on from there (scripts/tools/sim/shdis.py reachable). No game data, no compiler.
Stdlib only.

A delay slot is reached together with its branch. When another branch lands on that same word, the code after it is the rest of
the function: the walk has to go on from the slot, not stop because the word was already marked. Stopping there cut a function
at the jump, and everything behind it was read as not code.
"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
BASE = 0x8C010000
# tst r4,r4 / bt/s 0x0A / nop / mov r5,r0 / jmp @r0 / nop (the jump's slot, and where the bt/s lands) / mov #1,r0 / rts / nop
WORDS = [0x2448, 0x8D02, 0x0009, 0x6053, 0x402B, 0x0009, 0xE001, 0x000B, 0x0009]
CODE = b''.join(struct.pack('<H', w) for w in WORDS)


class TestBranchOntoDelaySlot(unittest.TestCase):
    def setUp(self):
        self.path = list(sys.path)
        self.addCleanup(lambda: sys.path.__setitem__(slice(None), self.path))
        sys.path.insert(0, os.path.join(TOOLS, 'sim'))
        import shdis
        self.reach = shdis.reachable(CODE, BASE, BASE, BASE + len(CODE))

    def test_the_slot_is_code(self):
        self.assertIn(BASE + 0x0A, self.reach, 'the delay slot of the jmp is reached with the jmp')

    def test_the_code_after_the_slot_is_reached(self):
        for off in (0x0C, 0x0E, 0x10):
            self.assertIn(BASE + off, self.reach, 'the bt/s lands on the slot and runs on: +%#x is code' % off)


if __name__ == '__main__':
    unittest.main()
