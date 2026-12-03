#!/usr/bin/env python3
"""A case whose original copies a callee-saved register it never set into its results is compared on everything else
(scripts/tools/sim/equiv.py saved_dependent, saved_mask). No game data, no compiler: synthetic machine code. Stdlib only.

r8-r14 and fr12-fr15 hold the caller's values on entry. A routine that stores one before anything sets it writes what its caller left
there: no input the game controls, and C has an uninitialised local there, with a value of its own. Every case of such a routine
differed on that word and nothing else, so it could not be proven. The frame words a function reads unset are handled the same way
(tests/test_equiv_unsetmask): the original runs again with those registers changed, and when it takes the same path, the values that
changed are left out on both sides and the rest is compared; a path that changes with them is set aside.

    copies     the entry r9 written to *r4, 5 to *(r4+4): C right on *(r4+4) is EQUIVALENT, wrong there DIFFERS
    branches   a write only when the entry r9 is 0: the case depends on it, and is set aside
    unread     a routine that never reads r9: no dependence
    buffer     the entry r9 and 5 in a stack buffer handed to a call: the word r9 reaches is left out of what the call is compared
               on, C right on the other word is EQUIVALENT, wrong there DIFFERS (the masks covered a call's registers and stack
               words, not the buffer it is handed nor what the callee reads through it)
    whole      the entry r9's low half stored as a word: its upper bytes are 0 for every value the reruns give r9, and the C's own
               value there is not; the whole store is left out, not only the bytes the reruns happened to change (a float taken
               from a vertex the caller's register picked kept its top byte across the reruns and failed right C)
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
# mov.l r9,@r4 / mov #5,r2 / mov.l r2,@(4,r4) / rts / nop
COPIES = W(0x2492, 0xE205, 0x1421, 0x000B, 0x0009)
# mov #7,r1 / mov.l r1,@r4 / mov #5,r2 / mov.l r2,@(4,r4) / rts / nop: the C, its own value where the original stores r9
C_RIGHT = W(0xE107, 0x2412, 0xE205, 0x1421, 0x000B, 0x0009)
C_WRONG = W(0xE107, 0x2412, 0xE206, 0x1421, 0x000B, 0x0009)
# tst r9,r9 / bf +1 / mov #5,r2 / mov.l r2,@r4 / rts / nop: *r4 written only when r9 is 0 (r2 is 0 otherwise, and not written)
BRANCHES = W(0x2998, 0x8B01, 0xE205, 0x2422, 0x000B, 0x0009)
# mov #5,r2 / mov.l r2,@r4 / rts / nop
UNREAD = W(0xE205, 0x2422, 0x000B, 0x0009)
# extu.w r9,r1 / mov.l r1,@r4 / mov #5,r2 / mov.l r2,@(4,r4) / rts / nop
EXTU = W(0x619D, 0x2412, 0xE205, 0x1421, 0x000B, 0x0009)
# mov #-1,r1 / mov.l r1,@r4 / mov #5 (or 6),r2 / mov.l r2,@(4,r4) / rts / nop: the C, its own value where the original stores r9's half
X_RIGHT = W(0xE1FF, 0x2412, 0xE205, 0x1421, 0x000B, 0x0009)
X_WRONG = W(0xE1FF, 0x2412, 0xE206, 0x1421, 0x000B, 0x0009)
CALLEE = W(0x000B, 0x0009)                    # rts / nop: takes a pointer to a stack buffer


def buffer_fn(first, second):
    """sts.l pr,@-r15 / add #-16,r15 / mov r15,r4 / <first word into *r4> / mov #second,r2 / mov.l r2,@(4,r4) / bsr callee / nop /
    add #16,r15 / lds.l @r15+,pr / rts / nop. first: mov.l r9,@r4 (0x2492), or mov #7,r1 / mov.l r1,@r4. The bsr is placed in setUp."""
    return [0x4F22, 0x7FF0, 0x64F3] + first + [0xE200 | second, 0x1421, 'BSR', 0x0009, 0x7F10, 0x4F26, 0x000B, 0x0009]


BUFS = [('buf', buffer_fn([0x2492], 5)), ('buf_right', buffer_fn([0xE107, 0x2412], 5)), ('buf_wrong', buffer_fn([0xE107, 0x2412], 6))]
PARTS = [('copies', COPIES), ('c_right', C_RIGHT), ('c_wrong', C_WRONG), ('branches', BRANCHES), ('unread', UNREAD)] + BUFS + \
        [('extu', EXTU), ('x_right', X_RIGHT), ('x_wrong', X_WRONG), ('callee', CALLEE)]


class UnsetRegs(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        os.chdir(self.tmp)
        self.at, size = {}, 0
        for name, part in PARTS:
            n = 2 * len(part) if isinstance(part, list) else len(part)
            self.at[name] = (size, n)
            size += n
        code = b''
        for name, part in PARTS:
            if isinstance(part, list):           # a word list: its bsr to the callee, now that the callee's place is known
                i = part.index('BSR')
                disp = (self.at['callee'][0] - (self.at[name][0] + 2 * i + 4)) // 2
                part = W(*[(0xB000 | disp & 0xFFF) if w == 'BSR' else w for w in part])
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

    def case(self, name):
        off, size = self.at[name]
        return {'exe': '1ST_READ.BIN', 'base': '%08X' % BASE, 'entry': '%08X' % (BASE + off), 'end': '%08X' % (BASE + off + size),
                'regs': {'r4': '0C800000'}}

    def run_(self, name):
        case = self.case(name)
        return case, self.sim.run(case, self.tmp), (lambda c: self.sim.run(c, self.tmp))

    def verdict(self, orig, c_name, mask, arity=None):
        mine = self.sim.run(self.case(c_name), self.tmp)
        return self.equiv.same(self.equiv.apply_mask(orig, mask), self.equiv.apply_mask(mine, mask), ['r0'], {}, arity)[0]

    def test_a_store_that_depends_on_a_saved_register_is_left_out_whole(self):
        case, orig, rerun = self.run_('extu')
        mask = self.equiv.saved_mask(case, orig, rerun, ['r0'])
        self.assertIsNotNone(mask, 'the same path with r9 changed: the case is compared')
        self.assertTrue(self.verdict(orig, 'x_right', mask), 'the whole word stored from r9 left out, not only its low half: EQUIVALENT')
        self.assertFalse(self.verdict(orig, 'x_wrong', mask), 'C wrong on a store r9 does not reach: DIFFERS')

    def test_a_saved_register_in_a_buffer_handed_to_a_call_is_left_out(self):
        case, orig, rerun = self.run_('buf')
        arity = {(BASE + self.at['callee'][0]) & 0x1FFFFFFF | 0x0C000000: (1, 0)}      # callee(void *): r4 points at the buffer
        self.assertTrue(self.equiv.saved_dependent(case, orig, rerun, ['r0'], {}, arity), 'the buffer the call gets changes with r9')
        mask = self.equiv.saved_mask(case, orig, rerun, ['r0'])
        self.assertIsNotNone(mask, 'the same path with r9 changed: the case is compared')
        self.assertFalse(self.verdict(orig, 'buf_right', None, arity), 'without the mask the buffer word taken from r9 differs')
        self.assertTrue(self.verdict(orig, 'buf_right', mask, arity), 'the buffer word r9 reaches left out, the rest the same: EQUIVALENT')
        self.assertFalse(self.verdict(orig, 'buf_wrong', mask, arity), 'C wrong on a buffer word r9 does not reach: DIFFERS')

    def test_a_copied_saved_register_is_left_out_and_the_rest_compared(self):
        case, orig, rerun = self.run_('copies')
        self.assertTrue(self.equiv.saved_dependent(case, orig, rerun, ['r0'], {}), 'what the original writes changes with the entry r9')
        mask = self.equiv.saved_mask(case, orig, rerun, ['r0'])
        self.assertIsNotNone(mask, 'the same path with r9 changed: the case is compared')
        self.assertFalse(self.verdict(orig, 'c_right', None), 'without the mask the word the original took from r9 differs')
        self.assertTrue(self.verdict(orig, 'c_right', mask), 'C that writes its own value where the original stores r9, and the rest the same: EQUIVALENT')
        self.assertFalse(self.verdict(orig, 'c_wrong', mask), 'C wrong on a word r9 does not reach: DIFFERS')

    def test_a_path_that_changes_with_a_saved_register_is_set_aside(self):
        case, orig, rerun = self.run_('branches')
        self.assertTrue(self.equiv.saved_dependent(case, orig, rerun, ['r0'], {}), 'the write happens only for one value of r9')
        self.assertIsNone(self.equiv.saved_mask(case, orig, rerun, ['r0']), 'the path depends on r9: nothing to mask, the case is set aside')

    def test_a_routine_that_never_reads_one_does_not_depend_on_it(self):
        case, orig, rerun = self.run_('unread')
        self.assertFalse(self.equiv.saved_dependent(case, orig, rerun, ['r0'], {}), 'r8-r14 and fr12-fr15 are never read')


if __name__ == '__main__':
    unittest.main()
