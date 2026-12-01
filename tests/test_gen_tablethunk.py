#!/usr/bin/env python3
"""The generator writes a trampoline whose target its code does not name (a jump through a table) as taking r4-r7 and passing them
on (scripts/tools/5-generated/gen_equiv/gen_core.py run, unresolved_thunk). No game data, no compiler: synthetic machine code, and
only the generated text is read. Stdlib only.

Written `(void)`, it handed nothing on: the arguments its callers passed stopped there (file opens that passed nothing).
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
FUNCS = [(0x00, 6, 'through_table'), (0x20, 6, 'plain'), (0x40, 6, 'to_named'), (0x60, 6, 'reads_one')]
WRITE = '''import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools', 'tools/5-generated/gen_equiv']
import toolpath, gen_core, gen_drv, gen_pipe
gen_core._SCAN_SAVE = False
name = sys.argv[1]
print(gen_drv.build(name, gen_pipe.variants(name, False)[0], False)[0])
'''


class TestTableThunk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(cls.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        img = bytearray(b'\x09\x00' * 0x80)

        def put(o, *ws):
            img[o:o + 2 * len(ws)] = b''.join(struct.pack('<H', w) for w in ws)
        put(0x00, 0xC604, 0x402B, NOP)                               # mov.l @(16,gbr),r0 / jmp @r0
        put(0x20, 0xE007, RTS, NOP)                                  # return 7
        put(0x40, 0xA000 | (((0x60 - 0x44) // 2) & 0xFFF), NOP)      # bra reads_one
        put(0x60, 0x6043, RTS, NOP)                                  # return a4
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

    def test_it_takes_the_four_registers_and_passes_them_on(self):
        text = self.text('through_table')
        self.assertIn('through_table(int a4, int a5, int a6, int a7)', text)
        self.assertIn('(a4, a5, a6, a7);', text)

    def test_a_function_that_passes_nothing_on_is_as_before(self):
        self.assertIn('plain(void)', self.text('plain'))

    def test_a_trampoline_to_a_named_function_takes_what_that_one_reads(self):
        self.assertIn('to_named(int a4)', self.text('to_named'))


if __name__ == '__main__':
    unittest.main()
