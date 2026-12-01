#!/usr/bin/env python3
"""A mocked call's fill through a pointer into the caller's frame stops before the registers the caller saved there
(scripts/tools/sim/sh4sim.py, poke_arg). No game data, no compiler: synthetic machine code. Stdlib only.

The fill has the case's length, not the object's. Where the compiled C keeps a smaller local right under its saved return address,
the fill overwrote that address on the C's side only: the C "crashed" and a correct function differed.
"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
B = 0x0C010000
CALLEE = 0x100
PR, POP, RTS, NOP = 0x4F22, 0x4F26, 0x000B, 0x0009
EIGHT = '1122334455667788'


def caller(frame, read=0):
    """sts.l pr / add #-frame,r15 / mov r15,r4 / bsr callee / nop / mov.l @(read,r15),r0 / add #frame,r15 / lds.l @r15+,pr / rts"""
    ws = [PR, 0x7F00 | ((-frame) & 0xFF), 0x64F3]
    ws += [0xB000 | ((CALLEE - (2 * len(ws) + 4)) // 2), NOP, 0x50F0 | (read // 4), 0x7F00 | frame, POP, RTS, NOP]
    ws += [NOP] * (CALLEE // 2 - len(ws)) + [RTS, NOP]
    return b''.join(struct.pack('<H', w) for w in ws)


class TestFillSaved(unittest.TestCase):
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

    def run_code(self, code, fill=EIGHT):
        import sh4sim
        return sh4sim.run({'regs': {}, 'calls': [{'poke_arg': {'r4': fill}}]}, code=(B, code))

    def test_a_smaller_local_under_the_return_address_still_returns(self):
        run = self.run_code(caller(4))
        self.assertIsNone(run['error'])
        self.assertEqual(run['out']['r0'], '44332211')

    def test_the_two_layouts_agree(self):
        import equiv
        ok, why = equiv.same(self.run_code(caller(8)), self.run_code(caller(4)), ['r0'], {}, {B + CALLEE: (1, 0)})
        self.assertTrue(ok, why)

    def test_a_fill_that_fits_is_whole(self):
        run = self.run_code(caller(8, read=4))
        self.assertEqual(run['out']['r0'], '88776655')


if __name__ == '__main__':
    unittest.main()
