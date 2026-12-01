#!/usr/bin/env python3
"""A pool load is read only from an instruction control flow reaches (scripts/tools/1-2-baseline/sdk_identical.py pool_words,
checksizes.py --inner, 5-generated/classify.py _call_target). No game data, no compiler: synthetic machine code. Stdlib only.

A constant after a function's return can decode as `mov.l @(disp,pc),rN` (the low half of the float 0.01 does). Read as a load, it
named two words as a literal the linker fills in, an address the function hands on, or the register a call goes through.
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
RTS, NOP, PR, POP = 0x000B, 0x0009, 0x4F22, 0x4F26


def words(ws):
    return b''.join(struct.pack('<H', w) for w in ws)


class Repo(unittest.TestCase):
    def repo(self, image, functions):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        for d in ('src', 'tests', 'state', 'sdk'):
            os.makedirs(os.path.join(tmp, d))
        files = {'1ST_READ.BIN': image, 'BASE': b'8C010000\n',
                 'functions.txt': ''.join('F %08x %d %s\n' % (B + o, n, name) for o, n, name in functions).encode()}
        for name, data in files.items():
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        return tmp

    def tool(self, tmp, *args):
        r = subprocess.run([sys.executable] + list(args), cwd=tmp, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout + r.stderr


class TestLibraryCompare(Repo):
    # 28 bytes: code up to the return and its slot, then four words of data; the first decodes as mov.l @(0x18,pc),r7
    CODE = [0xE001, 0xE102, 0xE203, 0x301C, 0x302C, 0xE304, 0x303C, RTS, 0x6003, 0x6113]
    GAME = CODE + [0xD700, 0x3C23, 0x1111, 0x2222]
    LIB = CODE + [0xD700, 0x3C23, 0x3333, 0x4444]

    def listed(self, game):
        tmp = self.repo(words(game) + b'\x09\x00' * 16, [(0, 2 * len(game), 'f')])
        with open(os.path.join(tmp, 'sdk', 'x.lib'), 'wb') as f:
            f.write(b'\xee' * 32 + words(self.LIB) + b'\xee' * 32)
        self.tool(tmp, 'tools/1-2-baseline/sdk_identical.py', 'sdk')
        with open(os.path.join(tmp, 'sdk-identical.txt')) as f:
            return [l.split()[0] for l in f if l.strip() and not l.startswith('#')]

    def test_words_no_reached_load_names_are_compared(self):
        self.assertEqual(self.listed(self.GAME), [], 'the two differ in data words no instruction loads')

    def test_the_same_bytes_are_still_the_librarys(self):
        self.assertEqual(self.listed(self.LIB), ['f'])


class TestInner(Repo):
    def test_a_constant_that_decodes_as_a_load_hands_nothing_on(self):
        img = bytearray(b'\x09\x00' * 0x40)
        img[0:8] = words([RTS, 0x6003, 0xD001, 0x3C23])              # f: rts / slot / a constant: `mov.l @(0xc,pc),r0`
        img[0x0C:0x10] = struct.pack('<I', B + 0x24)                 # the word it "loads": an address inside host
        img[0x20:0x2C] = words([RTS, 0x6003, PR, POP, RTS, 0x6003])  # host, with code that opens a frame at +4
        tmp = self.repo(bytes(img), [(0, 16, 'f'), (0x20, 12, 'host')])
        self.assertIn('0 function start(s) inside listed entries', self.tool(tmp, 'tools/1-2-baseline/checksizes.py', '--inner'))


class TestCallTarget(Repo):
    PEEK = '''import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools']
import toolpath, classify
exe = open('1ST_READ.BIN', 'rb').read()
a, sz = 0x8C010000, 20
print('%08x' % classify._call_target(exe, 0x8C010000, a, a + 8, 'jsr', '@r3', None, classify.reachable(exe, 0x8C010000, a, sz)))
'''

    def test_the_load_is_the_reached_one(self):
        img = bytearray(b'\x09\x00' * 0x40)
        # mov.l @(0x14,pc),r3 / bra +2 / nop / a constant: `mov.l @(0x18,pc),r3` / jsr @r3 / nop / rts / nop
        img[0:16] = words([0xD304, 0xA001, NOP, 0xD304, 0x430B, NOP, RTS, NOP])
        img[0x14:0x18] = struct.pack('<I', 0x8C0AAAA0)               # what the code loads
        img[0x18:0x1C] = struct.pack('<I', 0x8C0BBBB0)               # what the constant would "load"
        tmp = self.repo(bytes(img), [(0, 20, 'f')])
        with open(os.path.join(tmp, 'peek.py'), 'w') as f:
            f.write(self.PEEK)
        self.assertEqual(self.tool(tmp, 'peek.py').strip(), '8c0aaaa0')


if __name__ == '__main__':
    unittest.main()
