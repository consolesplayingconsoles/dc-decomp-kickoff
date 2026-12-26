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
"""
import os
import struct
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
        return xlate.generate(root, names)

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

    def test_the_code_hash_table_has_the_function(self):
        text = self.gen([MOV1, RTS, NOP], [(BASE, 6, 'f')], [('f', BASE)])
        self.assertIn('{0x8C010000U, 6, 0x', text, 'the build checks the code in memory is the code it read')
        self.assertEqual(xlate.fnv(b''), 0x811C9DC5, 'FNV-1a of nothing')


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
