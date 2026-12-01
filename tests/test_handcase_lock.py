#!/usr/bin/env python3
"""handcase.py takes the generator's lock while it picks a gen_* name, writes and checks (scripts/tools/6-agentic/handcase.py
gen_lock). No game data, no compiler. Stdlib only.

It chose a free gen_* name and wrote the file with no lock: a gen_equiv run writing a batch at the same moment could take the same
name, and one of the two files replaced the other.
"""
import fcntl
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
CHILD = '''import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools', 'tools/6-agentic']
import toolpath, handcase
with handcase.gen_lock():
    open('entered', 'w').write('x')
'''


class TestHandcaseLock(unittest.TestCase):
    def test_it_waits_for_the_generators_lock(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        os.makedirs(os.path.join(tmp, 'state'))
        for name, data in (('1ST_READ.BIN', b'\x0b\x00\x09\x00' * 8), ('BASE', b'8C010000\n'), ('functions.txt', b'F 8c010000 4 f\n'),
                           ('child.py', CHILD.encode())):
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        held = open(os.path.join(tmp, 'state', '.gen.lock'), 'w')
        self.addCleanup(held.close)
        fcntl.flock(held, fcntl.LOCK_EX)
        child = subprocess.Popen([sys.executable, 'child.py'], cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(child.kill)
        time.sleep(2.0)
        self.assertIsNone(child.poll(), (child.stderr.read() if child.poll() is not None else b'').decode()[-400:])
        self.assertFalse(os.path.exists(os.path.join(tmp, 'entered')), 'it went on while the lock was held')
        fcntl.flock(held, fcntl.LOCK_UN)
        self.assertEqual(child.wait(timeout=30), 0, child.stderr.read().decode()[-400:])
        self.assertTrue(os.path.exists(os.path.join(tmp, 'entered')))


if __name__ == '__main__':
    unittest.main()
