#!/usr/bin/env python3
"""A mocked call fills no further than its callee writes (scripts/tools/sim/sh4sim.py poke_arg). No game data, no compiler: synthetic
machine code. Stdlib only.

A case's fill through an argument is a few words long whatever the object is. Through a pointer into the caller's frame, to a callee
that writes one word, it ran on into the neighbouring locals. The simulator runs the callee on a copy of memory; when that run returns
and wrote through the argument, the fill stops where the callee's writes stop. When it shows nothing, the fill is as it was.
"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
BASE = 0x0C010000
FILL = {'poke_arg': {'r4': struct.pack('<2I', 0x11, 0x22).hex()}}


def code(callee_body):
    """add #-8,r15 / mov #7,r1 / mov.l r1,@(4,r15) / mov r15,r4 / bsr callee / nop / <read> / add #8,r15 / rts / nop, then the callee
    (past the caller's end: a call out)."""
    def build(read):
        caller = [0x4F22, 0x7FF8, 0xE107, 0x1F11, 0x64F3, 0xB006, 0x0009, read, 0x7F08, 0x4F26, 0x000B, 0x0009]
        return caller, caller + callee_body
    return build


class TestFillExtent(unittest.TestCase):
    def setUp(self):
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        sys.path[:0] = [os.path.join(TOOLS, 'sim'), os.path.join(TOOLS, 'common'), TOOLS]

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def read(self, callee_body, load):
        import sh4sim
        caller, whole = code(callee_body)(load)
        r = sh4sim.run({'regs': {}, 'calls': [dict(FILL)]}, code=(BASE, b''.join(struct.pack('<H', w) for w in whole)),
                       end=BASE + 2 * len(caller))
        self.assertIsNone(r['error'])
        return int(r['out']['r0'], 16)

    ONE_WORD = [0xE105, 0x2412, 0x000B, 0x0009]          # mov #5,r1 / mov.l r1,@r4 / rts / nop
    NOTHING = [0x000B, 0x0009]                           # rts / nop
    FIRST, SECOND = 0x60F2, 0x50F1                       # mov.l @r15,r0 / mov.l @(4,r15),r0

    def test_word_the_callee_writes_is_filled(self):
        self.assertEqual(self.read(self.ONE_WORD, self.FIRST), 0x11)

    def test_neighbouring_local_is_left_alone(self):
        self.assertEqual(self.read(self.ONE_WORD, self.SECOND), 7)

    def test_callee_that_shows_nothing_keeps_the_whole_fill(self):
        self.assertEqual(self.read(self.NOTHING, self.SECOND), 0x22)


if __name__ == '__main__':
    unittest.main()
