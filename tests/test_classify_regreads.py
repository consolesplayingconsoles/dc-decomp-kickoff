#!/usr/bin/env python3
"""Which registers a function takes from its caller (scripts/tools/5-generated/classify.py, register_inputs and entry_input).
A register read before the function wrote it is an input of a custom calling convention, which C cannot say, so the function is
listed as having no C form. Two shapes of plain compiled C were read that way:

    a pop used as a load      the function pushes a value and pops it into another register: that register is written
    a result without a read   subc rN,rN, xor rN,rN and sub rN,rN give a result that does not depend on what rN held

No game data. Stdlib only.
"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '5-generated'))
import classify  # noqa: E402

BASE = 0x0C010000
NOP, RTS = 0x0009, 0x000B
PUSH_R4, PUSH_R8 = 0x2F46, 0x2F86          # mov.l rN,@-r15
POP_R2, POP_R8 = 0x62F6, 0x68F6            # mov.l @r15+,rN
MOV_R2_R0, MOV_R8_R0, MOV_R1_R0 = 0x6023, 0x6083, 0x6013
SUBC_R0_R0, XOR_R1_R1, SUB_R2_R2 = 0x300A, 0x211A, 0x3228


def code(*ws):
    return b''.join(struct.pack('<H', w) for w in ws)


class RegisterInputs(unittest.TestCase):
    def inputs(self, *ws):
        exe = code(*ws)
        return classify.register_inputs(exe, BASE, BASE, len(exe))

    def test_pop_of_a_pushed_value_writes_the_register(self):
        got = self.inputs(PUSH_R4, POP_R2, MOV_R2_R0, RTS, NOP)
        self.assertEqual(got, [], 'r2 is loaded by a pop of the r4 the function pushed: not a value of the caller')

    def test_restore_of_a_saved_register_does_not_write_it(self):
        got = self.inputs(PUSH_R8, MOV_R8_R0, POP_R8, RTS, NOP)
        self.assertEqual(got, [8], 'r8 is read as the caller left it; its restore does not make it written')


class EntryInput(unittest.TestCase):
    def reads(self, *ws):
        exe = code(*ws)
        return classify.entry_input(exe, BASE, BASE, len(exe))

    def test_subc_of_a_register_with_itself_is_not_a_read(self):
        self.assertFalse(self.reads(SUBC_R0_R0, RTS, NOP), 'subc r0,r0 gives 0 or -1 from the T flag, whatever r0 held')

    def test_xor_of_a_register_with_itself_is_not_a_read(self):
        self.assertFalse(self.reads(XOR_R1_R1, RTS, NOP), 'xor r1,r1 gives 0, whatever r1 held')

    def test_sub_of_a_register_from_itself_is_not_a_read(self):
        self.assertFalse(self.reads(SUB_R2_R2, RTS, NOP), 'sub r2,r2 gives 0, whatever r2 held')

    def test_a_copy_from_an_unwritten_register_is_a_read(self):
        self.assertTrue(self.reads(MOV_R1_R0, RTS, NOP), 'mov r1,r0 reads the r1 the caller left')


if __name__ == '__main__':
    unittest.main()
