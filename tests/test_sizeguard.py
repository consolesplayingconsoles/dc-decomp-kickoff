#!/usr/bin/env python3
"""The generator's check that a function's branches stay inside its listed size looks at code only
(scripts/tools/5-generated/gen_equiv/gen_core.py listed_size_guard). No game data, no compiler. Stdlib only.

A branch that lands past the listed size means the size is short, and the function is not read. The check went over every word of
the listing: a constant after the return that decodes as a `bra` (a float, a table word) stopped a function whose code never leaves
it. Only the instructions control flow reaches from the entry are judged (shdis.reachable).
"""
import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
TOOLS = os.path.join(SCRIPTS, 'tools')
BASE = 0x8C010000
NOP, RTS = 0x0009, 0x000B
FAR = BASE + 0x400                     # past everything listed


def bra(at, to):
    return 0xA000 | ((to - at - 4) // 2 & 0xFFF)


class TestSizeGuard(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore_modules, modules)
        for name in [n for n, m in sys.modules.items() if (getattr(m, '__file__', None) or '').startswith(SCRIPTS)]:
            del sys.modules[name]
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        os.chdir(tmp)
        sys.path[:0] = [os.path.join(TOOLS, '5-generated', 'gen_equiv'), os.path.join(TOOLS, '5-generated'), TOOLS]

    @staticmethod
    def _restore_modules(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def guard(self, words):
        """listed_size_guard on a function `f` made of these words, with the listing the generator reads (every word decoded)."""
        open('1ST_READ.BIN', 'wb').write(b''.join(struct.pack('<H', w) for w in words) + b'\x09\x00' * 0x200)
        open('BASE', 'w').write('%08X\n' % BASE)
        open('functions.txt', 'w').write('F %08x %d f\n' % (BASE, 2 * len(words)))
        import gen_core
        import shdis
        ins = []
        for i, w in enumerate(words):
            text, _, _, target = shdis.decode(w, BASE + 2 * i)
            mn, _, ops = text.partition(' ')
            ins.append((mn, ops + (' 0x%08x' % target if target is not None else ''), BASE + 2 * i))
        return gen_core, lambda: gen_core.listed_size_guard('f', ins)

    def test_constant_after_the_return_that_decodes_as_a_branch_is_not_judged(self):
        # mov #1,r0 / rts / nop / a constant word that decodes as `bra` to far past the function
        gen_core, check = self.guard([0xE001, RTS, NOP, bra(BASE + 6, FAR)])
        try:
            check()
        except gen_core.Skip as e:
            self.fail('a word no control flow reaches is not a branch of the function: %s' % e)

    def test_branch_of_the_code_past_the_listed_size_is_still_refused(self):
        # tst r4,r4 / bt 0x40 / rts / nop: the function's own branch leaves its listed size (8 bytes)
        gen_core, check = self.guard([0x2448, 0x8900 | ((BASE + 0x40 - (BASE + 2) - 4) // 2 & 0xFF), RTS, NOP])      # bt 0x40
        with self.assertRaises(gen_core.Skip, msg='a branch the code takes past its listed size: the size may be short'):
            check()


if __name__ == '__main__':
    unittest.main()
