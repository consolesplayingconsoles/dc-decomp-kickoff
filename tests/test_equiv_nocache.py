#!/usr/bin/env python3
"""The checker verifies and keeps nothing between checks (scripts/tools/sim/equiv.py). No game data, no compiler: synthetic machine
code stands for both the original and the compiled C. Stdlib only.

equiv.py kept every pass in state/proof-cache.json under a key that hashed the checker's own source, so a check of a file skipped the
functions it had passed before. That served a generator that rewrote whole files: a change to the tools then voided every pass, a
recheck nobody ran, and copies of old checkers were kept under state/proof-key-* to dodge it. Deciding what to check again is the
generator's (targeted regeneration); the checker proves what it is given, every case, every time, and a tool upgrade leaves the
record of what passed (tests/equivalent.txt) as it is.

    again      a second check of the same function runs its cases again
    nothing    no state/proof-cache.json is written
    fresh      --fresh, which only bypassed that cache, checks as if it were not given: scripts that pass it keep working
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
CODE = b''.join(struct.pack('<H', w) for w in (0xE005, 0x000B, 0x0009))      # mov #5,r0 / rts / nop

# equiv.main with the compiler's step replaced (the "compiled C" is the original's bytes), counting the simulator's runs
DRIVER = '''import sys
sys.path[:0] = ['tools', 'tools/sim']
import toolpath
import equiv
code = bytes.fromhex(sys.argv[1])
equiv.compile_link = lambda cfile, defines: (code, {'_f': equiv.SCRATCH})
runs = [0]
real = equiv.sh4sim.run
def run(*a, **kw):
    runs[0] += 1
    return real(*a, **kw)
equiv.sh4sim.run = run
equiv.main(['equiv.py', 'src/f.c'] + sys.argv[2:])
print('RUNS', runs[0])
'''


class NoCache(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(self.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        for d in ('src', os.path.join('tests', 'f')):
            os.makedirs(os.path.join(self.tmp, d))
        files = {'1ST_READ.BIN': CODE, 'BASE': b'%08X\n' % B, 'compiler_scan.txt': b'default game shc 5.1r13\ndefault sdk shc 5.1r13\n', 'functions.txt': b'F %08x %d f\n' % (B, len(CODE)),
                 os.path.join('src', 'f.c'): b'int f(void)\n{\n    return 5;\n}\n',
                 os.path.join('tests', 'f', 'f.json'): b'{"dev": [{}, {"regs": {"r4": "00000001"}}]}', 'driver.py': DRIVER.encode()}
        for name, data in files.items():
            with open(os.path.join(self.tmp, name), 'wb') as f:
                f.write(data)

    def check(self, *args):
        return subprocess.run([sys.executable, 'driver.py', CODE.hex()] + list(args), cwd=self.tmp, capture_output=True, text=True,
                              timeout=120)

    def runs(self, r):
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r'(?m)^f\s+EQUIVALENT', r.stdout)
        return int(r.stdout.split('RUNS')[-1].split()[0])

    def test_a_second_check_runs_the_cases_again(self):
        first = self.runs(self.check())
        self.assertGreater(first, 0, 'the first check runs the cases')
        self.assertEqual(self.runs(self.check()), first, 'the second check runs them again: nothing is skipped')

    def test_no_proof_cache_is_written(self):
        self.runs(self.check())
        self.assertFalse(os.path.exists(os.path.join(self.tmp, 'state', 'proof-cache.json')), 'nothing is kept between checks')

    def test_fresh_checks_as_if_it_were_not_given(self):
        plain = self.runs(self.check())
        self.assertEqual(self.runs(self.check('--fresh')), plain, 'every check is fresh: --fresh checks the same functions, the same cases')


if __name__ == '__main__':
    unittest.main()
