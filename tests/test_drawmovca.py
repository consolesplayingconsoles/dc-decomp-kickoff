#!/usr/bin/env python3
"""The register a movca.l stores through is drawn as a RAM pointer (scripts/tools/5-generated/gen_equiv/gen_core.py, the movca.l
form; gen_drv.address_params reads what it records). No game data, no compiler: synthetic machine code. Stdlib only.

movca.l r0,@rn has no C form, so the generated C calls an intrinsic with the pointer cast from the parameter. An ordinary store
records its address, which is how the drawer knows a parameter is a pointer and gives it RAM; the intrinsic recorded nothing, the
parameter was drawn as a plain number, every candidate stored outside RAM and was dropped, and the function had no cases at all.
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
# mov r5,r0 / movca.l r0,@r4 / rts / nop
CODE = struct.pack('<4H', 0x6053, 0x04C3, 0x000B, 0x0009)
ASK = '''import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools', 'tools/5-generated/gen_equiv']
import toolpath, gen_core
gen_core._SCAN_SAVE = False
import gen_drv
src, c = gen_drv.build('f', 'r0')
print('movca', 'iaMovca(' in src)
print('address', ' '.join('a%d' % n for n in sorted(gen_drv.address_params(c.mem_addrs, getattr(c, 'draw_src', None) or src))) or 'none')
try:
    t = gen_drv.tests('f', c, src)
    cases = t['dev'] + t['holdout']
    print('cases', len(cases), ' '.join(sorted({x.get('regs', {}).get('r4', 'none')[:2] for x in cases})))
except gen_drv.Skip as e:
    print('skip', e)
'''


class TestDrawMovca(unittest.TestCase):
    def setUp(self):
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
        self.got = {l.split()[0]: l.split()[1:] for l in r.stdout.strip().split('\n') if l.split() and l.split()[0] in ('movca', 'address', 'cases', 'skip')}

    def test_the_pointer_is_an_address_parameter(self):
        self.assertEqual(self.got.get('movca'), ['True'], 'the generated C stores with the movca intrinsic')
        self.assertEqual(self.got.get('address'), ['a4'], 'the register it stores through is an address; the value stored is not')

    def test_the_function_is_drawn_with_the_pointer_on_ram(self):
        self.assertIn('cases', self.got, 'the function has cases: %s' % self.got)
        self.assertGreaterEqual(int(self.got['cases'][0]), 6, 'enough of them to split')
        self.assertEqual(self.got['cases'][1:], ['0C'], 'every case passes a RAM pointer in r4')


if __name__ == '__main__':
    unittest.main()
