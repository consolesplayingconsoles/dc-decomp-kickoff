#!/usr/bin/env python3
"""The generator gives up drawing a function early when the original finishes on none of the first candidates
(scripts/tools/5-generated/gen_equiv/gen_drv.py pick). Before, a function whose every run hit the step cap ran candidates until the
draw deadline, two thirds of max(60, size/8) s times GEN_TIME_FACTOR: at a factor of 8, nine to twenty-nine minutes spent on a function
that then failed anyway. Now pick stops after GEN_GIVE_UP candidates (24) in a row with none finished; one that finishes keeps the
drawing going to the deadline as before. 0 turns it off. No game data, no compiler. Stdlib only.

    none       no candidate finishes: pick stops after 24 runs, not at the deadline
    finished   one finished among the first 24: pick goes on past 24
    off        GEN_GIVE_UP=0: pick runs to the deadline as before
"""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')


class TestDrawGiveUp(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        environ = mock.patch.dict(os.environ, {'GEN_DRAW_SECONDS': '1000'})
        environ.start()
        self.addCleanup(environ.stop)
        os.environ.pop('GEN_GIVE_UP', None)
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
        self.calls = 0

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def standin(self, ends):
        def run(name, case):
            self.calls += 1
            return (10, {case['k']}) if case['k'] in ends else (None, set())
        return run

    CASES = [{'k': i, 'regs': {}, 'poke': {}, 'calls': []} for i in range(200)]

    def test_none(self):
        self.gd.original_runs = self.standin(())
        self.gd.pick('fn', self.CASES, 36)
        self.assertEqual(self.calls, 24, 'no candidate finished: gave up after 24, not after all 200')

    def test_finished(self):
        self.gd.original_runs = self.standin((20,))
        self.gd.pick('fn', self.CASES, 36)
        self.assertEqual(self.calls, 200, 'one finished among the first 24: every candidate is run')

    def test_off(self):
        os.environ['GEN_GIVE_UP'] = '0'
        self.gd.original_runs = self.standin(())
        self.gd.pick('fn', self.CASES, 36)
        self.assertEqual(self.calls, 200, 'GEN_GIVE_UP=0: every candidate is run')


if __name__ == '__main__':
    unittest.main()
