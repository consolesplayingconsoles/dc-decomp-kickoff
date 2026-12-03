#!/usr/bin/env python3
"""A function that stores into its own code or literal pool has no C form (scripts/tools/5-generated/classify.py no_c_form,
stores_own_pool). An exception-entry stub keeps the interrupted r0 in its own pool (a store through the address mova gave) and jumps
on; classify passed it as C, the reader then stopped on it ("read r0") and it stayed in the remaining count as work. A handler that
only returns with rte is C (`#pragma interrupt`) and is not flagged. No game data. Stdlib only.

    ownpool    a store through the address mova gave (its own code or pool): no C form, the reason says so
    rte        a handler that saves, restores and returns with rte: not flagged by this rule
    plain      a function that returns with rts and stores nowhere of its own: not flagged
"""
import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS5 = os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '5-generated')
BASE = 0x0C010000


def words(*ws):
    return b''.join(struct.pack('<H', w) for w in ws)


RTE = words(0x4F22,   # sts.l pr,@-r15
            0x2F06,   # mov.l r0,@-r15
            0x60F6,   # mov.l @r15+,r0
            0x4F26,   # lds.l @r15+,pr
            0x002B,   # rte
            0x0009)   # nop
OWNPOOL = words(0xC701,   # mova @(08,pc),r0
                0x2012,   # mov.l r1,@r0
                0x000B,   # rts
                0x0009,   # nop
                0x0000, 0x0000)
PLAIN = words(0x6043,     # mov r4,r0
              0x000B,     # rts
              0x0009)     # nop


class TestExceptionStub(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        os.chdir(tmp)
        sys.path.insert(0, TOOLS5)
        sys.modules.pop('classify', None)
        import classify
        self.classify = classify

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def why(self, code, size=None):
        open('functions.txt', 'w').write('F %08x %d fn\n' % (BASE, size or len(code)))
        return self.classify.no_c_form(code, BASE, BASE, size or len(code))

    def test_rte(self):
        got = self.why(RTE)
        self.assertFalse(any('its own' in w for w in got), 'a handler is C with #pragma interrupt: %r' % got)

    def test_ownpool(self):
        got = self.why(OWNPOOL, size=8)
        self.assertTrue(any('its own' in w for w in got), 'stores into its own pool: no C form: %r' % got)

    def test_plain(self):
        got = self.why(PLAIN)
        self.assertFalse(any('its own' in w for w in got), 'an ordinary function: %r' % got)


if __name__ == '__main__':
    unittest.main()
