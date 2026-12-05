#!/usr/bin/env python3
"""A trampoline that tests its pointer before it jumps through it (returns 0 when it is null, else `jmp @rN`) passes its arguments on
like one that only jumps: the generator writes it as taking r4-r7 and handing them on (scripts/tools/5-generated/gen_equiv/gen_core.py,
unresolved_thunk). Only the tail jump counts: a routine that calls through a pointer (`jsr`) and comes back has a body of its own and
stays as before. No game data, no compiler: synthetic machine code, and only the generated text is read. Stdlib only.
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
B = 0x8C010000
RTS, NOP = 0x000B, 0x0009
FUNCS = [(0x00, 14, 'guarded'), (0x20, 20, 'runner')]
WRITE = '''import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools', 'tools/5-generated/gen_equiv']
import toolpath, gen_core, gen_drv, gen_pipe
gen_core._SCAN_SAVE = False
name = sys.argv[1]
print(gen_drv.build(name, gen_pipe.variants(name, False)[0], False)[0])
'''
FOUR = '(int a4, int a5, int a6, int a7)'


class TestGuardedThunk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(cls.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        img = bytearray(b'\x09\x00' * 0x40)

        def put(o, *ws):
            img[o:o + 2 * len(ws)] = b''.join(struct.pack('<H', w) for w in ws)
        # mov.l @(16,gbr),r0 / tst r0,r0 / bt return 0 / jmp @r0 / nop / rts / mov #0,r0
        put(0x00, 0xC604, 0x2008, 0x8901, 0x402B, NOP, RTS, 0xE000)
        # sts.l pr,@-r15 / mov.l pool,r1 / mov.l @r1,r1 / jsr @r1 / nop / lds.l @r15+,pr / rts / nop / pool: a data word
        put(0x20, 0x4F22, 0xD103, 0x6112, 0x410B, NOP, 0x4F26, RTS, NOP)
        img[0x30:0x34] = struct.pack('<I', B + 0x3C)
        files = {'1ST_READ.BIN': bytes(img), 'BASE': b'8C010000\n', 'write.py': WRITE.encode(),
                 'functions.txt': ''.join('F %08x %d %s\n' % (B + o, n, name) for o, n, name in FUNCS).encode()}
        for d in ('src', 'tests', 'state'):
            os.makedirs(os.path.join(cls.tmp, d))
        for name, data in files.items():
            with open(os.path.join(cls.tmp, name), 'wb') as f:
                f.write(data)

    def text(self, name):
        r = subprocess.run([sys.executable, 'write.py', name], cwd=self.tmp, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def test_a_guarded_tail_jump_takes_the_four_registers_and_passes_them_on(self):
        text = self.text('guarded')
        self.assertIn('guarded' + FOUR, text, 'a trampoline that tests its pointer first still takes r4-r7:\n' + text)
        self.assertIn('(a4, a5, a6, a7)', text, 'and hands them on:\n' + text)

    def test_a_call_through_a_pointer_that_comes_back_is_as_before(self):
        text = self.text('runner')
        self.assertNotIn('runner' + FOUR, text, 'a body of its own is not a trampoline:\n' + text)


if __name__ == '__main__':
    unittest.main()
