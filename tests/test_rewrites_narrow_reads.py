#!/usr/bin/env python3
"""A callee's definition is not narrower than what its original code reads (scripts/tools/5-generated/gen_equiv/rewrites.py
narrow_calls, narrow_cast_calls; narrow_unit runs them on every unit the generator writes, survey.py's included, and shrink.py
--passes narrow). No game data, no compiler: synthetic machine code. Stdlib only.

A wrapper that passes r4-r6 on to the routine it calls can be written in C with one parameter and still pass the check: the C
leaves r5 and r6 as they came, so they reach the routine all the same. Narrowing took that definition for the truth and dropped
two arguments at a caller whose cases never reached the call, so the check kept it, and the routine got leftover registers.

    reads    a callee whose original reads r4-r6 keeps its three arguments however few its definition declares, through a
             prototype and through a cast
    narrow   a callee whose original reads r4 only is still narrowed to its one-parameter definition
"""
import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
RTS, NOP = 0x000B, 0x0009
# mount: mov r4,r0 / add r5,r0 / add r6,r0 / rts / nop       one: mov r4,r0 / rts / nop
CODE = struct.pack('<5H', 0x6043, 0x305C, 0x306C, RTS, NOP) + b'\x09\x00' * 3 + struct.pack('<3H', 0x6043, RTS, NOP)
UNIT = ('int mount(int, int, int);\n'
        'int one(int, int, int);\n'
        'int f(int a4)\n'
        '{\n'
        '    int t0 = mount(a4, 0xC3CC820, 0x220);\n'
        '    int t1 = one(a4, 5, 6);\n'
        '    return t0 + t1;\n'
        '}\n')
CAST = '    t5 = ((int (*)(int, int, int))(mount))(a, b, c);\n'


class TestNarrowReads(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        os.chdir(self.tmp)
        for name, data in (('functions.txt', b'F 0c010000 10 mount\nF 0c010010 6 one\n'), ('BASE', b'0C010000\n'),
                           ('1ST_READ.BIN', CODE + b'\x09\x00' * 0x80)):
            with open(name, 'wb') as f:
                f.write(data)
        sys.path[:0] = [os.path.join(TOOLS, '5-generated', 'gen_equiv'), os.path.join(TOOLS, 'sim'), TOOLS]
        import toolpath  # noqa: F401
        import rewrites
        self.rw = rewrites
        self.defs = {'mount': ['int'], 'one': ['int']}

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def test_reads(self):
        got, names = self.rw.narrow_calls(UNIT, self.defs)
        self.assertIn('mount(a4, 0xC3CC820, 0x220)', got, 'the arguments mount reads were dropped')
        self.assertIn('int mount(int, int, int);', got)
        self.assertNotIn('mount', names)
        self.assertEqual(self.rw.narrow_cast_calls(CAST, self.defs), CAST, 'the cast call dropped the arguments mount reads')

    def test_narrow(self):
        got, names = self.rw.narrow_calls(UNIT, self.defs)
        self.assertIn('one(a4)', got)
        self.assertIn('int one(int);', got)
        self.assertEqual(names, ['one'])


if __name__ == '__main__':
    unittest.main()
