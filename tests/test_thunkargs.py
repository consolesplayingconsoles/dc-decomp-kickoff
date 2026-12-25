#!/usr/bin/env python3
"""A call to a pass-through thunk whose target is not known (a jump through a table) is compared on the argument registers the
original wrote for it and did not read back (scripts/tools/sim/equiv.py, gen_core.passed_unread). No game data, no compiler:
synthetic machine code stands for both the original and the compiled C. Stdlib only.

What the thunk's target reads cannot be told from its code, so the call was compared on its C definition: `(void)`, nothing. A C
that dropped the argument passed. A value the caller wrote and never read again can only be for the callee; one it read itself may be
a scratch value, and is left alone (a correct C must not fail on it).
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
CALLEE = 0x40
PR, POP, RTS, NOP = 0x4F22, 0x4F26, 0x000B, 0x0009
MOV5_R4, MOV3_R5, MOV_R5_R0, MOV_R4_R0, FLDI1_FR4 = 0xE405, 0xE503, 0x6053, 0x6043, 0xF49D
THUNK = [0x00EE, 0x402B, NOP]                             # mov.l @(r0,r14),r0 / jmp @r0: through a table
RUNNER = [PR, 0xD102, 0x6112, 0x410B, NOP, POP, RTS, NOP]         # a body of its own that calls through a pointer
CALL = 'call'

DRIVER = '''import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools', 'tools/sim']
import toolpath, equiv
code = bytes.fromhex(sys.argv[1])
equiv.compile_link = lambda cfile, defines: (code, {'_caller': equiv.SCRATCH})
equiv.main(['equiv.py', 'src/f.c'])
'''


def words(ws):
    return b''.join(struct.pack('<H', w) for w in ws)


def compiled(*before):
    """The compiled C: what it does before the call, then a call to the callee by its address, and a return."""
    head = [PR] + list(before) + [NOP] * (2 - len(before))
    return words(head + [0xD103, 0x410B, NOP, POP, RTS, NOP, NOP]) + struct.pack('<I', B + CALLEE)      # the pool word at 0x14


class TestThunkArguments(unittest.TestCase):
    def check(self, original, c, callee=THUNK):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        for d in ('src', os.path.join('tests', 'f'), 'state'):
            os.makedirs(os.path.join(tmp, d))
        img = bytearray(b'\x09\x00' * 0x80)
        code = [0xB000 | ((CALLEE - (2 * i + 4)) // 2) if w == CALL else w for i, w in enumerate(original)]
        img[0:2 * len(code)] = words(code)
        img[CALLEE:CALLEE + 2 * len(callee)] = words(callee)
        files = {'1ST_READ.BIN': bytes(img), 'BASE': b'8C010000\n', 'driver.py': DRIVER.encode(),
                 'functions.txt': b'F %08x %d caller\nF %08x %d callee\n' % (B, 2 * len(code), B + CALLEE, 2 * len(callee)),
                 'compiler_scan.txt': b'default game shc 5.1r13\ndefault sdk shc 5.1r13\n',
                 os.path.join('src', 'f.c'): b'int callee(void);\nvoid caller(void)\n{\n    callee();\n}\n',
                 os.path.join('src', 't.c'): b'int callee(void)\n{\n    return 0;\n}\n',
                 os.path.join('tests', 'f', 'caller.json'): b'{"dev": [{"calls": [{}]}]}'}
        for name, data in files.items():
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        r = subprocess.run([sys.executable, 'driver.py', c.hex()], cwd=tmp, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout.split()[1], r.stdout

    def test_an_argument_the_c_drops(self):
        verdict, out = self.check([PR, MOV5_R4, CALL, NOP, POP, RTS, NOP], compiled())
        self.assertEqual(verdict, 'DIFFERS', out)

    def test_an_argument_set_in_the_delay_slot(self):
        verdict, out = self.check([PR, CALL, MOV5_R4, POP, RTS, NOP], compiled())
        self.assertEqual(verdict, 'DIFFERS', out)

    def test_a_float_argument_the_c_drops(self):
        verdict, out = self.check([PR, FLDI1_FR4, CALL, NOP, POP, RTS, NOP], compiled())
        self.assertEqual(verdict, 'DIFFERS', out)

    def test_the_same_argument_passes(self):
        verdict, out = self.check([PR, MOV5_R4, CALL, NOP, POP, RTS, NOP], compiled(MOV5_R4))
        self.assertEqual(verdict, 'EQUIVALENT', out)

    def test_another_value_fails(self):
        verdict, out = self.check([PR, MOV5_R4, CALL, NOP, POP, RTS, NOP], compiled(0xE406))
        self.assertEqual(verdict, 'DIFFERS', out)

    def test_a_scratch_value_the_caller_read_itself(self):
        verdict, out = self.check([PR, MOV3_R5, MOV_R5_R0, CALL, NOP, POP, RTS, NOP], compiled())
        self.assertEqual(verdict, 'EQUIVALENT', out)

    def test_a_value_the_caller_also_read_is_left_alone(self):
        verdict, out = self.check([PR, MOV5_R4, MOV_R4_R0, CALL, NOP, POP, RTS, NOP], compiled())
        self.assertEqual(verdict, 'EQUIVALENT', out)

    def test_a_callee_with_a_body_of_its_own_is_as_before(self):
        verdict, out = self.check([PR, MOV5_R4, CALL, NOP, POP, RTS, NOP], compiled(), RUNNER)
        self.assertEqual(verdict, 'EQUIVALENT', out)


if __name__ == '__main__':
    unittest.main()
