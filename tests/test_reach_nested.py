#!/usr/bin/env python3
"""A local record handed to a call through another local record is compared on what the callee reads of it (scripts/tools/sim/sh4sim.py
frame_reach, equiv.py same_bufs). No game data, no compiler: synthetic machine code. Stdlib only.

    inner = 5; outer = &inner; callee(&outer);

The record passed was compared, the one it points to only when it happened to lie above it in the frame: a C that stored 6 in inner
passed.
"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
B = 0x0C010000
CALLEE = 0x100
RTS, NOP, PUSH_PR, POP_PR = 0x000B, 0x0009, 0x4F22, 0x4F26
READ_ONE = [0x6142, RTS, 0x6012]                      # p = *r4; return *p
READ_TWO = [0x6142, 0x6112, RTS, 0x6012]              # return **(*r4)


def caller(value, inner, mid, outer=None, callee=READ_ONE):
    """Stores value at sp+inner, &that at sp+mid (and &mid at sp+outer, when given); calls with the last record's address."""
    ws = [PUSH_PR, 0x7FF0, 0xE100 | value, 0x62F3, 0x7200 | inner, 0x2212]                 # *(sp+inner) = value
    ws += [0x1F20 | (mid // 4)]                                                            # *(sp+mid) = sp+inner
    last = mid
    if outer is not None:
        ws += [0x63F3, 0x7300 | mid, 0x1F30 | (outer // 4)]                                # *(sp+outer) = sp+mid
        last = outer
    ws += [0x64F3, 0x7400 | last]
    ws += [0xB000 | ((CALLEE - (2 * len(ws) + 4)) // 2), NOP, 0x7F10, POP_PR, RTS, NOP]
    ws += [NOP] * (CALLEE // 2 - len(ws))
    return ws + callee


class TestNestedReach(unittest.TestCase):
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

    def same(self, a, b):
        import equiv
        import sh4sim
        run = lambda ws: sh4sim.run({'regs': {}, 'calls': [{}]}, code=(B, b''.join(struct.pack('<H', w) for w in ws)))
        x, y = run(a), run(b)
        self.assertIsNone(x['error'])
        self.assertIsNone(y['error'])
        return equiv.same(x, y, ['r0'], {}, {B + CALLEE: (1, 0)})

    def test_another_value_in_the_inner_record_fails(self):
        for inner, outer in ((0, 8), (8, 0)):
            ok, why = self.same(caller(5, inner, outer), caller(6, inner, outer))
            self.assertFalse(ok, 'inner at %d, outer at %d' % (inner, outer))
            self.assertIn('reads r4', why)

    def test_two_records_deep(self):
        ok, why = self.same(caller(5, 0, 4, 8, READ_TWO), caller(6, 0, 4, 8, READ_TWO))
        self.assertFalse(ok, 'the value two pointers away')
        self.assertIn('reads r4', why)

    def test_the_same_values_in_another_layout_pass(self):
        ok, why = self.same(caller(5, 0, 8), caller(5, 12, 4))
        self.assertTrue(ok, why)

    def test_a_record_that_points_to_itself(self):
        ok, why = self.same(caller(5, 4, 4), caller(5, 4, 4))          # *(sp+4) = sp+4, over the value
        self.assertTrue(ok, why)


if __name__ == '__main__':
    unittest.main()
