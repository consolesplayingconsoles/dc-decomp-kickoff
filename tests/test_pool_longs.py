#!/usr/bin/env python3
"""The longs a function loads from its literal pool (scripts/tools/1-2-baseline/sdk_masked.py pool_longs, and
scripts/tools/4-boosts/port_equiv.py pool_of, which pairs them between two decomps). No game data. Stdlib only.

    aligned    a function on a multiple of 4: `mov.l @(disp,pc)` at instruction i reads ((2i + 4) & ~3) + 4 x disp
    odd_word   the same instructions 2 bytes further on read their pool 2 bytes further on too: the target is rounded
               on the address, not on the offset inside the function (read from the offset, the long came out as the
               halves of two neighbours)
    own_only   a function's size is in bytes and its instructions are half as many: the loads of the function after
               it are not its own
"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SKILL, 'scripts', 'tools', '4-boosts'))
sys.path.insert(0, os.path.join(SKILL, 'scripts', 'tools', '1-2-baseline'))
sys.path.insert(0, os.path.join(SKILL, 'scripts', 'tools'))
import port_equiv  # noqa: E402
import sdk_masked  # noqa: E402

BASE = 0x0C010000
LOAD0, RTS, NOP = 0xD100, 0x000B, 0x0009      # mov.l @(0,pc),r1 ; rts ; nop


def image(start):
    """two functions of 8 bytes, the first at offset start: load, rts, nop, nop; then their two longs on multiples of 4"""
    code = struct.pack('<8H', LOAD0, RTS, NOP, NOP, LOAD0 | 2, RTS, NOP, NOP)
    buf = b'\x09\x00' * (start // 2) + code
    buf += b'\x09\x00' * ((-len(buf) % 4) // 2)
    first = (start + 4) & ~3                                  # where the first function's load points
    buf = bytearray(buf + b'\x00' * 32)
    struct.pack_into('<I', buf, first, 0x0C123450)
    second = ((start + 8 + 4) & ~3) + 8                       # the second function's, disp 2
    struct.pack_into('<I', buf, second, 0x0C6789A0)
    return bytes(buf)


class PoolLongs(unittest.TestCase):
    def test_aligned(self):
        buf = image(0)
        self.assertEqual(sdk_masked.pool_longs(buf, 0, 4, BASE), {0: 0x0C123450})
        self.assertEqual(sdk_masked.pool_longs(buf, 0, 4), {0: 0x0C123450})

    def test_odd_word(self):
        buf = image(2)
        self.assertEqual(sdk_masked.pool_longs(buf, 2, 4, BASE + 2), {0: 0x0C123450})

    def test_own_only(self):
        for start in (0, 2):
            r = {'exe': image(start), 'base': BASE}
            self.assertEqual(port_equiv.pool_of(r, BASE + start, 8), {0: 0x0C123450})
            self.assertEqual(port_equiv.pool_of(r, BASE + start + 8, 8), {0: 0x0C6789A0})


if __name__ == '__main__':
    unittest.main()
