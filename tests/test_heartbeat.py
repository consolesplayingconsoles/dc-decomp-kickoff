#!/usr/bin/env python3
"""consistency.py tells what it is doing while it only reports (scripts/tools/common/heartbeat.py). A report on a few thousand
functions runs long and printed nothing until its end, so a slow run could not be told from a stuck one. No game data. Stdlib only.

While one item takes long, a line naming the phase and the item comes every period, on stderr; a short run prints nothing more.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
COMMON = os.path.join(os.path.dirname(HERE), 'scripts', 'tools', 'common')


def run(args, cwd=None):
    return subprocess.run([sys.executable] + args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          universal_newlines=True, timeout=120)


class TestHeartbeat(unittest.TestCase):
    def test_a_long_item_is_named_every_period(self):
        code = ('import sys, time; sys.path.insert(0, %r); import heartbeat as h; h.start(0.1); h.phase("p"); h.step(2, 5, "f_a")\n'
                't = time.time()\nwhile time.time() - t < 0.45: pass\n' % COMMON)
        err = run(['-c', code]).stderr
        self.assertGreaterEqual(err.count('... p: 2 of 5, f_a'), 2, err)

    def test_a_short_report_prints_no_progress(self):
        repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, repo, True)
        for d in ('src', 'state', 'tests'):
            os.makedirs(os.path.join(repo, d))
        with open(os.path.join(repo, 'src', 'gen_a.c'), 'w') as f:
            f.write('int f_a(int a4)\n{\n    return a4;\n}\n')
        with open(os.path.join(repo, 'functions.txt'), 'w') as f:
            f.write('F 8c010000 16 f_a\n')
        p = run([os.path.join(COMMON, 'consistency.py')], cwd=repo)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stderr, '')
        self.assertEqual(p.stdout.splitlines()[-1], '1 out of step')      # its one function has no cases


if __name__ == '__main__':
    unittest.main()
