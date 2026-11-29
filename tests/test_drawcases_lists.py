#!/usr/bin/env python3
"""Cases for a walk over a table of lists (scripts/tools/5-generated/gen_equiv/gen_drv.py list_pokes). No game data, no compiler.
Stdlib only.

A table and the memory behind it were filled with random words: some slots were no usable pointer and a list might never meet the value
its walk stops on, so the case was thrown out. Some cases now give every slot a pointer to a short list that ends.
"""
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')

SCRIPT = """import sys, json, random
sys.path.insert(0, 'tools')
import toolpath, gen_drv
print(json.dumps(gen_drv.list_pokes([0x0C300000], [0x0C900000, 0x0C910000], [0, 0xFFFFFFFF], [3, 5], random.Random(1))))
"""


class TestListPokes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        with open(os.path.join(tmp, '1ST_READ.BIN'), 'wb') as f:
            f.write(b'\x09\x00' * 64)
        with open(os.path.join(tmp, 'BASE'), 'w') as f:
            f.write('8C010000\n')
        with open(os.path.join(tmp, 'functions.txt'), 'w') as f:
            f.write('F 8c010000 128 stubfn\n')
        out = subprocess.run([sys.executable, '-c', SCRIPT], cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             universal_newlines=True).stdout
        import json
        cls.out = out
        cls.pokes = {int(k, 16): struct.unpack('<%dI' % (len(v) // 8), bytes.fromhex(v)) for k, v in json.loads(out.strip()).items()}

    def test_every_slot_of_the_table_points_to_a_list(self):
        table = self.pokes[0x0C300000]
        self.assertEqual(len(table), 16)
        self.assertTrue(set(table) <= {0x0C900000, 0x0C910000}, table)

    def test_every_list_ends_with_a_stop_value(self):
        for a in (0x0C900000, 0x0C910000):
            words = self.pokes[a]
            end = words[-1]
            self.assertIn(end, (0, 0xFFFFFFFF))
            first = words.index(end)
            self.assertTrue(1 <= first <= 4, words[:8])
            self.assertTrue(all(w == end for w in words[first:]), 'and stays ended')
            self.assertTrue(all(w in (3, 5) for w in words[:first]))


if __name__ == '__main__':
    unittest.main()
