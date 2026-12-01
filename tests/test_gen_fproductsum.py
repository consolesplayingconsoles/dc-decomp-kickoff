#!/usr/bin/env python3
"""A float product the original adds to or subtracts from another value is a statement of its own in the generated C
(scripts/tools/5-generated/gen_equiv/gen_drv.py inline_single). No game data, no compiler: synthetic machine code, and only the
generated text is read. Stdlib only.

`fmul fr5,fr4; fadd fr4,fr6` rounds the product, then the sum. The reader keeps the product apart for that reason (tests/test_faddsep);
the pass that folds a temporary used once into its use put it back, `f6 + (f4 * f5)`, which the compiler makes one fused operation
with one rounding. A sum or a difference added to or subtracted from is kept apart too: `(a + b) - c` is regrouped by the compiler.
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
RTS, NOP = 0x000B, 0x0009
FMUL_5_4, FADD_4_6, FSUB_4_6, FMOV_6_0, FADD_5_4, FMOV_4_0, FMOV_M6_4 = 0xF452, 0xF640, 0xF641, 0xF06C, 0xF450, 0xF04C, 0xF468
FUNCS = {'muladd': [FMUL_5_4, FADD_4_6, FMOV_6_0, RTS, NOP], 'mulsub': [FMUL_5_4, FSUB_4_6, FMOV_6_0, RTS, NOP],
         'addadd': [FADD_5_4, FADD_4_6, FMOV_6_0, RTS, NOP], 'addsub': [FADD_5_4, FSUB_4_6, FMOV_6_0, RTS, NOP],
         'loadadd': [FMOV_M6_4, FADD_5_4, FMOV_4_0, RTS, NOP]}
WRITE = '''import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools', 'tools/5-generated/gen_equiv']
import toolpath, gen_core, gen_drv, gen_pipe
gen_core._SCAN_SAVE = False
name = sys.argv[1]
print(gen_drv.build(name, gen_pipe.variants(name, False)[0], False)[0])
'''


class TestProductInSum(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(cls.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        img, lines = bytearray(b'\x09\x00' * 0x80), []
        for k, (name, ws) in enumerate(sorted(FUNCS.items())):
            img[0x20 * k:0x20 * k + 2 * len(ws)] = b''.join(struct.pack('<H', w) for w in ws)
            lines.append('F %08x %d %s\n' % (0x8C010000 + 0x20 * k, 2 * len(ws), name))
        for d in ('src', 'tests', 'state'):
            os.makedirs(os.path.join(cls.tmp, d))
        for name, data in (('1ST_READ.BIN', bytes(img)), ('BASE', b'8C010000\n'), ('functions.txt', ''.join(lines).encode()),
                           ('write.py', WRITE.encode())):
            with open(os.path.join(cls.tmp, name), 'wb') as f:
                f.write(data)

    def statements(self, name):
        r = subprocess.run([sys.executable, 'write.py', name], cwd=self.tmp, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return [l.strip() for l in r.stdout.split('\n') if l.strip().endswith(';') and not l.strip().startswith('register ')], r.stdout

    def test_a_product_added_is_a_statement_of_its_own(self):
        lines, text = self.statements('muladd')
        self.assertFalse([l for l in lines if ' * ' in l and ' + ' in l], text)
        self.assertTrue([l for l in lines if re.match(r'u\d+ = .*f4 \* f5', l)], text)

    def test_a_product_subtracted_is_a_statement_of_its_own(self):
        lines, text = self.statements('mulsub')
        self.assertFalse([l for l in lines if ' * ' in l and ' - ' in l], text)

    def test_a_sum_added_or_subtracted_is_a_statement_of_its_own(self):
        for name in ('addadd', 'addsub'):                 # (a + b) - c in one expression is regrouped by the compiler: a bit off
            lines, text = self.statements(name)
            self.assertFalse([l for l in lines if len(re.findall(r' [-+] ', l)) > 1], text)
            self.assertEqual(len(lines), 2, text)

    def test_a_float_read_from_memory_is_folded_as_before(self):
        lines, text = self.statements('loadadd')           # `*(float *)(a6 + 0)`: an address, not a sum of floats
        self.assertEqual(len(lines), 1, text)


if __name__ == '__main__':
    unittest.main()
