#!/usr/bin/env python3
"""Functions whose callers read a register they leave (scripts/tools/5-generated/classify.py, left_for_caller and no_c_form).

The calling convention lets a callee change r1-r7, so C promises nothing about them at return, and the check of a function's
C does not compare them. Hand-written code does rely on them: a loop calls a handler and reads the pointer the handler moved on
in r4. Such a handler passes as C and its caller breaks. The fact belongs to the callee: it is listed as having no C form.

    direct     a call by a pool constant, then a read of r4: the callee is listed with the caller, the address and the register
               a read of r0 is the result, a register written first is the caller's own, a compiler helper keeps its own rules
               a register the caller wrote on one path and not on another is a variable its C left unset (compiled code does
               that): only a register the call left on every path to the read is listed
    table      a call through a table of function addresses (a base from the pool, an index added, the entry loaded): every
               listed function of the table is listed; the base may be moved to another register, and code functions.txt does
               not list may sit between the entries
    verdict    no_c_form says it for the callee, in a repo

No game data. Stdlib only.
"""
import os
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '5-generated'))
import classify  # noqa: E402

BASE = 0x8C010000
NOP = 0x0009
READ_R4, READ_R0, WRITE_R4 = 0x6041, 0x6103, 0xE400      # mov.w @r4,r0; mov r0,r1; mov #0,r4
HANDLERS = [0x000B, 0x7404, 0x000B, 0x7408]              # at BASE + 0x20: rts; add #4,r4, and at + 0x24: rts; add #8,r4
CALLER, HANDLER, HANDLER2 = BASE, BASE + 0x20, BASE + 0x24


def image(words):
    return b''.join(struct.pack('<I', w[1]) if isinstance(w, tuple) else struct.pack('<H', w) for w in words) + b'\x09\x00' * 16


def direct(after):
    """the caller at BASE: calls the handler by a pool constant, then runs `after`"""
    return image([0x4F22,              # sts.l pr,@-r15
                  0xD303,              # mov.l @(pool),r3     the pool word at BASE + 0x10
                  0x430B,              # jsr @r3
                  NOP,
                  after,
                  0x4F26,              # lds.l @r15+,pr
                  0x000B,              # rts
                  NOP,
                  ('L', HANDLER),      # the pool
                  NOP, NOP, NOP, NOP, NOP, NOP] + HANDLERS)


def unset_on_one_path():
    """the caller at BASE: calls the handler, writes r4 on one side of a branch only, then reads it where the sides meet"""
    return image([0x4F22,              # sts.l pr,@-r15
                  0xD305,              # mov.l @(pool),r3     the pool word at BASE + 0x18
                  0x430B,              # jsr @r3
                  NOP,
                  0x2008,              # tst r0,r0
                  0x8900,              # bt (to the read)
                  WRITE_R4,
                  READ_R4,             # at BASE + 0xE: r4 is the caller's own on one side
                  0x4F26,              # lds.l @r15+,pr
                  0x000B,              # rts
                  NOP, NOP,
                  ('L', HANDLER),      # the pool
                  NOP, NOP] + HANDLERS)


def table(offset=False, copy=False, gap=False):
    """the caller at BASE: loads a table's base from the pool, adds r5 to it when offset, loads an entry and calls it, then reads
    r4; the table at BASE + 0x30 holds the two handlers"""
    entries = [('L', HANDLER)] + ([('L', BASE + 0x28)] if gap else []) + [('L', HANDLER2), ('L', 0)]
    return image([0x4F22,                         # sts.l pr,@-r15
                  0xDE05,                         # mov.l @(pool),r14     the pool word at BASE + 0x18
                  0x3E5C if offset else NOP,      # add r5,r14
                  0x6DE3 if copy else 0xE000,     # mov r14,r13 (the base moved to r13), or mov #0,r0
                  0x63D2 if copy else 0x03EE,     # mov.l @r13,r3, or mov.l @(r0,r14),r3
                  0x430B,                         # jsr @r3
                  NOP,
                  READ_R4,                        # at BASE + 0xE
                  0x4F26,                         # lds.l @r15+,pr
                  0x000B,                         # rts
                  NOP, NOP,
                  ('L', BASE + 0x30),             # the pool: the table
                  NOP, NOP] + HANDLERS + [NOP] * 4 + entries)


FUNCS = [(CALLER, 0x14, 'caller'), (HANDLER, 4, 'handler'), (HANDLER2, 4, 'handler2')]
TABLE_FUNCS = [(CALLER, 0x1C, 'caller'), (HANDLER, 4, 'handler'), (HANDLER2, 4, 'handler2')]


class Direct(unittest.TestCase):
    def test_a_register_read_after_the_call_lists_the_callee(self):
        got = classify.left_for_caller(direct(READ_R4), BASE, FUNCS)
        self.assertEqual(got, {HANDLER: (CALLER, BASE + 8, 4)}, 'the callee, with its caller, where it reads and which register')

    def test_the_result_register_is_not_listed(self):
        self.assertEqual(classify.left_for_caller(direct(READ_R0), BASE, FUNCS), {}, 'r0 after a call is its result')

    def test_a_register_the_caller_writes_first_is_its_own(self):
        self.assertEqual(classify.left_for_caller(direct(WRITE_R4), BASE, FUNCS), {}, 'a write of r4 reads nothing of the callee')

    def test_a_register_written_on_one_path_only_is_not_listed(self):
        funcs = [(CALLER, 0x18, 'caller'), (HANDLER, 4, 'handler')]
        self.assertEqual(classify.left_for_caller(unset_on_one_path(), BASE, funcs), {},
                         'a variable the C left unset on one side: the read does not rely on the callee')

    def test_a_compiler_helper_is_not_listed(self):
        funcs = [(CALLER, 0x14, 'caller'), (HANDLER, 4, '_divls')]
        self.assertEqual(classify.left_for_caller(direct(READ_R4), BASE, funcs), {},
                         "the compiler's own helpers keep registers by their own rules and are never written as C")


class Table(unittest.TestCase):
    def test_every_listed_function_of_a_called_table_is_listed(self):
        got = classify.left_for_caller(table(), BASE, TABLE_FUNCS)
        self.assertEqual(got, {HANDLER: (CALLER, BASE + 0xE, 4), HANDLER2: (CALLER, BASE + 0xE, 4)}, 'both handlers of the table')

    def test_a_base_with_an_index_added_is_still_the_table(self):
        self.assertEqual(sorted(classify.left_for_caller(table(offset=True), BASE, TABLE_FUNCS)), [HANDLER, HANDLER2])

    def test_a_base_moved_to_another_register_is_followed(self):
        self.assertEqual(sorted(classify.left_for_caller(table(offset=True, copy=True), BASE, TABLE_FUNCS)), [HANDLER, HANDLER2])

    def test_unlisted_code_between_entries_does_not_end_the_table(self):
        self.assertEqual(sorted(classify.left_for_caller(table(gap=True), BASE, TABLE_FUNCS)), [HANDLER, HANDLER2],
                         'the entry functions.txt does not list is passed over, the one after it is still in the table')


class Verdict(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.TemporaryDirectory()
        self.addCleanup(self.repo.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.repo.name)
        with open('functions.txt', 'w') as f:
            f.writelines('F %08x %d %s\n' % fn for fn in FUNCS)
        for cache in ('_NAMES', '_SPANS', '_LEFT', '_STARTS'):      # what the classifier read of another folder's functions.txt
            old = getattr(classify, cache)
            self.addCleanup(setattr, classify, cache, old)
            setattr(classify, cache, {} if cache == '_SPANS' else None)

    def test_the_callee_has_no_c_form_and_says_why(self):
        exe = direct(READ_R4)
        why = ' '.join(classify.no_c_form(exe, BASE, HANDLER, 4))
        self.assertIn('reads r4 after calling it', why, 'the reason names the register')
        self.assertIn('caller', why, 'and the caller')
        other = ' '.join(classify.no_c_form(exe, BASE, HANDLER2, 4))
        self.assertNotIn('after calling it', other, 'a function nobody calls that way is not')


if __name__ == '__main__':
    unittest.main()
