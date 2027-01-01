#!/usr/bin/env python3
"""A call that pushes fewer words than the callee's definition takes past a7 passes the words above the pushes too
(scripts/tools/5-generated/gen_equiv/gen_core.py). No game data, no compiler. Stdlib only.

The generator wrote only the pushed words, so a callee defined with seven integers got five arguments and the C left the sixth and
seventh as zeros. The original leaves them as the caller's frame holds them: the function stored a4 at `mov.l r4,@(4,r15)` before
the one push, so the seventh argument is a4. The call never passes more words than the definition takes.

    check.py      a callee defined with seven integers that walks its stack words by address, and a caller that stores r4 in its frame,
                  pushes one word and calls it:
                    written   the generator writes the caller
                    args      the call passes seven arguments, the last two read from the caller's frame
                    cap       a callee defined with six integers whose code reads a third word past its frame is called with six, not seven
"""

import unittest
from unittest import mock
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
BASE = 0x0C010000
W = lambda ws: b''.join(struct.pack('<H', w) for w in ws)

CALLEE = [0x4F22, 0x7FFC,                              # sts.l pr,@-r15 / add #-4,r15
          0x60F3, 0x7008, 0x7004,                      # mov r15,r0 / add #8,r0 / add #4,r0: a pointer past its own frame, as a variadic print makes
          0x7F04, 0x4F26, 0x000B, 0x0009]              # add #4,r15 / lds.l @r15+,pr / rts / nop
READS_MORE = [0x51F4]                                  # mov.l @(16,r15),r1: the third word past its frame, one more than the definition takes
CALLER = [0x4F22,                                    # sts.l pr,@-r15
          0x7FF8, 0x1F41,                            # add #-8,r15 / mov.l r4,@(4,r15)
          0xE105, 0x2F16,                            # mov #5,r1 / mov.l r1,@-r15
          0xBFF0, 0x0009,                            # bsr callee / nop
          0x7F04, 0x7F08,                            # add #4,r15 / add #8,r15
          0x4F26, 0x000B, 0x0009]                    # lds.l @r15+,pr / rts / nop


class TestFrameStackArgs(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        environ = mock.patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        snapshot = self._snapshot_modules()
        self.addCleanup(self._restore_modules, snapshot)

    @staticmethod
    def _snapshot_modules():
        tools = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts')
        modules = dict(sys.modules)
        state = {}
        for name, mod in modules.items():
            if (getattr(mod, '__file__', None) or '').startswith(tools):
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

    def build(self, params, reads_more=False):
        bad = []
        tmp = tempfile.mkdtemp()
        try:
            shutil.copytree(os.path.join(SKILL, 'scripts', 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
            callee, caller = W(CALLEE[:2] + (READS_MORE if reads_more else []) + CALLEE[2:]), W([0xBFEF if w == 0xBFF0 and reads_more else w for w in CALLER])
            open(os.path.join(tmp, '1ST_READ.BIN'), 'wb').write(callee + caller)
            open(os.path.join(tmp, 'BASE'), 'w').write('%08X\n' % BASE)
            open(os.path.join(tmp, 'functions.txt'), 'w').write('F %08x %d callee\nF %08x %d caller\n'
                                                               % (BASE, len(callee), BASE + len(callee), len(caller)))
            os.makedirs(os.path.join(tmp, 'src'))
            open(os.path.join(tmp, 'src', 'callee.c'), 'w').write(
                'int callee(%s)\n{\n    return a8;\n}\n' % params)
            script = ("import sys; sys.path.insert(0, 'tools'); import toolpath, gen_core, gen_drv\n"
                      "try:\n"
                      "    print(gen_drv.build('caller', 'r0', False)[0])\n"
                      "except gen_core.Skip as e:\n"
                      "    print('SKIPPED ' + str(e))\n")
            out = subprocess.run([sys.executable, '-c', script], cwd=tmp, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, universal_newlines=True).stdout
            if 'SKIPPED' in out or 'caller' not in out:
                bad.append('written: the generator did not write it:\n%s' % out)
            else:
                call = re.search(r'\bcallee\(([^;]*)\);', out)
                n = len(re.split(r',(?![^(]*\))', call.group(1))) if call else 0
                want = 1 + params.count(',')
                if n != want or out.count('stk') < want - 5:
                    bad.append('args: the call passes %d arguments, %d expected, the words past the push read from the frame:\n%s' % (n, want, out))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        return bad

    def test_frame_stack_args(self):
        bad = self.build('int a4, int a5, int a6, int a7, int a8, int a9, int a10')
        if bad:
            self.fail('[ERROR] frame stack args check failed:\n' + '\n'.join(bad))

    def test_frame_stack_args_cap(self):
        bad = self.build('int a4, int a5, int a6, int a7, int a8, int a9', reads_more=True)
        if bad:
            self.fail('[ERROR] frame stack args cap check failed:\n' + '\n'.join(bad))


if __name__ == '__main__':
    unittest.main()
