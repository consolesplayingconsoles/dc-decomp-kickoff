#!/usr/bin/env python3
"""A parameter that reaches an address through variables is drawn as an address (scripts/tools/5-generated/gen_equiv/gen_drv.py
address_params, tests). No game data, no compiler. Stdlib only.

A parameter named in an address, or copied straight into a variable named there (`t0 = a4`), was drawn as an address: RAM, with memory
filled behind it. One that reached the address in two steps (`R5 = a5; R9 = (R9 + R5)`, the address `(R9 + 0x0)`) was drawn as a plain
number, so the loads went outside RAM, where the check compares every access in order: the compiler's order of two loads of one pair
differed from the original's, and the C was failed for a pointer the game never passes. The flat form's locals were also renamed into
shared slots before drawing (R9 as v0_3), so even the one-step rule found nothing: the names the addresses use are looked up in the text
as it was before the renaming.

    chain      a parameter added in through two assignments is an address
    index      a parameter that is only scaled on the way (a6 << 5) is not
    flag       a parameter compared on the way (t1 = a7 == 0) is not
    kept       build keeps the text with the addresses' names (c.draw_src), and tests reads the addresses there
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
GEN = os.path.join(TOOLS, '5-generated', 'gen_equiv')

TEXT = ('    R5 = a5;\n'
        '    R9 = t16;\n'
        '    R9 = ((R9 + R5));\n'
        '    t16 = (t15 << 5);\n'
        '    R10 = ((a6 << 5) + R11);\n'
        '    t1 = (a7 == 0);\n'
        '    R11 = (t1 + 0x4);\n')
ADDRS = [('e', '(R9 + 0x0)'), ('e', '((R9 + 0x0) + 4)'), ('e', '(R10 + 0x8)')]


class TestDrawBase(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        os.chdir(tmp.name)
        for name, data in (('functions.txt', b'F 0c010000 4 f\n'), ('BASE', b'0C010000\n'), ('1ST_READ.BIN', b'\x0b\x00\x09\x00' * 8)):
            with open(name, 'wb') as f:
                f.write(data)
        sys.path[:0] = [GEN, os.path.join(GEN, '..'), os.path.join(TOOLS, 'sim'), TOOLS]
        import toolpath  # noqa: F401
        import gen_drv
        self.gd = gen_drv

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def test_chain(self):
        self.assertIn(5, self.gd.address_params(ADDRS, TEXT), 'a5 reaches the address through R5 and R9')

    def test_index(self):
        self.assertNotIn(6, self.gd.address_params(ADDRS, TEXT), 'a6 is only scaled on its way: an index')

    def test_flag(self):
        self.assertNotIn(7, self.gd.address_params(ADDRS, TEXT), 'a7 is compared on its way: a flag')

    def test_number(self):
        # a register of the flat form holds one value after another: R6 is a6, a count that is masked, then a pointer added into an
        # address. a6 is a number: drawn as a pointer its masked count was 0 and the loop wrapped
        text = ('    R6 = a6;\n'
                '    R1 = ((R6 & 0x3FFF));\n'
                '    R6 = (t146);\n'
                '    R12 = ((R6 + 0x4));\n') + TEXT
        got = self.gd.address_params(ADDRS + [('e', '(R12 + 0x0)')], text)
        self.assertNotIn(6, got, 'a6 is masked as it comes in: a number, though its register later holds a pointer')
        self.assertIn(5, got, 'a5 is still the base')

    def test_shift(self):
        # a shift amount behind a cast and a minus (a digit picked from a word, digit count a6) is a number: drawn as a pointer the count
        # was 0x0C820000 and every case ran to the step limit
        text = '    t18 = ((a6 - 1) << 2);\n'
        addrs = [('e', '((((unsigned int)t19 << (int)(-t18)) & 0xF) + 0x8C2AF138)')]
        self.assertNotIn(6, self.gd.address_params(addrs, text), 'a6 only sets a shift amount')

    def test_spilled(self):
        # a parameter stored in a stack word and read back from it (the pointer of a strip walked two bytes at a time) is an address:
        # drawn as a number its strip lengths read 0, the count below them went negative and the original never finished
        text = ('    *(unsigned int *)(((int)stk + 4)) = a4;\n'
                '    *(unsigned int *)(((int)stk + 12)) = (a6 & 0x3FFF);\n'
                '    t13 = *(int *)(((int)stk + 4));\n'
                '    *(unsigned int *)(((int)stk + 4)) = (t13 + 0x2);\n'
                '    t14 = *(int *)(((int)stk + 12));\n')
        addrs = [('e', '((int)stk + @@F:-52@@)'), ('e', '(((t13 + 0x2) - 2) + 0x0)'), ('e', '(t14 + 0x0)')]
        got = self.gd.address_params(addrs, text)
        self.assertIn(4, got, 'a4 reaches the address through the stack word at stk + 4')
        self.assertNotIn(6, got, 'a6 is masked on its way into its stack word: a number')

    def test_kept(self):
        src = open(os.path.join(GEN, 'gen_drv.py'), encoding='utf-8').read()
        build = src[src.index('def _build('):src.index('def register_locals(')]
        self.assertLess(build.index('c.draw_src=src'), build.index('splitflat.split('), 'draw_src is kept before the renaming')
        self.assertIn("address_params(c.mem_addrs,getattr(c,'draw_src',None) or src)", src)


if __name__ == '__main__':
    unittest.main()
