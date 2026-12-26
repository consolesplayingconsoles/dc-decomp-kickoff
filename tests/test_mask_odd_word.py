#!/usr/bin/env python3
"""The literal pool words the masked comparison leaves out (scripts/tools/1-2-baseline/sdk_masked.py mask) for a function that
starts 2 past a multiple of 4. No game data. Stdlib only.

A `mov.l @(disp,pc)` rounds its target down to a multiple of 4 of the address, not of the offset in the function: from such a
start its pool is 2 bytes further on. Masked from the offset, half of the pool word stayed in the comparison, and the word
before it, an instruction or the half of another long, was left out.
"""
import os
import struct
import sys
import unittest

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL, "scripts", "tools", "4-boosts"))
sys.path.insert(0, os.path.join(SKILL, "scripts", "tools", "1-2-baseline"))
sys.path.insert(0, os.path.join(SKILL, "scripts", "tools"))
import sdk_masked  # noqa: E402
import sibling_names  # noqa: E402

BASE = 0x0C010000
LOAD0, RTS, NOP, MOV = 0xD100, 0x000B, 0x0009, 0xE203      # mov.l @(0,pc),r1 ; rts ; nop ; mov #3,r2


class MaskOddWord(unittest.TestCase):
    def test_start_on_a_multiple_of_4(self):
        ws = (LOAD0, RTS, 0x3450, 0x0C12, MOV)
        self.assertEqual(sdk_masked.mask(ws), (0xD100, RTS, None, None, MOV))
        self.assertEqual(sdk_masked.mask(ws, BASE), sdk_masked.mask(ws))

    def test_start_2_past_a_multiple_of_4(self):
        # at BASE + 2 the load reads ((BASE + 2 + 4) & ~3) = BASE + 4, the second word of the function
        ws = (LOAD0, 0x3450, 0x0C12, MOV)
        self.assertEqual(sdk_masked.mask(ws, BASE + 2), (0xD100, None, None, MOV))

    def test_the_function_mask_takes_the_address_too(self):
        ws = (LOAD0 | 1, RTS, NOP, 0x3450, 0x0C12, NOP)
        self.assertEqual(sdk_masked.mask_function(ws, BASE + 2)[3:5], (None, None))

    def test_a_tool_that_masks_code_of_the_game_gives_its_address(self):
        """two copies of one function, each 2 past a multiple of 4, whose pools hold different addresses"""
        one = struct.pack("<8H", LOAD0 | 1, RTS, NOP, 0x3450, 0x0C12, NOP, NOP, NOP)
        two = struct.pack("<8H", LOAD0 | 1, RTS, NOP, 0x9A80, 0x0C67, NOP, NOP, NOP)
        exe = struct.pack("<H", NOP) + one + two
        self.assertEqual(sibling_names.body(exe, BASE, BASE + 2, 16), sibling_names.body(exe, BASE, BASE + 18, 16))


if __name__ == "__main__":
    unittest.main()
