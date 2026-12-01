#!/usr/bin/env python3
"""A case whose original writes into the boot ROM and flash range is not a case as it is: the pointer is given a block, or the case
is dropped (scripts/tools/5-generated/gen_equiv/directed.py rom_write, repair, rescue; gen_drv.original_runs and
directed.acceptable ask it). No game data, no compiler: synthetic machine code. Stdlib only.

A pointer drawn as 0, or a mocked allocator answering 0, makes the code store at a low address. What it reads back there is 0 (the
range is read-only), where the compiled C keeps what it stored: correct C differed. For a function that names a video register the
case was kept, the registers and the null page being in the same 16 MB region.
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
# mov #5,r1 / mov.l r1,@(4,r4) / mov.l @(4,r4),r0 / mov.l @(pool,pc),r2 / mov.l r0,@r2 / rts / nop / nop / the pool: a video register
CODE = struct.pack('<8HI', 0xE105, 0x1411, 0x5041, 0xD202, 0x2202, 0x000B, 0x0009, 0x0009, 0xA05F8040)
ASK = '''import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools', 'tools/5-generated/gen_equiv']
import toolpath, gen_core
gen_core._SCAN_SAVE = False
import gen_drv, directed
gen_drv.HW[0] = gen_drv._names_hardware('*(volatile int *)0xA05F8040 = x;')
found = directed.rescue('f', 0x8C010000, 20, 0x8C010000, lambda t: False)
print('rescue', len(found), all(c.get('regs', {}).get('r4', '00')[:2] == '0C' for c in found))
for r4 in ('00000000', '000000B8', '0C200000'):
    case = {'regs': {'r4': r4}, 'calls': []}
    steps, covered = gen_drv.original_runs('f', case)
    r = directed.run_case({'regs': {'r4': r4}, 'calls': []}, 'f', 0x8C010000, 20, 0x8C010000, lambda t: False)
    print(r4, 'kept' if steps else 'dropped', directed.acceptable({'regs': {'r4': r4}, 'calls': []}, r, True, lambda c: r), case['regs']['r4'][:2])
'''


class TestRomWrite(unittest.TestCase):
    def test_a_store_through_a_null_pointer_is_mended_or_dropped(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        for d in ('src', 'tests', 'state'):
            os.makedirs(os.path.join(tmp, d))
        for name, data in (('1ST_READ.BIN', CODE + b'\x09\x00' * 16), ('BASE', b'8C010000\n'), ('functions.txt', b'F 8c010000 20 f\n'),
                           ('ask.py', ASK.encode())):
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        r = subprocess.run([sys.executable, 'ask.py'], cwd=tmp, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        got = [l.split() for l in r.stdout.strip().split('\n')]
        self.assertEqual(got[0], ['rescue', '1', 'True'], r.stdout)                 # the fallback's empty case: its null r4 given a block
        self.assertEqual(got[1], ['00000000', 'kept', 'False', '0C'], r.stdout)     # a null pointer: no case as drawn, kept once mended
        self.assertEqual(got[2], ['000000B8', 'kept', 'False', '0C'], r.stdout)     # a small number taken for a pointer: the same
        self.assertEqual(got[3], ['0C200000', 'kept', 'True', '0C'], r.stdout)      # a real pointer: the video register write stays a case


if __name__ == '__main__':
    unittest.main()
