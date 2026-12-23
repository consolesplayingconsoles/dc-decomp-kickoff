#!/usr/bin/env python3
"""asmcallers: original code that reads a register a C function was called and left, where C promises nothing (r1-r7 and the
others a callee may change, or r0 after a function that returns nothing). equiv.py proves only what a C caller sees, so such a
C function passes and the original code around it breaks. Built from a few made-up instruction words; no game data. Stdlib only.

    direct     a call by a pool constant: a read of r4 after it is listed, a read of r0 (its result) is not
    table      a call through a table of function addresses (a base from the pool, an index, mov.l @(r0,Rn)): each C function in
               the table is followed like a direct call; the base may have an offset added first and be moved to another register, and code
               functions.txt does not list may sit between its entries"""
import os
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '8-build', 'asmcallers.py')
BASE = 0x8C010000


def run(words, functions, c_functions):
    """asmcallers.py in a temporary game folder: words is the image from BASE (16-bit instructions, or ('L', value) for a
    32-bit word), functions [(address, size, name)], c_functions the names with proven C (int results). (exit code, output)"""
    with tempfile.TemporaryDirectory() as d:
        image = b''.join(struct.pack('<I', w[1]) if isinstance(w, tuple) else struct.pack('<H', w) for w in words)
        with open(os.path.join(d, '1ST_READ.BIN'), 'wb') as f:
            f.write(image + b'\x09\x00' * 16)
        with open(os.path.join(d, 'BASE'), 'w') as f:
            f.write('%08X\n' % BASE)
        with open(os.path.join(d, 'layout.txt'), 'w') as f:
            f.write('game %08X %08X\n' % (BASE & 0x1FFFFFFF, (BASE & 0x1FFFFFFF) + 0x100))
        with open(os.path.join(d, 'functions.txt'), 'w') as f:
            f.writelines('F %08x %d %s\n' % fn for fn in functions)
        os.makedirs(os.path.join(d, 'tests'))
        os.makedirs(os.path.join(d, 'src'))
        with open(os.path.join(d, 'tests', 'equivalent.txt'), 'w') as f:
            f.writelines(n + '\n' for n in c_functions)
        with open(os.path.join(d, 'src', 'a.c'), 'w') as f:
            f.writelines('int %s(int a4)\n{\n    return a4;\n}\n' % n for n in c_functions)
        r = subprocess.run([sys.executable, TOOL], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        return r.returncode, r.stdout


# a handler at BASE + 0x20 that moves r4 on: rts; add #4,r4 (and a second one at + 0x24: rts; add #8,r4)
HANDLERS = [0x000B, 0x7404, 0x000B, 0x7408]


def direct(read):
    """the caller at BASE: calls the handler by a pool constant, then runs `read`"""
    return [0x4F22,              # sts.l pr,@-r15
            0xD303,              # mov.l @(pool),r3     the pool word at BASE + 0x10
            0x430B,              # jsr @r3
            0x0009,              # nop
            read,
            0x4F26,              # lds.l @r15+,pr
            0x000B,              # rts
            0x0009,              # nop
            ('L', BASE + 0x20),  # the pool: the handler
            0x0009, 0x0009, 0x0009, 0x0009, 0x0009, 0x0009] + HANDLERS


def table(offset, copy=False, gap=False):
    """the caller at BASE: loads a table's base from the pool, adds r5 to it when offset, loads an entry with mov.l @(r0,r14),r3
    and calls it, then reads r4 (mov.w @r4,r0); the table at BASE + 0x30 holds the two handlers"""
    return [0x4F22,                         # sts.l pr,@-r15
            0xDE05,                         # mov.l @(pool),r14     the pool word at BASE + 0x18
            0x3E5C if offset else 0x0009,   # add r5,r14
            0x6DE3 if copy else 0xE000,     # mov r14,r13 (the base moved to r13), or mov #0,r0
            0x63D2 if copy else 0x03EE,     # mov.l @r13,r3, or mov.l @(r0,r14),r3
            0x430B,                         # jsr @r3
            0x0009,                         # nop
            0x6041,                         # mov.w @r4,r0          reads the r4 the handler left
            0x4F26,                         # lds.l @r15+,pr
            0x000B,                         # rts
            0x0009, 0x0009,                 # nop; padding
            ('L', BASE + 0x30),             # the pool: the table
            0x0009, 0x0009] + HANDLERS + [0x0009] * 4 + ([('L', BASE + 0x20), ('L', BASE + 0x28), ('L', BASE + 0x24), ('L', 0)] if gap else
                                               [('L', BASE + 0x20), ('L', BASE + 0x24), ('L', 0)])


FUNCTIONS = [(BASE, 0x14, 'caller'), (BASE + 0x20, 4, 'handler'), (BASE + 0x24, 4, 'handler2')]
TABLE_FUNCTIONS = [(BASE, 0x1C, 'caller'), (BASE + 0x20, 4, 'handler'), (BASE + 0x24, 4, 'handler2')]


class Direct(unittest.TestCase):
    def test_a_register_read_after_a_c_call_is_listed(self):
        code, out = run(direct(0x6041), FUNCTIONS, ['handler'])          # mov.w @r4,r0
        self.assertEqual(code, 1, 'a read of r4 after a C call must fail the check: %s' % out)
        self.assertIn('handler', out.split('left registers read by')[0], 'the C function must be named: %s' % out)
        self.assertIn('r4@%08X' % (BASE + 8), out, 'the read must be named with its address: %s' % out)

    def test_the_result_register_is_not_listed(self):
        code, out = run(direct(0x6103), FUNCTIONS, ['handler'])          # mov r0,r1
        self.assertEqual(code, 0, 'r0 after a function that returns int is its result, not a register C left: %s' % out)

    def test_original_code_callee_is_not_listed(self):
        code, out = run(direct(0x6041), FUNCTIONS, [])
        self.assertEqual(code, 0, 'a callee that stays original code leaves r4 as the caller expects: %s' % out)


class Table(unittest.TestCase):
    def test_each_c_function_in_a_called_table_is_followed(self):
        code, out = run(table(False), TABLE_FUNCTIONS, ['handler', 'handler2'])
        self.assertEqual(code, 1, 'a read of r4 after a call through a table of C functions must fail the check: %s' % out)
        for n in ('handler', 'handler2'):
            self.assertTrue(any(l.startswith(n + ' ') for l in out.splitlines()), '%s, in the table, must be listed: %s' % (n, out))

    def test_a_base_with_an_offset_added_is_still_the_table(self):
        code, out = run(table(True), TABLE_FUNCTIONS, ['handler'])
        self.assertEqual(code, 1, 'the base plus an index register is still read as the table: %s' % out)
        self.assertIn('r4@%08X' % (BASE + 0xE), out, 'the read after the call must be listed: %s' % out)

    def test_a_table_base_copied_to_another_register_is_followed(self):
        code, out = run(table(True, copy=True), TABLE_FUNCTIONS, ['handler'])
        self.assertEqual(code, 1, 'a base moved to another register and loaded from must still be read as the table: %s' % out)
        self.assertIn('r4@%08X' % (BASE + 0xE), out, 'the read after the call must be listed: %s' % out)

    def test_unlisted_code_in_the_table_does_not_end_it(self):
        code, out = run(table(False, gap=True), TABLE_FUNCTIONS, ['handler2'])
        self.assertTrue(any(l.startswith('handler2 ') for l in out.splitlines()),
                        'a C function after an entry functions.txt does not list is still in the table: %s' % out)

    def test_original_code_in_the_table_is_not_listed(self):
        code, out = run(table(False), TABLE_FUNCTIONS, [])
        self.assertEqual(code, 0, 'handlers that stay original code leave r4 as the caller expects: %s' % out)


if __name__ == '__main__':
    unittest.main()
