#!/usr/bin/env python3
"""A function hands its caller back r8-r14 and r15 as they came (scripts/tools/sim/sh4sim.py run, scripts/tools/sim/equiv.py same).
No game data, no compiler: synthetic machine code. Stdlib only.

The check compared the calls, the memory, the result and SR, never the registers the calling convention says a function keeps. C built
so that it saved only pr and wrote r12-r14 passed as Equivalent, and its caller, which keeps its pointers in r9-r14, came back with
garbage in one and faulted on the store through it.

    report    a run lists the registers of r8-r14 and r15 that differ at return from their entry values: none for a function that saves
              and restores the one it uses, that one for a function that writes it without saving it
    differ    two runs that disagree on that list differ ("kept registers"), whatever else they agree on
"""
import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
BASE = 0x0C010000
RTS, NOP = 0x000B, 0x0009
SAVES = struct.pack('<6H', 0x2FC6, 0xEC05, 0x60C3, 0x6CF6, RTS, NOP)      # mov.l r12,@-r15 / mov #5,r12 / mov r12,r0 / mov.l @r15+,r12 / rts / nop
CLOBBERS = struct.pack('<4H', 0xEC05, 0x60C3, RTS, NOP)                   # mov #5,r12 / mov r12,r0 / rts / nop


class TestEquivSaved(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore, modules)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        os.chdir(self.tmp)
        with open('f.bin', 'wb') as f:
            f.write(SAVES + CLOBBERS + b'\x09\x00' * 32)
        sys.path[:0] = [os.path.join(TOOLS, 'sim'), TOOLS]
        import toolpath  # noqa: F401
        import sh4sim
        self.sim = sh4sim

    @staticmethod
    def _restore(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def run_at(self, off, size):
        case = {'exe': 'f.bin', 'base': '%08X' % BASE, 'entry': '%08X' % (BASE + off), 'end': '%08X' % (BASE + off + size),
                'regs': {'r12': '12345678'}}
        r = self.sim.run(case, self.tmp)
        self.assertIsNone(r['error'])
        return r

    def test_report(self):
        self.assertEqual(self.run_at(0, len(SAVES)).get('kept_changed'), [], 'r12 is saved and restored: nothing changed')
        self.assertEqual(self.run_at(len(SAVES), len(CLOBBERS)).get('kept_changed'), ['r12'], 'r12 written and not restored')

    def test_differ(self):
        sys.path.insert(0, os.path.join(TOOLS, '5-generated', 'gen_equiv'))
        with open('BASE', 'w') as f:
            f.write('%08X\n' % BASE)
        with open('1ST_READ.BIN', 'wb') as f:
            f.write(SAVES + CLOBBERS)
        with open('functions.txt', 'w') as f:
            f.write('F %08x %d saves\nF %08x %d clobbers\n' % (BASE, len(SAVES), BASE + len(SAVES), len(CLOBBERS)))
        import equiv
        a, b = self.run_at(0, len(SAVES)), self.run_at(len(SAVES), len(CLOBBERS))
        ok, why = equiv.same(a, b, ['r0'], {})
        self.assertFalse(ok, 'the C changed r12 and the original kept it: they differ')
        self.assertIn('kept registers', why)
        self.assertTrue(equiv.same(a, a, ['r0'], {})[0])

    def test_pragma(self):
        # `#pragma noregalloc` / `noregsave` change which registers the compiled C keeps for its caller: C that must behave like the
        # compiler's build of the original is not checked with one, and no tool writes one
        sys.path.insert(0, os.path.join(TOOLS, '5-generated', 'gen_equiv'))
        import equiv
        for line in ('#pragma noregalloc(f)', '#pragma noregsave(f, g)', '  #pragma  noregalloc (f)'):
            with open('f.c', 'w') as f:
                f.write('int g(void);\n%s\nint f(void) { return g(); }\n' % line)
            with self.assertRaises(SystemExit) as e:
                equiv.main(['equiv.py', 'f.c'])
            self.assertIn('#pragma noreg', str(e.exception))
        for root, _, files in os.walk(TOOLS):
            for name in files:
                if name.endswith('.py') and name != 'equiv.py':
                    text = open(os.path.join(root, name), encoding='utf-8', errors='replace').read()
                    self.assertNotRegex(text, r'pragma\s+noreg(?:alloc|save)', '%s writes the pragma' % name)


if __name__ == '__main__':
    unittest.main()
