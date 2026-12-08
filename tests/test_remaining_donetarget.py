#!/usr/bin/env python3
"""An entry with no C form that branches to a function already done is not listed as "likely not a function"
(scripts/tools/5-generated/remaining.py, classify.not_functions). No game data, no compiler: synthetic bytes. Stdlib only.

An entry is likely no function when it branches to a place where no function is. remaining.py asked that with only the functions
still to do as "where a function is", so a branch to a function that was proven went nowhere, and a real routine was listed for
removal. progress.py asked it with every listed function and did not list it: the two reports disagreed.

    to a done function       a routine with a register convention of its own that ends in a `bra` to a proven function: not listed
    to no function           the same routine with its `bra` to a place nothing is listed at: listed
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
B = 0x0C0D5000
RTS, NOP, MOV_R9_R0 = 0x000B, 0x0009, 0x6093      # mov r9,r0: reads a register C does not pass


def bra(at, to):
    return 0xA000 | (((to - at - 4) // 2) & 0xFFF)


class TestDoneTarget(unittest.TestCase):
    def remaining(self, target):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        img = bytearray(b'\x09\x00' * 0x800)
        code = {0: [RTS, NOP], 0x40: [MOV_R9_R0, bra(0x42, target), NOP], 0x200: [RTS, NOP]}
        for o, ws in code.items():
            img[o:o + 2 * len(ws)] = b''.join(struct.pack('<H', w) for w in ws)
        for d in ('src', 'tests', 'state', 'build', 'docs'):
            os.makedirs(os.path.join(tmp, d))
        files = {'1ST_READ.BIN': bytes(img), 'BASE': b'%08X\n' % B, 'sdk-verified.txt': b'',
                 os.path.join('tests', 'equivalent.txt'): b'proven\nlater\n',
                 'functions.txt': b'F %08x 4 proven\nF %08x 6 convention\nF %08x 4 later\n' % (B, B + 0x40, B + 0x200)}
        for name, data in files.items():
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(data)
        r = subprocess.run([sys.executable, 'tools/5-generated/remaining.py'], cwd=tmp, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, universal_newlines=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout)
        return r.stdout

    def test_a_branch_to_a_done_function_is_no_sign(self):
        out = self.remaining(0)
        self.assertNotIn('likely not a function: convention', out, 'its `bra` goes to the start of a proven function:\n' + out)

    def test_a_branch_to_no_function_still_is(self):
        out = self.remaining(0x400)
        self.assertRegex(out, r'likely not a function: convention\b.*where no function is')


if __name__ == '__main__':
    unittest.main()
