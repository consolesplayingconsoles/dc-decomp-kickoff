#!/usr/bin/env python3
"""A value the function set in r4-r7 and reads after a call is still that value when the callee's code never names the register
and calls nothing: the generator goes on with it (scripts/tools/5-generated/gen_equiv/gen_core.py, kept_by) instead of reading a
local nothing assigned. A callee that writes the register is as before: what is read after it is the callee's leftover.
From Jet Set Radio FUN_8c0dadf0, native port: its loop counter is r7 across a call to FUN_8c0dad04, a leaf that never touches r7;
the C counted from a local never set, the cases never entered the loop, and the port faulted there.
No game data, no compiler: synthetic machine code, and only the generated text is read. Stdlib only.
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
B = 0x8C010000
RTS, NOP = 0x000B, 0x0009
FUNCS = [(0x00, 24, 'keeper'), (0x20, 24, 'clobbered'), (0x40, 4, 'leaf'), (0x50, 6, 'writer')]
WRITE = '''import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools', 'tools/5-generated/gen_equiv']
import toolpath, gen_core, gen_drv, gen_pipe
gen_core._SCAN_SAVE = False
name = sys.argv[1]
print(gen_drv.build(name, gen_pipe.variants(name, False)[0], False)[0])
'''
UNSET = re.compile(r'^\s*(?:register\s+)?int (t\d+);\s*$', re.M)


def unset(text):
    """the locals declared and never assigned"""
    return [v for v in UNSET.findall(text) if not re.search(r'\b%s\s*=[^=]' % v, text)]


class TestKeptRegister(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)
        shutil.copytree(os.path.join(SCRIPTS, 'tools'), os.path.join(cls.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        img = bytearray(b'\x09\x00' * 0x30)

        def put(o, *ws):
            img[o:o + 2 * len(ws)] = b''.join(struct.pack('<H', w) for w in ws)
        # sts.l pr,@-r15 / mov #3,r7 / mov.l pool,r0 / jsr @r0 / nop / add r7,r0 / lds.l @r15+,pr / rts / nop / pad / pool
        for o, callee in ((0x00, 0x40), (0x20, 0x50)):
            put(o, 0x4F22, 0xE703, 0xD003, 0x400B, NOP, 0x307C, 0x4F26, RTS, NOP, NOP)
            img[o + 0x14:o + 0x18] = struct.pack('<I', B + callee)
        put(0x40, RTS, 0x6043)                 # leaf: rts / mov r4,r0
        put(0x50, 0xE705, RTS, 0x6043)         # writer: mov #5,r7 / rts / mov r4,r0
        files = {'1ST_READ.BIN': bytes(img), 'BASE': b'8C010000\n', 'write.py': WRITE.encode(),
                 'functions.txt': ''.join('F %08x %d %s\n' % (B + o, n, name) for o, n, name in FUNCS).encode()}
        for d in ('src', 'tests', 'state'):
            os.makedirs(os.path.join(cls.tmp, d))
        for name, data in files.items():
            with open(os.path.join(cls.tmp, name), 'wb') as f:
                f.write(data)

    def text(self, name):
        r = subprocess.run([sys.executable, 'write.py', name], cwd=self.tmp, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def test_a_register_the_leaf_never_names_keeps_its_value_across_the_call(self):
        text = self.text('keeper')
        self.assertEqual(unset(text), [], 'r7 was set to 3 before the call and the leaf leaves it: no local read unset:\n' + text)
        self.assertIn('0x3', text, 'the value set before the call is the one added after it:\n' + text)

    def test_a_register_the_callee_writes_is_its_leftover_as_before(self):
        text = self.text('clobbered')
        self.assertNotEqual(unset(text), [], 'the callee wrote r7: what is read after the call is not the 3 set before it:\n' + text)


if __name__ == '__main__':
    unittest.main()
