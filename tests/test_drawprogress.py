#!/usr/bin/env python3
"""The drawing of a function logs as it goes (scripts/tools/5-generated/gen_equiv/gen_drv.py progress, pick). Before, a function's
drawing printed nothing until it ended: a run's log showed one line, then nothing for 10 to 30 minutes, and whether the function was
still looking for cases, retrying at the long step cap or in rescue could not be told. Now pick prints a line at most every
GEN_PROGRESS_SECONDS (30): the function, the candidates run, how many the original finished on, the seconds so far; and each stage
of the drawing says when it starts. No game data, no compiler. Stdlib only.

    lines      a slow pick prints progress lines while it runs, the counts going up
    quiet      a pick shorter than the interval prints none
    stage      a stage line names the function and the stage
"""
import io
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')


class TestDrawProgress(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        environ = mock.patch.dict(os.environ, {'GEN_DRAW_SECONDS': '1000', 'GEN_GIVE_UP': '0'})
        environ.start()
        self.addCleanup(environ.stop)
        os.environ.pop('GEN_PROGRESS_SECONDS', None)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        os.chdir(tmp)
        open('functions.txt', 'w').write('F 0c020000 8 fn\n')
        open('BASE', 'w').write('0C020000\n')
        open('1ST_READ.BIN', 'wb').write(b'\x00\x09' * 4)
        sys.path[:0] = [TOOLS, os.path.join(TOOLS, '5-generated', 'gen_equiv')]
        for name in [m for m, v in sys.modules.items() if (getattr(v, '__file__', None) or '').startswith(SCRIPTS)]:
            del sys.modules[name]
        import toolpath  # noqa: F401
        import gen_drv
        self.gd = gen_drv
        self.gd.DEADLINE[0] = None

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    @staticmethod
    def standin(secs):
        def run(name, case):
            time.sleep(secs)
            return (10, {case['k']}) if case['k'] % 4 == 0 else (None, set())
        return run

    CASES = [{'k': i, 'regs': {}, 'poke': {}, 'calls': []} for i in range(30)]

    def pick(self):
        out = io.StringIO()
        with mock.patch('sys.stdout', out):
            self.gd.pick('fn', self.CASES, 36)
        return [l for l in out.getvalue().splitlines() if 'fn' in l]

    def test_lines(self):
        os.environ['GEN_PROGRESS_SECONDS'] = '0.1'
        self.gd.original_runs = self.standin(0.02)
        got = self.pick()
        self.assertGreaterEqual(len(got), 2, 'progress lines while drawing: %r' % got)
        self.assertTrue(all('candidates' in l and 'finished' in l for l in got), got)
        counts = [int(l.split('candidates')[0].split()[-1]) for l in got]
        self.assertEqual(counts, sorted(counts), 'the counts go up: %r' % got)

    def test_quiet(self):
        self.gd.original_runs = self.standin(0)
        self.assertEqual(self.pick(), [], 'a quick pick prints nothing')

    def test_stage(self):
        out = io.StringIO()
        with mock.patch('sys.stdout', out):
            self.gd.progress('fn', 'retry at the long step cap')
        self.assertIn('fn', out.getvalue())
        self.assertIn('retry at the long step cap', out.getvalue())


if __name__ == '__main__':
    unittest.main()
