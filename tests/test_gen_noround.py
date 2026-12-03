#!/usr/bin/env python3
"""A step 5 run with nothing left to draw ends cleanly (scripts/tools/5-generated/gen_equiv/__main__.py). No game data, no compiler:
a temp repo with one tiny function, and a run that names a function it does not have, so no round of drawing runs. Stdlib only.

The hint for a second pass at the end of a run read the size of each function through a name set only inside the drawing rounds: a
run whose reading left nothing to draw stopped with a NameError after its summary, and said nothing about its functions.

    noround   the run exits 0, prints its total and no traceback
"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '5-generated', 'gen_equiv')


class TestNoRound(unittest.TestCase):
    def test_noround(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, data in (('BASE', b'0C010000\n'), ('functions.txt', b'F 0c010000 6 f\n'), ('sdk-verified.txt', b''),
                               ('1ST_READ.BIN', bytes([0x43, 0x60, 0x0B, 0x00, 0x09, 0x00]) + b'\x09\x00' * 64)):
                with open(os.path.join(tmp, name), 'wb') as f:
                    f.write(data)
            for d in ('src', 'tests'):
                os.mkdir(os.path.join(tmp, d))
            r = subprocess.run([sys.executable, GEN, '--jobs', '1', '200', 'nosuch'], cwd=tmp, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, universal_newlines=True, timeout=600)
        self.assertNotIn('Traceback', r.stdout, 'the run stopped with an error:\n' + r.stdout[-2000:])
        self.assertEqual(r.returncode, 0, r.stdout[-2000:])
        self.assertIn('total 0 remaining 0', r.stdout)


if __name__ == '__main__':
    unittest.main()
