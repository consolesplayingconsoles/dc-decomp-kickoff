#!/usr/bin/env python3
"""handcase.py writes a library function's C to its library's folder, sdk/<library>/, and the game's to src/
(scripts/tools/6-agentic/handcase.py, sdk_place.where). No game data, no compiler. Stdlib only.

The SDK's C belongs in sdk/<library>/: written to src/, it waited for a manual sdk_place.py --fix that was never run, and the
pre-commit hook refuses library C left in src/.
"""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')

PASSED = '%s                        EQUIVALENT  9 cases (2 dev), 8 of 8 instructions\n'


class TestHandcasePlace(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        saved_modules = dict(sys.modules)
        self.addCleanup(self._restore_modules, saved_modules)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(self.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        os.chdir(self.tmp)
        os.makedirs('state')
        for name, data in (('1ST_READ.BIN', b'\x0b\x00\x09\x00' * 8), ('BASE', b'8C010000\n'),
                           ('functions.txt', b'F 8c010000 16 gameThing\nF 8c010010 16 kmSetThing\n'),
                           ('sdk.txt', b'range 8c010010 8c010020 SDK libraries\n'),
                           ('cases.json', b'{"dev": [{"about": "a case"}]}')):
            with open(name, 'wb') as f:
                f.write(data)
        sys.path[:0] = [os.path.join(self.tmp, 'tools'), os.path.join(self.tmp, 'tools', '6-agentic')]
        import toolpath  # noqa: F401
        import handcase
        self.handcase = handcase

    @staticmethod
    def _restore_modules(saved):
        for name in [m for m in sys.modules if m not in saved]:
            del sys.modules[name]

    def run_with(self, fn):
        """main() on fn with the generator and equiv.py stood in for: one variant, equiv calling it Equivalent"""
        h = self.handcase
        built = mock.Mock(protos=[])
        done = subprocess.CompletedProcess([], 0, stdout=PASSED % fn, stderr='')
        out = io.StringIO()
        with mock.patch.object(h.gen_pipe, 'variants', return_value=['r0']), \
                mock.patch.object(h.gen_drv, 'build', return_value=('int %s(void) { return 0; }\n' % fn, built)), \
                mock.patch.object(h.gen_drv, 'head_protos', return_value=''), \
                mock.patch.object(h.subprocess, 'run', return_value=done), \
                contextlib.redirect_stdout(out):
            h.main(['handcase.py', fn, 'cases.json'])
        return out.getvalue()

    def test_library_function_is_kept_in_its_library_folder(self):
        said = self.run_with('kmSetThing')
        self.assertIn('kept in sdk/kamui/gen_a.c', said, 'a library function is kept in sdk/<library>/')
        self.assertTrue(os.path.exists('sdk/kamui/gen_a.c'), 'the file is in the library\'s folder')
        self.assertFalse(os.path.exists('src/gen_a.c'), 'nothing is left in src/')
        self.assertTrue(os.path.exists('tests/gen_a/kmSetThing.json'), 'its cases are in tests/<file>/, wherever the file is')

    def test_game_function_is_kept_in_src(self):
        said = self.run_with('gameThing')
        self.assertIn('kept in src/gen_a.c', said, 'a game function is kept in src/')
        self.assertTrue(os.path.exists('src/gen_a.c'))


if __name__ == '__main__':
    unittest.main()
