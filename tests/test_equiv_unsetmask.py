#!/usr/bin/env python3
"""A case whose original copies a frame word it never set into its results is compared on everything else (scripts/tools/sim/equiv.py
unset_mask, apply_mask). No game data, no compiler: synthetic machine code. Stdlib only.

A case whose original result changes with a frame word it never set is set aside (tests/test_equiv_framestack). A routine that copies
such a word into every output it writes then had every case set aside and failed with nothing compared. When the original runs the
same path with that word changed (the same addresses written in the same sizes, the same calls), only the values that changed are
left out, on both sides, and the rest is compared; a branch that only picks which value is written or passed is such a path. A
path that changes with the word, including only on its sign, or a case with nothing left to compare, is set aside as before.

    copies     the unset word written to *r4, 5 to *(r4+4): C right on *(r4+4) is EQUIVALENT, wrong there DIFFERS
    branches   a write only when the unset word is not 0: set aside
    sign       a write only when the unset word is negative: set aside (the fills include a negative one)
    select     the unset word's sign picks 0 or 1 for *r4, 5 to *(r4+4): compared like copies
    only       the unset word is the only result: set aside
"""
import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
BASE = 0x0C010000
W = lambda *ws: struct.pack('<%dH' % len(ws), *ws)
# add #-8,r15 / mov.l @r15,r1 / mov.l r1,@r4 / mov #5,r2 / mov.l r2,@(4,r4) / add #8,r15 / rts / nop
COPIES = W(0x7FF8, 0x61F2, 0x2412, 0xE205, 0x1421, 0x7F08, 0x000B, 0x0009)
# mov #7,r1 / mov.l r1,@r4 / mov #5,r2 / mov.l r2,@(4,r4) / rts / nop: the C, its own value where the original copies the unset word
C_RIGHT = W(0xE107, 0x2412, 0xE205, 0x1421, 0x000B, 0x0009)
C_WRONG = W(0xE107, 0x2412, 0xE206, 0x1421, 0x000B, 0x0009)
# add #-8,r15 / mov.l @r15,r1 / tst r1,r1 / bt +1 / mov #5,r2 / mov.l r2,@r4 / add #8,r15 / rts / nop
BRANCHES = W(0x7FF8, 0x61F2, 0x2118, 0x8901, 0xE205, 0x2422, 0x7F08, 0x000B, 0x0009)
# add #-8,r15 / mov #6,r3 / mov.l r3,@(4,r4) / mov.l @r15,r1 / cmp/pz r1 / bt +1 / mov #5,r2 / mov.l r2,@r4 / add #8,r15 / rts / nop
SIGN = W(0x7FF8, 0xE306, 0x1431, 0x61F2, 0x4111, 0x8901, 0xE205, 0x2422, 0x7F08, 0x000B, 0x0009)
# add #-8,r15 / mov.l @r15,r1 / cmp/pz r1 / bf +1 / bra +1 / mov #0,r2 / mov #1,r2 / mov.l r2,@r4 / mov #5,r2 / mov.l r2,@(4,r4) /
# add #8,r15 / rts / nop: r2 = word < 0 ? 1 : 0, by a branch
SELECT = W(0x7FF8, 0x61F2, 0x4111, 0x8B01, 0xA001, 0xE200, 0xE201, 0x2422, 0xE205, 0x1421, 0x7F08, 0x000B, 0x0009)
# add #-8,r15 / mov.l @r15,r0 / add #8,r15 / rts / nop
ONLY = W(0x7FF8, 0x60F2, 0x7F08, 0x000B, 0x0009)
PARTS = [('copies', COPIES), ('c_right', C_RIGHT), ('c_wrong', C_WRONG), ('branches', BRANCHES), ('sign', SIGN), ('select', SELECT), ('only', ONLY)]


class UnsetMask(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        os.chdir(self.tmp)
        self.at, code = {}, b''
        for name, part in PARTS:
            self.at[name] = (len(code), len(part))
            code += part
        with open('1ST_READ.BIN', 'wb') as f:
            f.write(code + b'\x09\x00' * 32)
        with open('BASE', 'w') as f:
            f.write('%08X\n' % BASE)
        with open('functions.txt', 'w') as f:
            f.write(''.join('F %08x %d %s\n' % (BASE + off, size, name) for name, (off, size) in self.at.items()))
        sys.path[:0] = [os.path.join(TOOLS, 'sim'), TOOLS, os.path.join(TOOLS, '5-generated', 'gen_equiv')]
        import toolpath  # noqa: F401
        import sh4sim
        import equiv
        self.sim, self.equiv = sh4sim, equiv

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def case(self, name, unset='05000000'):
        off, size = self.at[name]
        return {'exe': '1ST_READ.BIN', 'base': '%08X' % BASE, 'entry': '%08X' % (BASE + off), 'end': '%08X' % (BASE + off + size),
                'regs': {'r4': '0C800000'}, 'poke': {'0DFFFEF8': unset}}

    def mask(self, name, unset='05000000'):
        case = self.case(name, unset)
        orig = self.sim.run(case, self.tmp)
        rerun = lambda c: self.sim.run(c, self.tmp)
        self.assertTrue(self.equiv.caller_stack(case, orig, rerun, ['r0'], {}), 'the original\'s result depends on the unset word')
        return case, orig, self.equiv.unset_mask(case, orig, rerun, ['r0'])

    def verdict(self, orig, c_name, mask):
        mine = self.sim.run(self.case(c_name), self.tmp)
        return self.equiv.same(self.equiv.apply_mask(orig, mask), self.equiv.apply_mask(mine, mask), ['r0'], {})[0]

    def test_copied_word_is_left_out_and_the_rest_compared(self):
        case, orig, mask = self.mask('copies')
        self.assertIsNotNone(mask, 'the same path with the word changed: the case is compared')
        self.assertTrue(self.verdict(orig, 'c_right', mask), 'C that writes its own value where the original copies the unset word, and the rest the same: EQUIVALENT')
        self.assertFalse(self.verdict(orig, 'c_wrong', mask), 'C wrong on a word the unset word does not reach: DIFFERS')

    def test_path_that_changes_with_the_word_is_set_aside(self):
        _, _, mask = self.mask('branches', unset='00000000')
        self.assertIsNone(mask, 'a write only when the word is not 0: the path depends on it, the case is set aside')

    def test_path_that_changes_with_its_sign_is_set_aside(self):
        _, _, mask = self.mask('sign', unset='0000803F')
        self.assertIsNone(mask, 'a write only when the word is negative: one of the changed words must be negative')

    def test_branch_that_only_picks_a_value_is_compared(self):
        case, orig, mask = self.mask('select')
        self.assertIsNotNone(mask, 'a branch on the sign that picks the value written, the same writes and calls: the case is compared')
        self.assertTrue(self.verdict(orig, 'c_right', mask), 'C right on the word the branch does not reach: EQUIVALENT')
        self.assertFalse(self.verdict(orig, 'c_wrong', mask), 'C wrong on the word the branch does not reach: DIFFERS')

    def test_nothing_left_to_compare_is_set_aside(self):
        _, _, mask = self.mask('only')
        self.assertIsNone(mask, 'the unset word is the only result: nothing is left to compare')


if __name__ == '__main__':
    unittest.main()
