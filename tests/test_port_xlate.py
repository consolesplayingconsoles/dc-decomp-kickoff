#!/usr/bin/env python3
"""The port's ahead-of-time translation of the functions that have no C (scripts/tools/A-port/xlate.py): each SH-4 instruction becomes a
call of the interpreter's own `exec` with its address and word as constants, so the translated code cannot differ from the interpreted code.
The inputs are made up here: a few instruction words in a made-up executable. No game data, no compiler. Stdlib only.

    one function    each instruction is one exec call at its address; the function's start is a label of the entry switch
    delayed branch  rts and its slot are one statement: the branch, the slot run as in-slot, then the branch finished
    conditional     bt / bf leave the function when the branch is taken (pc is no longer the next address)
    labels          a branch target is a label; so is the address after a call
    skipped         a function listed larger than the executable is left out
    check           the table of code hashes the translation was made from, and the lookup of an address
    write           the file is not touched when its text is the same
    gaps            the bytes after a function in hand (no C, translated) are translated; the bytes after a function that has C are not
    compiled        compiled with sh4.c and run, a made-up function with a loop, a store and a delay slot gives the same r0 and memory
                    translated and interpreted (PORT_XLATE=0), and says which of the two it ran
"""
import os
import platform
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
sys.path.insert(0, os.path.join(TOOLS, 'A-port'))
sys.path.insert(0, TOOLS)
import xlate  # noqa: E402

BASE = 0x8C010000
NOP, RTS = 0x0009, 0x000B
MOV1 = 0xE001            # mov #1,r0
BT_PLUS2 = 0x8900        # bt: target = pc + 4 + 0
BRA_0 = 0xA000           # bra: target = pc + 4 + 0


def make_root(words, funcs):
    """A folder with an executable of the words at BASE, and functions.txt of funcs [(address, size, name)]."""
    d = tempfile.mkdtemp()
    with open(os.path.join(d, '1ST_READ.BIN'), 'wb') as f:
        f.write(b''.join(struct.pack('<H', w) for w in words))
    with open(os.path.join(d, 'BASE'), 'w') as f:
        f.write('%x\n' % BASE)
    with open(os.path.join(d, 'functions.txt'), 'w') as f:
        for a, s, n in funcs:
            f.write('F %x %d %s\n' % (a, s, n))
    return d


class Translation(unittest.TestCase):
    def gen(self, words, funcs, names):
        root = make_root(words, funcs)
        self.addCleanup(lambda: __import__('shutil').rmtree(root))
        inc, chunks = xlate.generate(root, names)
        return '\n'.join([inc] + chunks)

    def test_each_instruction_is_one_exec_call_with_constants(self):
        text = self.gen([MOV1, RTS, NOP], [(BASE, 6, 'f')], [('f', BASE)])
        self.assertIn('exec(0x8C010000U, 0xE001U, 0, &pd)', text, 'the first instruction as a call with its address and word')

    def test_a_delayed_branch_runs_its_slot_then_finishes(self):
        text = self.gen([MOV1, RTS, NOP], [(BASE, 6, 'f')], [('f', BASE)])
        self.assertIn('if (exec(0x8C010002U, 0x000BU, 0, &pd)) { (void)exec(0x8C010004U, 0x0009U, 1, &p2); finish(&pd); }', text,
                      'rts, then its slot as an in-slot instruction, then the branch')

    def test_the_entry_is_a_case_of_the_lookup(self):
        text = self.gen([MOV1, RTS, NOP], [(BASE, 6, 'f')], [('f', BASE)])
        self.assertIn('case 0x8C010000U: return xl_0;', text, 'the function start finds the translated function')

    def test_a_taken_conditional_branch_leaves_to_the_dispatch(self):
        text = self.gen([BT_PLUS2, NOP, NOP, RTS, NOP], [(BASE, 10, 'f')], [('f', BASE)])
        self.assertIn('if (c.pc != 0x8C010002U) goto D;', text, 'bt not taken falls to the next address; taken goes on from pc')

    def test_a_branch_target_is_a_label(self):
        text = self.gen([BRA_0, NOP, NOP, RTS, NOP], [(BASE, 10, 'f')], [('f', BASE)])
        self.assertIn('L8C010004:;', text, 'the address bra lands on')

    def test_a_function_larger_than_the_executable_is_left_out(self):
        text = self.gen([MOV1, RTS, NOP], [(BASE, 600, 'f')], [('f', BASE)])
        self.assertNotIn('static void xl_0', text, 'its code is not all in the file')

    def test_code_hash_reads_mapped_guest_bytes(self):
        """The runtime may map console code above the first four GiB."""
        text = self.gen([RTS, NOP], [(BASE, 4, 'f')], [('f', BASE)])
        self.assertIn('guest_addr(f[i].a)', text, 'translate the code address before hashing its bytes')

    def test_the_code_hash_table_has_the_function(self):
        text = self.gen([MOV1, RTS, NOP], [(BASE, 6, 'f')], [('f', BASE)])
        self.assertIn('{0x8C010000U, 6, 0x', text, 'the build checks the code in memory is the code it read')
        self.assertEqual(xlate.fnv(b''), 0x811C9DC5, 'FNV-1a of nothing')


class Gaps(unittest.TestCase):
    def test_only_the_bytes_after_a_function_in_hand_are_taken(self):
        # f (in hand, no C) and g (has C), each followed by 8 bytes before the next entry
        words = [RTS, NOP, 0, 0, 0, 0, RTS, NOP, 0, 0, 0, 0, RTS, NOP]
        root = make_root(words, [(BASE, 4, 'f'), (BASE + 12, 4, 'g'), (BASE + 24, 4, 'h')])
        self.addCleanup(lambda: shutil.rmtree(root))
        self.assertEqual(xlate.gaps(root, hand={BASE}), [(BASE + 4, 8)], 'the gap after f; not the one after g')
        inc, chunks = xlate.generate(root, [('f', BASE)])
        text = '\n'.join([inc] + chunks)
        self.assertIn('gap_%08x' % (BASE + 4), text)
        self.assertNotIn('gap_%08x' % (BASE + 16), text, 'the bytes after a function that has C are not translated')


class Compiled(unittest.TestCase):
    """The translated function and the interpreter, side by side: sh4.c compiled with an xlate.inc made here, run both ways."""
    CODE = [0xE000,        # mov #0,r0
            0xE105,        # mov #5,r1
            0x301C,        # loop: add r1,r0
            0x4110,        #       dt r1
            0x8BFC,        #       bf loop
            0x2402,        # mov.l r0,@r4
            0x000B,        # rts
            0x7001]        #   add #1,r0   (the delay slot)

    @classmethod
    def setUpClass(cls):
        cls.cc = shutil.which('clang') or shutil.which('clang-16') or shutil.which('cc')
        if not cls.cc:
            raise unittest.SkipTest('no C compiler')
        cls.tmp = tempfile.mkdtemp()
        root = make_root(cls.CODE, [(BASE, 2 * len(cls.CODE), 'f')])
        cls.chunks = xlate.write(root, [('f', BASE)], os.path.join(cls.tmp, 'xlate.inc'))
        shutil.rmtree(root)
        rt = os.path.join(os.path.dirname(TOOLS), '..', 'template', 'port', 'runtime')
        arm = sys.platform == 'darwin' and platform.machine() == 'arm64'
        port = os.path.join(rt, '..', 'macos-arm64' if arm else 'linux-x86-64')
        mapping = [os.path.join(port, 'mac_memory.c')] if arm else []
        if sys.platform == 'darwin' and not arm:
            mapping = ['-Wl,-pagezero_size,0x1000']
        cdir = os.path.join(HERE, 'c')
        cls.exe = os.path.join(cls.tmp, 't')
        r = subprocess.run([cls.cc, '-O1', '-I' + cls.tmp, '-I' + cdir, '-I' + rt, '-I' + port,
                            '-I' + os.path.join(rt, '..', 'third_party', 'sa_numeric'), '-DPORT_NAME="t"', '-DPORT_TITLE="t"', '-DPORT_ASPECT_W=4', '-DPORT_ASPECT_H=3',
                            '-o', cls.exe, os.path.join(cdir, 'test_sh4_xlate.c'), os.path.join(rt, 'sh4.c')] + cls.chunks + ['-lm']
                           + mapping,
                           capture_output=True, text=True)
        if r.returncode:
            raise AssertionError('sh4.c with xlate.inc does not compile: %s' % r.stderr[-600:])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def run_with(self, off):
        env = dict(os.environ)
        env.pop('PORT_XLATE', None)
        if off:
            env['PORT_XLATE'] = '0'
        r = subprocess.run([self.exe], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return dict(x.split('=') for x in r.stdout.split() if '=' in x)

    def test_translated_and_interpreted_agree(self):
        t, i = self.run_with(False), self.run_with(True)
        self.assertEqual(t['xlated'], '1', 'the translated run ran translated code')
        self.assertEqual(i['xlated'], '0', 'PORT_XLATE=0 runs the interpreter')
        self.assertEqual((t['r0'], t['mem']), (i['r0'], i['mem']), 'same result and same memory')
        self.assertEqual((t['r0'], t['mem']), ('16', '15'), 'and the result the code means: 5+4+3+2+1 stored, plus 1 in the slot')


class Files(unittest.TestCase):
    """The translation is in several files, so the host compiler can work on them together."""
    def test_functions_are_split_into_files_of_about_chunk_instructions(self):
        root = make_root([MOV1, RTS, NOP] * 3, [(BASE, 6, 'f'), (BASE + 6, 6, 'g'), (BASE + 12, 6, 'h')])
        self.addCleanup(lambda: shutil.rmtree(root))
        inc, chunks = xlate.generate(root, [('f', BASE), ('g', BASE + 6), ('h', BASE + 12)], chunk=8)
        self.assertEqual(len(chunks), 2, 'three functions of four exec calls each, eight to a file: two files')
        self.assertTrue(all(c.startswith('/* generated') and '#include "sh4_exec.h"' in c for c in chunks))
        self.assertIn('void xl_0(void);', inc, 'the table finds functions in the other files')
        self.assertNotIn('static void xl_', '\n'.join(chunks), 'a function in one file is called from the table in another')

    def test_a_file_that_did_not_change_is_not_written_and_a_stale_one_goes(self):
        root = make_root([MOV1, RTS, NOP], [(BASE, 6, 'f')])
        self.addCleanup(lambda: shutil.rmtree(root))
        out = tempfile.mkdtemp()
        self.addCleanup(lambda: shutil.rmtree(out))
        inc = os.path.join(out, 'xlate.inc')
        first = xlate.write(root, [('f', BASE)], inc)
        os.utime(first[0], ns=(10**9, 10**9))
        xlate.write(root, [('f', BASE)], inc)
        self.assertEqual(os.stat(first[0]).st_mtime_ns, 10**9, 'the object made from it stays')
        with open(os.path.join(out, 'xlate_7.c'), 'w') as f:
            f.write('old')
        xlate.write(root, [('f', BASE)], inc)
        self.assertFalse(os.path.exists(os.path.join(out, 'xlate_7.c')), 'a file of an earlier, longer translation is removed')


class Writing(unittest.TestCase):
    def test_the_file_is_not_written_again_when_nothing_changed(self):
        root = make_root([MOV1, RTS, NOP], [(BASE, 6, 'f')])
        self.addCleanup(lambda: __import__('shutil').rmtree(root))
        out = os.path.join(root, 'x.inc')
        xlate.write(root, [('f', BASE)], out)
        first = os.stat(out).st_mtime_ns
        os.utime(out, ns=(first - 10**9, first - 10**9))
        before = os.stat(out).st_mtime_ns
        xlate.write(root, [('f', BASE)], out)
        self.assertEqual(os.stat(out).st_mtime_ns, before, 'a build that changed nothing leaves the file (and the objects made from it) alone')


if __name__ == '__main__':
    unittest.main()
