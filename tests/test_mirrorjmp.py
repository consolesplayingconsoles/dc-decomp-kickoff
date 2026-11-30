#!/usr/bin/env python3
"""The generator reads a jump to the function's own code through another mirror as a goto (scripts/tools/5-generated/gen_equiv/
gen_core.py own_jump). No game data, no compiler. Stdlib only.

`mova label,r0; mov.l =A0000000,r1; or r0,r1; jmp @r1` runs the rest of a routine uncached: the target is the function's own label by
its other address. It was written as a call to that number and everything after it was lost.
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')

SCRIPT = '''
import sys; sys.path.insert(0, %r); import toolpath, gen_core as g
ins = [('mova', '@(0x8c010010,pc),r0', 0x8c010000), ('mov.l', '@(0x8c01000c,pc),r1', 0x8c010002), ('or', 'r0,r1', 0x8c010004),
       ('jmp', '@r1', 0x8c010006), ('nop', '', 0x8c010008), ('nop', '', 0x8c01000a), ('.word', '', 0x8c01000c),
       ('.word', '', 0x8c01000e), ('rts', '', 0x8c010010), ('nop', '', 0x8c010012)]
a2i = {x[2]: i for i, x in enumerate(ins)}
print(g.own_jump(ins, 3, a2i), g.own_address(0xAC010010, a2i), g.own_address(0x0C010010, a2i), g.own_address(0xAC020000, a2i))
''' % TOOLS


class TestMirrorJump(unittest.TestCase):
    def test_a_jump_to_its_own_uncached_address_is_internal(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        code = struct.pack('<6HI2H', 0xC703, 0xD102, 0x210B, 0x412B, 0x0009, 0x0009, 0xA0000000, 0x000B, 0x0009)
        with open(os.path.join(tmp, '1ST_READ.BIN'), 'wb') as f:
            f.write(code)
        for name, text in (('BASE', '8c010000\n'), ('functions.txt', 'F 8c010000 20 f\n')):
            with open(os.path.join(tmp, name), 'w') as f:
                f.write(text)
        out = subprocess.run([sys.executable, '-c', SCRIPT], cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             universal_newlines=True, timeout=60).stdout.split()
        self.assertEqual(out, ['8', str(0x8c010010), str(0x8c010010), str(0xAC020000)])


class TestMirrorJumpRun(unittest.TestCase):
    """scripts/tools/sim/sh4sim.py: the jump runs the function's own instructions; recorded as a call out, nothing after it was run or
    compared."""

    def test_the_checker_runs_on_after_the_jump(self):
        sys.path.insert(0, os.path.join(TOOLS, 'sim'))
        import sh4sim
        cpu = sh4sim.CPU.__new__(sh4sim.CPU)
        cpu.lo, cpu.hi, cpu.inside, cpu.tails, left = 0x8C010000, 0x8C010014, [], set(), []
        cpu.m = type('Zeros', (), {'read': lambda *a, **k: 0})()      # outside the function the jump is looked at as an epilogue
        cpu.on_call = lambda c, target, kind, at: left.append(target) or True
        cpu.go(0xAC010010, None, 0x8C010006)
        self.assertEqual((cpu.pc, left), (0x8C010010, []))
        cpu.go(0xAC020000, None, 0x8C010006)
        self.assertEqual(left, [0xAC020000])


if __name__ == '__main__':
    unittest.main()
