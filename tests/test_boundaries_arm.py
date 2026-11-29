#!/usr/bin/env python3
"""boundaries.py --discover --values finds a callback whose address only a jump-table arm loads. No game data, no compiler: synthetic
machine code. Stdlib only.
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
CALLBACK = 0x80


def image():
    """main: mov #3,r2 / cmp/hs r2,r1 / bt default / add r1,r1 / mova table,r0 / mov.w @(r0,r1),r0 / braf r0 / nop / three offsets /
    arm 0: loads the callback's address / arms 1 and 2 / default / the pool word. The callback is listed nowhere."""
    img = bytearray(b'\x09\x00' * 0x200)

    def put(o, *ws):
        img[o:o + 2 * len(ws)] = b''.join(struct.pack('<H', w) for w in ws)

    put(0, 0xE203, 0x3122, 0x8900 | ((0x2A - 0x04 - 4) // 2), 0x311C, 0xC701, 0x001D, 0x0023, 0x0009)
    put(0x10, 0x18 - 0x10, 0x1E - 0x10, 0x22 - 0x10)
    put(0x18, 0xD400 | ((0x2C - 0x1C) // 4), 0x000B, 0x0009)        # mov.l @(pool,pc),r4
    put(0x1E, 0x000B, 0xE001)
    put(0x22, 0x000B, 0xE002)
    put(0x2A, 0x000B)
    img[0x2C:0x30] = struct.pack('<I', B + CALLBACK)
    put(CALLBACK, 0x4F22, 0x4F26, 0x000B, 0x0009)
    return bytes(img)


class TestArm(unittest.TestCase):
    def test_callback_loaded_only_in_an_arm_is_a_candidate(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        with open(os.path.join(tmp, '1ST_READ.BIN'), 'wb') as f:
            f.write(image())
        with open(os.path.join(tmp, 'BASE'), 'w') as f:
            f.write('%08X\n' % B)
        with open(os.path.join(tmp, 'functions.txt'), 'w') as f:
            f.write('F %08x 48 main\n' % B)
        r = subprocess.run([sys.executable, 'tools/common/boundaries.py', '--discover', '--values'], cwd=tmp, capture_output=True,
                           text=True, timeout=120)
        self.assertEqual([l.split()[0] for l in r.stdout.splitlines()], ['%08x' % (0x0C010000 + CALLBACK)], r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()
