#!/usr/bin/env python3
"""handcase.py keeps the C that equiv.py calls Equivalent, whatever equiv prints after its verdict (scripts/tools/6-agentic/handcase.py).
No game data, no compiler. Stdlib only.

handcase read only the last line of equiv's report. When some instructions ran on no case, equiv prints its "not run: ..." line after
the verdict, so a function it called EQUIVALENT was reported as failed and its C and cases deleted.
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

PASSED_WITH_GAP = ('fn                           EQUIVALENT  9 cases (2 dev), 160 of 472 instructions\n'
                   '                             not run: 8c010010-8c010020 (9)\n')
PASSED = 'fn                           EQUIVALENT  9 cases (2 dev), 472 of 472 instructions\n'
FAILED_WITH_GAP = ('fn                           DIFFERS     case 1: writes differ\n'
                   '                             not run: 8c010010-8c010020 (9)\n')


class TestHandcaseVerdict(unittest.TestCase):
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
        os.makedirs('src')
        os.makedirs('state')
        for name, data in (('1ST_READ.BIN', b'\x0b\x00\x09\x00' * 8), ('BASE', b'8C010000\n'), ('functions.txt', b'F 8c010000 32 fn\n'),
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

    def run_with(self, report):
        """main() with the generator and equiv.py stood in for: one variant, equiv printing `report`."""
        h = self.handcase
        built = mock.Mock(protos=[])
        done = subprocess.CompletedProcess([], 0, stdout=report, stderr='')
        out = io.StringIO()
        with mock.patch.object(h.gen_pipe, 'variants', return_value=['r0']), \
                mock.patch.object(h.gen_drv, 'build', return_value=('int fn(void) { return 0; }\n', built)), \
                mock.patch.object(h.gen_drv, 'head_protos', return_value=''), \
                mock.patch.object(h.subprocess, 'run', return_value=done), \
                contextlib.redirect_stdout(out):
            h.main(['handcase.py', 'fn', 'cases.json'])
        return out.getvalue(), sorted(os.listdir('src'))

    def test_equivalent_with_unrun_instructions_is_kept(self):
        said, kept = self.run_with(PASSED_WITH_GAP)
        self.assertIn('kept in src/gen_a.c', said, 'C that equiv calls EQUIVALENT is kept even when a "not run" line follows the verdict')
        self.assertEqual(kept, ['gen_a.c'], 'the C file stays in src/')

    def test_equivalent_with_unrun_instructions_shows_the_verdict(self):
        said, _ = self.run_with(PASSED_WITH_GAP)
        self.assertIn('EQUIVALENT  9 cases', said, 'the verdict line is printed, not only the "not run" line after it')
        self.assertIn('not run: 8c010010-8c010020 (9)', said, 'the instructions no case ran are still printed')

    def test_equivalent_with_every_instruction_is_kept(self):
        said, kept = self.run_with(PASSED)
        self.assertIn('kept in src/gen_a.c', said, 'C proven on every instruction is kept')
        self.assertEqual(kept, ['gen_a.c'])

    def test_differs_with_unrun_instructions_is_not_kept(self):
        said, kept = self.run_with(FAILED_WITH_GAP)
        self.assertIn('DIFFERS', said, 'the failing verdict is printed')
        self.assertIn('no variant passed', said, 'C that differs is not kept')
        self.assertEqual(kept, [], 'the C file is removed')


if __name__ == '__main__':
    unittest.main()
