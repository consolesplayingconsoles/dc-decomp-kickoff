#!/usr/bin/env python3
"""casesearch.py keeps no case whose original stores through a null pointer (scripts/tools/6-agentic/casesearch.py, asking
directed.rom_write). No game data, no compiler: synthetic machine code. Stdlib only.

A candidate with a pointer argument of 0 "finishes": its stores land in the boot ROM range and read back as 0. Such cases were kept
and counted, so a pool said every instruction ran where the cases a draw can use ran far fewer.
"""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
# mov #5,r1 / mov.l r1,@(4,r4) / mov.l @(4,r4),r0 / rts / nop
CODE = struct.pack('<5H', 0xE105, 0x1411, 0x5041, 0x000B, 0x0009)
CHECK = '''import json, sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools', 'tools/5-generated/gen_equiv', 'tools/sim']
import toolpath, directed
cases = json.load(open('cases-hand/f.json'))
bad = [c for c in cases if directed.rom_write(directed.run_case(c, 'f', 0x8C010000, 10, 0x8C010000, lambda t: False).get('devices', []))]
print(len(cases), len(bad))
'''


class TestCasesearchNull(unittest.TestCase):
    def test_no_kept_case_stores_through_a_null_pointer(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        for d in ('src', 'tests', 'state'):
            os.makedirs(os.path.join(tmp, d))
        for name, data in (('1ST_READ.BIN', CODE + b'\x09\x00' * 16), ('BASE', b'8C010000\n'), ('functions.txt', b'F 8c010000 10 f\n'),
                           ('check.py', CHECK.encode())):
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        r = subprocess.run([sys.executable, 'tools/6-agentic/casesearch.py', 'f', '200', '20'], cwd=tmp, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = subprocess.run([sys.executable, 'check.py'], cwd=tmp, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        kept, bad = (int(x) for x in r.stdout.split())
        self.assertEqual(bad, 0, '%d of the %d kept cases store through a null pointer' % (bad, kept))


if __name__ == '__main__':
    unittest.main()
