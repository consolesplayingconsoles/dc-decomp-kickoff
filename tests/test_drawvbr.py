#!/usr/bin/env python3
"""A function that reads the vector base register is drawn with VBR on RAM (scripts/tools/5-generated/gen_equiv/gen_drv.py tests).
No game data, no compiler: synthetic machine code. Stdlib only.

A routine that installs an interrupt handler stores it at an offset from VBR. A case starts with VBR 0, so the store landed in the
boot ROM range, where a write is not a case (tests/test_drawromwrite): every candidate was dropped and the function had no cases at
all. The global base register had the same trouble and is set to a RAM area when the C reads it; VBR is now set the same way, in
the case's registers, and is not one of the values the drawer varies afterwards.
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
# stc vbr,r2 / mov.l r5,@(8,r2) / rts / mov #1,r0: a handler stored at VBR + 8
CODE = struct.pack('<4H', 0x0222, 0x1252, 0x000B, 0xE001)
ASK = '''import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools', 'tools/5-generated/gen_equiv']
import toolpath, gen_core
gen_core._SCAN_SAVE = False
import gen_drv
src, c = gen_drv.build('f', 'r0')
print('reads', '_builtin_get_vbr' in src)
try:
    t = gen_drv.tests('f', c, src)
    cases = t['dev'] + t['holdout']
    print('cases', len(cases), ' '.join(sorted({x.get('regs', {}).get('vbr', 'none') for x in cases})))
except gen_drv.Skip as e:
    print('skip', e)
'''


class TestDrawVbr(unittest.TestCase):
    def ask(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        for d in ('src', 'tests', 'state'):
            os.makedirs(os.path.join(tmp, d))
        for name, data in (('1ST_READ.BIN', CODE + b'\x09\x00' * 16), ('BASE', b'8C010000\n'), ('functions.txt', b'F 8c010000 8 f\n'),
                           ('ask.py', ASK.encode())):
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        r = subprocess.run([sys.executable, 'ask.py'], cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True,
                           timeout=600)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return [l.split() for l in r.stdout.strip().split('\n') if l.split() and l.split()[0] in ('reads', 'cases', 'skip')]

    def test_a_store_at_vbr_is_drawn_with_vbr_on_ram(self):
        got = self.ask()
        self.assertEqual(got[0], ['reads', 'True'], 'the generated C reads VBR')
        self.assertEqual(got[1][0], 'cases', 'the function has cases: %s' % ' '.join(got[1]))
        self.assertGreaterEqual(int(got[1][1]), 6, 'enough of them to split')
        self.assertEqual(len(got[1]), 3, 'every case sets the same VBR: %s' % ' '.join(got[1]))
        self.assertEqual(got[1][2][:2], '0C', 'and it is a RAM address: %s' % got[1][2])


if __name__ == '__main__':
    unittest.main()
