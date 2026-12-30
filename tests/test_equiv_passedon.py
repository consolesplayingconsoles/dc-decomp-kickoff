#!/usr/bin/env python3
"""A function that hands an incoming argument register on to a callee that reads it takes that register as a parameter of its
C (scripts/tools/sim/equiv.py passed_on). No game data, no compiler: synthetic machine code stands for both the original and
the compiled C. Stdlib only.

A wrapper that never touches r4 passes its caller's value to the callee. C that declares the wrapper `(void)` compiles to the
same thing, so the call showed the same register on both sides and passed; but callers written against that C pass nothing, and
on the hardware the callee reads whatever was left in the register.

    handed on, C takes none      fails: the callee reads r4 and the C has no parameter for it
    handed on, C takes it        passes
    the callee does not read it  passes: nothing is handed on
    the function sets it itself  passes: the value is the function's own, not its caller's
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
MOV5_R4, MOV_R4_R0, MOV1_R0 = 0xE405, 0x6043, 0xE001
READS_R4 = [MOV_R4_R0, RTS, NOP]
READS_NONE = [MOV1_R0, RTS, NOP]
CALL = 'call'
VOID_C = b'int callee(void);\nvoid caller(void)\n{\n    callee();\n}\n'
ARG_C = b'int callee(int a4);\nvoid caller(int a4)\n{\n    callee(a4);\n}\n'
SET_C = b'int callee(int a4);\nvoid caller(void)\n{\n    callee(5);\n}\n'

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


class TestPassedOn(unittest.TestCase):
    def check(self, original, c, source, callee):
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
                 os.path.join('src', 'f.c'): source,
                 os.path.join('src', 't.c'): b'int callee(int a4)\n{\n    return a4;\n}\n',
                 os.path.join('tests', 'f', 'caller.json'): b'{"dev": [{"calls": [{}]}]}'}
        for name, data in files.items():
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        r = subprocess.run([sys.executable, 'driver.py', c.hex()], cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout)
        return r.stdout.split()[1], r.stdout

    def test_a_register_handed_on_that_the_c_does_not_take(self):
        verdict, out = self.check([PR, CALL, NOP, POP, RTS, NOP], compiled(), VOID_C, READS_R4)
        self.assertEqual(verdict, 'DIFFERS', out)
        self.assertIn('r4', out, 'the message names the register handed on')

    def test_a_register_handed_on_that_the_c_takes(self):
        verdict, out = self.check([PR, CALL, NOP, POP, RTS, NOP], compiled(), ARG_C, READS_R4)
        self.assertEqual(verdict, 'EQUIVALENT', out)

    def test_a_callee_that_does_not_read_the_register(self):
        verdict, out = self.check([PR, CALL, NOP, POP, RTS, NOP], compiled(), VOID_C, READS_NONE)
        self.assertEqual(verdict, 'EQUIVALENT', out)

    def test_a_register_the_function_sets_itself(self):
        verdict, out = self.check([PR, MOV5_R4, CALL, NOP, POP, RTS, NOP], compiled(MOV5_R4), SET_C, READS_R4)
        self.assertEqual(verdict, 'EQUIVALENT', out)


if __name__ == '__main__':
    unittest.main()
