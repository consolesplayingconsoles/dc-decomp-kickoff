#!/usr/bin/env python3
"""A call's result is not folded into a later use past a load (scripts/tools/5-generated/gen_equiv/gen_drv.py inline_single).
No game data, no compiler. Stdlib only.

The original called a library routine with a pointer to its frame, then read a word of that buffer, then stored the call's result:
`jsr / mov r15,r5 / mov.l @(24,r15),r3 / mov.l r0,@r2`. The generator wrote the call as a statement where the original makes it
and folded its result into the store, which put the call after the read: the C read the word before the routine filled it, took a
stale status, and on the console an object took a second sound slot and the game later stopped on a null owner. A call may write
any memory it can reach, so it moves past no line that reads memory.

    load       a call stays before a load that follows it (a frame word, a global)
    plain      a call is still folded past a line that reads no memory
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
GEN = os.path.join(TOOLS, '5-generated', 'gen_equiv')


class TestInlineCallLoad(unittest.TestCase):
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

    def fold(self, middle):
        body = ['    t18 = getstat(t14, ((int)stk + 0));', middle, '    *(unsigned int *)0x8C2CBA78 = t18;']
        out = self.gd.inline_single(list(body), ['int t18;', 'int t19;'])
        return '\n'.join(out)

    def test_load(self):
        for middle in ('    t19 = *(int *)(((int)stk + 24));', '    t19 = *(int *)0x8C2CBA80;', '    t19 = ((struct o14_int *)(a4))->v;'):
            got = self.fold(middle)
            self.assertLess(got.index('getstat('), got.index('t19 = '), 'the call stays before the read: %s' % middle)

    def test_plain(self):
        got = self.fold('    t19 = (a4 + 1);')
        self.assertIn('*(unsigned int *)0x8C2CBA78 = (getstat(', got, 'nothing read in between: folded as before')


if __name__ == '__main__':
    unittest.main()
