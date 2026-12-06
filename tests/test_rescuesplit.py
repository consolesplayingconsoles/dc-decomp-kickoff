#!/usr/bin/env python3
"""The split of rescued cases into development and held-out ones (scripts/tools/5-generated/gen_equiv/gen_drv.py rescue_split, used by
tests() for what directed.rescue found). No game data, no compiler. Stdlib only.

A held-out case is one the C was never checked against while it was written. When the rescue found a single case, the same case was
written to both lists, and a case it returned twice could land once in each: the file then showed a held-out set that held nothing new.
A case is written once; with one case there is no held-out one.
"""
import unittest
from unittest import mock
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')


class TestRescueSplit(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        environ = mock.patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        snapshot = self._snapshot_modules()
        self.addCleanup(self._restore_modules, snapshot)
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        os.chdir(tmp)
        open('functions.txt', 'w').write('F 8c020000 64 fn\n')
        open('BASE', 'w').write('8C020000\n')
        open('1ST_READ.BIN', 'wb').write(b'\x00\x09' * 32)
        sys.path.insert(0, os.path.join(TOOLS, '5-generated', 'gen_equiv'))
        sys.path.insert(0, TOOLS)
        import toolpath  # noqa: E402,F401
        scripts = os.path.join(os.path.dirname(HERE), 'scripts')
        for name in [m for m, v in sys.modules.items() if (getattr(v, '__file__', None) or '').startswith(scripts)]:
            del sys.modules[name]
        import gen_drv  # noqa: E402
        self.gen_drv = gen_drv

    @staticmethod
    def _snapshot_modules():
        scripts = os.path.join(os.path.dirname(HERE), 'scripts')
        modules = dict(sys.modules)
        state = {}
        for name, mod in modules.items():
            if (getattr(mod, '__file__', None) or '').startswith(scripts):
                state[name] = dict(vars(mod))
        return modules, state

    @staticmethod
    def _restore_modules(snapshot):
        modules, state = snapshot
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)
        for name, saved in state.items():
            vars(modules[name]).clear()
            vars(modules[name]).update(saved)

    def split(self, found):
        self.assertTrue(hasattr(self.gen_drv, 'rescue_split'), 'gen_drv has no rescue_split()')
        return self.gen_drv.rescue_split(found)

    def test_one_case_has_no_held_out_copy(self):
        one = {'about': 'rescue: empty case', 'poke': {}}
        got = self.split([one])
        self.assertEqual(got, {'dev': [one], 'holdout': []}, 'one rescued case: development only, nothing held out')

    def test_the_same_case_twice_is_written_once(self):
        one = {'about': 'rescue: empty case', 'poke': {}}
        got = self.split([one, dict(one)])
        self.assertEqual(got, {'dev': [one], 'holdout': []}, 'a case returned twice is one case')

    def test_no_held_out_case_repeats_a_development_one(self):
        a, b, c = ({'about': 'rescue: flips %d' % i, 'poke': {'0C900000': '%08x' % i}} for i in range(3))
        got = self.split([a, b, a, c, b])
        self.assertEqual(got, {'dev': [a, c], 'holdout': [b]}, 'distinct cases, alternately development and held out')

    def test_tests_uses_the_split(self):
        src = open(os.path.join(TOOLS, '5-generated', 'gen_equiv', 'gen_drv.py')).read()
        self.assertTrue('return rescue_split(found)' in src, 'tests() returns what rescue_split gives for the rescued cases')
        self.assertFalse('or found}' in src, 'no list falls back to the whole set of rescued cases')


if __name__ == '__main__':
    unittest.main()
