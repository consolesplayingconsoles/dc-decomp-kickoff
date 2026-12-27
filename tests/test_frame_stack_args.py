#!/usr/bin/env python3
"""A call that pushes fewer words than the callee's definition takes past a7 passes the words above the pushes too
(scripts/tools/5-generated/gen_equiv/gen_core.py). No game data, no compiler. Stdlib only.

The generator wrote only the pushed words, so a callee defined with seven integers got five arguments and the C left the sixth and
seventh as zeros. The original leaves them as the caller's frame holds them: the function stored a4 at `mov.l r4,@(4,r15)` before
the one push, so the seventh argument is a4 (Cosmic Smash FUN_8c02a69c -> FUN_8c028cb0, fifteen functions of the same shape).

    check.py      a callee defined with seven integers that walks its stack words by address, and a caller that stores r4 in its frame,
                  pushes one word and calls it:
                    written   the generator writes the caller
                    args      the call passes seven arguments, the last two read from the caller's frame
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

    def test_frame_stack_args(self):
        bad = []
        tmp = tempfile.mkdtemp()
        try:
            shutil.copytree(os.path.join(SKILL, 'scripts', 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
            callee, caller = W(CALLEE), W(CALLER)
            open(os.path.join(tmp, '1ST_READ.BIN'), 'wb').write(callee + caller)
            open(os.path.join(tmp, 'BASE'), 'w').write('%08X\n' % BASE)
            open(os.path.join(tmp, 'functions.txt'), 'w').write('F %08x %d callee\nF %08x %d caller\n'
                                                               % (BASE, len(callee), BASE + len(callee), len(caller)))
            os.makedirs(os.path.join(tmp, 'src'))
            open(os.path.join(tmp, 'src', 'callee.c'), 'w').write(
                'int callee(int a4, int a5, int a6, int a7, int a8, int a9, int a10)\n{\n    return a8;\n}\n')
            script = ("import sys; sys.path.insert(0, 'tools'); import toolpath, gen_core, gen_drv\n"
                      "try:\n"
                      "    print(gen_drv.build('caller', 'r0', False)[0])\n"
                      "except gen_core.Skip as e:\n"
                      "    print('SKIPPED ' + str(e))\n")
            out = subprocess.run([sys.executable, '-c', script], cwd=tmp, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, universal_newlines=True).stdout
            if 'SKIPPED' in out or 'caller' not in out:
                bad.append('written: the generator did not write it:\n%s' % out)
            elif not re.search(r'\bcallee\([^;]*,[^;]*,[^;]*,[^;]*,[^;]*stk[^;]*stk[^;]*\)', out):
                bad.append('args: the call does not pass seven arguments, the last two from the frame:\n%s' % out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if bad:
            self.fail('[ERROR] frame stack args check failed:\n' + '\n'.join(bad))


if __name__ == '__main__':
    unittest.main()
