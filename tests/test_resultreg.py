#!/usr/bin/env python3
"""The checker compares the result in the register the original returns in, not only the one the C declares (scripts/tools/sim/equiv.py,
which reads the original with scripts/tools/8-build/retcheck.py). No game data, no compiler: synthetic machine code stands for both
the original and the compiled C. Stdlib only.

A definition declared float whose original returns in r0 was compared on fr0, which both sides left alone: it passed, and its callers
read whatever r0 held. The other way round passed too. A `void` definition was compared on nothing even where a caller uses its value.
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
MOV5_R0, FLDI1_FR0, RTS, NOP = 0xE005, 0xF09D, 0x000B, 0x0009

# equiv.main with the compiler's step replaced: the "compiled C" is the bytes given on the command line
DRIVER = '''import sys
sys.path[:0] = ['tools', 'tools/sim']
import toolpath
import equiv
code = bytes.fromhex(sys.argv[1])
equiv.compile_link = lambda cfile, defines: (code, {'_f': equiv.SCRATCH})
equiv.main(['equiv.py', 'src/f.c'])
'''


def words(*ws):
    return b''.join(struct.pack('<H', w) for w in ws)


class TestResultRegister(unittest.TestCase):
    def check(self, declared, original, compiled, caller=None):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        for d in ('src', os.path.join('tests', 'f')):
            os.makedirs(os.path.join(tmp, d))
        files = {'1ST_READ.BIN': words(*original), 'BASE': b'%08X\n' % B,
                 'functions.txt': b'F %08x %d f\n' % (B, 2 * len(original)),
                 'compiler_scan.txt': b'default game shc 5.1r13\ndefault sdk shc 5.1r13\n',
                 os.path.join('src', 'f.c'): ('%s f(void)\n{\n}\n' % declared).encode(),
                 os.path.join('tests', 'f', 'f.json'): b'{"dev": [{}]}', 'driver.py': DRIVER.encode()}
        if caller:
            files[os.path.join('src', 'g.c')] = caller.encode()
        for name, data in files.items():
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        r = subprocess.run([sys.executable, 'driver.py', words(*compiled).hex()], cwd=tmp, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout.split()[1], r.stdout

    def test_declared_float_original_returns_in_r0(self):
        verdict, out = self.check('float', (MOV5_R0, RTS, NOP), (RTS, NOP))
        self.assertEqual(verdict, 'DIFFERS', out)

    def test_declared_int_original_returns_in_fr0(self):
        verdict, out = self.check('int', (FLDI1_FR0, RTS, NOP), (RTS, NOP))
        self.assertEqual(verdict, 'DIFFERS', out)

    def test_declared_register_the_original_returns_in(self):
        for declared, body in (('int', (MOV5_R0, RTS, NOP)), ('float', (FLDI1_FR0, RTS, NOP))):
            verdict, out = self.check(declared, body, body)
            self.assertEqual(verdict, 'EQUIVALENT', out)

    USES = 'int f(void);\nint g(void)\n{\n    return f();\n}\n'
    DROPS = 'int f(void);\nvoid g(void)\n{\n    f();\n}\n'

    def test_void_whose_value_a_caller_uses(self):
        verdict, out = self.check('void', (MOV5_R0, RTS, NOP), (MOV5_R0, RTS, NOP), self.USES)      # even when r0 happens to agree
        self.assertEqual(verdict, 'DIFFERS', out)
        self.assertIn('void', out)

    def test_void_nobody_reads(self):
        for caller in (None, self.DROPS):
            verdict, out = self.check('void', (MOV5_R0, RTS, NOP), (RTS, NOP), caller)
            self.assertEqual(verdict, 'EQUIVALENT', out)

    def test_void_where_the_original_returns_nothing(self):
        verdict, out = self.check('void', (RTS, NOP), (RTS, NOP), self.USES)
        self.assertEqual(verdict, 'EQUIVALENT', out)


if __name__ == '__main__':
    unittest.main()
