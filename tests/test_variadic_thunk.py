#!/usr/bin/env python3
"""A trampoline to a routine that takes the address of its stack words (a variadic print) has no C form
(scripts/tools/5-generated/classify.py variadic_trampoline, no_c_form; gen_core.run leaves it). No game data, no compiler:
synthetic machine code. Stdlib only.

C cannot hand on a variable list of stack words. Written `int thunk(int a4) { return callee(a4); }`, the words its callers pushed
for the print stopped at the trampoline.
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
B = 0x0C010000
RTS, NOP = 0x000B, 0x0009
VARIADIC = [0x4F22, 0x6043, 0x64F3, 0x7408, 0x55F1, 0x4F26, RTS, NOP]      # ... mov r15,r4 / add #8,r4: the address of its stack words
PLAIN = [0x6043, RTS, NOP]                                                # return a4
FUNCS = [(0x00, 16, 'variadic'), (0x20, 4, 'to_variadic'), (0x40, 6, 'plain'), (0x60, 4, 'to_plain'), (0x80, 8, 'by_pool')]
ASK = '''import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools', 'tools/5-generated/gen_equiv']
import toolpath, classify, gen_core, gen_drv, gen_pipe
gen_core._SCAN_SAVE = False
exe = open('1ST_READ.BIN', 'rb').read()
name = sys.argv[1]
a, sz = gen_core.SPANS[name]
print('NOCFORM', classify.no_c_form(exe, 0x0C010000, a, sz))
try:
    print(gen_drv.build(name, gen_pipe.variants(name, False)[0], False)[0])
except gen_core.Skip as e:
    print('SKIPPED', e)
'''


def bra(at, to):
    return 0xA000 | (((to - at - 4) // 2) & 0xFFF)


class TestVariadicThunk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(cls.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        img = bytearray(b'\x09\x00' * 0x80)

        def put(o, ws):
            img[o:o + 2 * len(ws)] = b''.join(struct.pack('<H', w) for w in ws)
        put(0x00, VARIADIC)
        put(0x20, [bra(0x20, 0x00), NOP])
        put(0x40, PLAIN)
        put(0x60, [bra(0x60, 0x40), NOP])
        put(0x80, [0xD301, 0x432B, NOP, NOP])                     # mov.l @(pool,pc),r3 / jmp @r3
        img[0x88:0x8C] = struct.pack('<I', B)
        for d in ('src', 'tests', 'state'):
            os.makedirs(os.path.join(cls.tmp, d))
        files = {'1ST_READ.BIN': bytes(img) + b'\x00' * 16, 'BASE': b'0C010000\n', 'ask.py': ASK.encode(),
                 'functions.txt': ''.join('F %08x %d %s\n' % (B + o, n, name) for o, n, name in FUNCS).encode()}
        for name, data in files.items():
            with open(os.path.join(cls.tmp, name), 'wb') as f:
                f.write(data)

    def ask(self, name):
        r = subprocess.run([sys.executable, 'ask.py', name], cwd=self.tmp, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def test_a_trampoline_to_a_variadic_routine_has_no_c_form(self):
        for name in ('to_variadic', 'by_pool'):
            out = self.ask(name)
            self.assertIn('variable number of stack words', out.split('\n')[0], out)
            self.assertIn('SKIPPED', out)

    def test_a_trampoline_to_a_plain_routine_is_written(self):
        out = self.ask('to_plain')
        self.assertIn('NOCFORM []', out)
        self.assertIn('return plain(a4);', out)

    def test_the_variadic_routine_itself_is_not_a_trampoline(self):
        self.assertIn('NOCFORM []', self.ask('variadic'))


if __name__ == '__main__':
    unittest.main()
