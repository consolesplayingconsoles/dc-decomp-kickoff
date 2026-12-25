#!/usr/bin/env python3
"""The function-by-function pass of scripts/tools/1-2-baseline/sdk_masked.py: which library function an unnamed function of
the game is, when the two differ only in what depends on where code sits. No game data, no compiler: a library of a few
functions (a link map and an ELF written here) and a game image with the same code at other addresses. Stdlib only.

    unresolved   a library linked alone leaves a call into another library as 0 in its pool, and 0 is also the address of
                 the library's first function: the word is not that function's name, so it does not clash with the callee
                 the game names
    clash        a pool word the library does resolve to a name still has to agree with the game's name
    unreached    words inside a function that none of its instructions reach or load (a pool it branches over, which its
                 neighbours load from) are not compared
    indirect     a function that jumps through a register cannot be followed: its words are all compared, as before
    other_file   link order is the order inside one source file of the library (a module of its link map): a game links
                 the files in its own order, so a named neighbour from another file says nothing, and a function with no
                 named neighbour in its own file is named on its code when one library function matches
    same_file    a named neighbour from the same file still has to be on the right side
    two_claims   two functions of the game with the code of one library function (the second is another function with the
                 same code): the name goes to the one that also sits in the library's order across files, where before
                 neither got it
    twins        two library functions with the same code, in two files the game has no named function of: the one that
                 sits between the game's named neighbours in the library's order across files is the one
    twin_maybe   one of the twins has a named neighbour of its own file on one side, on the right side: it may be that
                 one, so the order across files does not give the name to the other
    too_far      a source file's code is one block: a named function further away than its file is long is not a
                 neighbour from the same file, so it settles nothing and rules nothing out
    other_lib    a function with no named neighbour in its file is named on its code only among functions of the same
                 library: the same code in the middle of another library's functions is not that function
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '1-2-baseline', 'sdk_masked.py')
BASE = 0x8C010000
RTS, NOP = 0x000B, 0x0009
ANCHOR = [0xE001, 0xE102, 0xE203, 0xE304, RTS, NOP, NOP, NOP] + [NOP] * 8      # 32 bytes, named in the game and the library


def caller(pool):
    """mov.l @(2,pc),r3 ; jsr @r3 ; nop ; rts ; nop ; nop ; the long it calls through"""
    return struct.pack('<6HI', 0xD302, 0x430B, NOP, RTS, NOP, NOP, pool)


def skipper(a, b, c, jump=0xA006):
    """mov #1,r0 ; mov #2,r1 ; bra over ; nop ; three longs it never loads ; over: mov #3,r2 ; rts ; nop ; nop"""
    return struct.pack('<4H3I4H', 0xE001, 0xE102, jump, NOP, a, b, c, 0xE203, RTS, NOP, NOP)


WANTED = struct.pack('<8H', 0xE011, 0xE122, 0xE233, 0xE344, RTS, NOP, NOP, NOP)
MODULES = """
SECTION NAME                         START    -     END        LENGTH
              UNIT NAME                        MODULE NAME

ATTRIBUTE  :   CODE  NOSHR

PSG                               H'00000000  -  H'0000001F  H'00000020
              %s                             %s
                                  H'00000020  -  H'0000002F  H'00000010
              %s                             %s
"""


def elf(code):
    head = b'\x7fELF\x01\x01\x01' + b'\0' * 9 + struct.pack('<HHIIIIIHHHHHH', 2, 42, 1, 0, 52, 0, 0, 52, 32, 1, 0, 0, 0)
    return head + struct.pack('<8I', 1, 84, 0, 0, len(code), len(code), 5, 4) + code


class Masked(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def run_swapped(self, first_file, wanted_file):
        """the library has `first` then `wanted`, each in the source file named; the game has the code of `wanted`, unnamed,
        before `first`. Returns the names the tool proposes."""
        link = os.path.join(self.tmp, 'tbl', 'link')
        repo = os.path.join(self.tmp, 'repo')
        os.makedirs(link)
        os.makedirs(repo)
        anchor = struct.pack('<16H', *ANCHOR)
        with open(os.path.join(link, 'lib.elf'), 'wb') as fp:
            fp.write(elf(anchor + WANTED))
        with open(os.path.join(link, 'lib.map'), 'w') as fp:
            fp.write(MODULES % (first_file, first_file, wanted_file, wanted_file)
                     + "_first        H'00000000  ENT\n_wanted       H'00000020  ENT\n")
        exe = os.path.join(self.tmp, 'game.bin')
        with open(exe, 'wb') as fp:
            fp.write(WANTED + anchor)
        with open(os.path.join(repo, 'BASE'), 'w') as fp:
            fp.write('%08X\n' % BASE)
        with open(os.path.join(repo, 'functions.txt'), 'w') as fp:
            fp.write('F %08x 16 FUN_%08x\nF %08x 32 first\n' % (BASE, BASE, BASE + 0x10))
        with open(os.path.join(repo, 'sdk.txt'), 'w') as fp:
            fp.write('range %08x %08x\n' % (BASE, BASE + 0x30))
        r = subprocess.run([sys.executable, TOOL, repo, exe, os.path.join(self.tmp, 'tbl')], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return [l.split()[:3] for l in r.stdout.splitlines()]

    def test_a_neighbour_from_another_source_file_does_not_decide_the_order(self):
        got = self.run_swapped('filea', 'fileb')
        self.assertEqual(got, [['%08x' % BASE, 'wanted', 'match']], 'the game links the two files the other way round')

    def test_a_neighbour_from_the_same_source_file_has_to_be_on_the_right_side(self):
        got = self.run_swapped('filea', 'filea')
        self.assertEqual(got, [], 'inside one file the order is the library\'s')

    def run_layout(self, libs, game):
        """libs: {library: [(name, source file, code), ...]} in link order; game: [(name or None, code), ...] from BASE.
        Returns the names the tool proposes."""
        link = os.path.join(self.tmp, 'tbl', 'link')
        repo = os.path.join(self.tmp, 'repo')
        os.makedirs(link)
        os.makedirs(repo)
        for lib, fns in libs.items():
            at, sects, syms = 0, '', ''
            for name, src, code in fns:
                sects += "%-34sH'%08X  -  H'%08X  H'%08X\n              %-33s%s\n" % (
                    '' if at else 'PSG', at, at + len(code) - 1, len(code), src, src)
                syms += "_%-12s H'%08X  ENT\n" % (name, at)
                at += len(code)
            with open(os.path.join(link, lib + '.elf'), 'wb') as fp:
                fp.write(elf(b''.join(code for _, _, code in fns)))
            with open(os.path.join(link, lib + '.map'), 'w') as fp:
                fp.write('\nSECTION NAME                         START    -     END        LENGTH\n'
                         '              UNIT NAME                        MODULE NAME\n\n' + sects + '\n' + syms)
        exe = os.path.join(self.tmp, 'game.bin')
        at, lines = BASE, ''
        for name, code in game:
            lines += 'F %08x %d %s\n' % (at, len(code), name or 'FUN_%08x' % at)
            at += len(code)
        with open(exe, 'wb') as fp:
            fp.write(b''.join(code for _, code in game))
        with open(os.path.join(repo, 'BASE'), 'w') as fp:
            fp.write('%08X\n' % BASE)
        with open(os.path.join(repo, 'functions.txt'), 'w') as fp:
            fp.write(lines)
        with open(os.path.join(repo, 'sdk.txt'), 'w') as fp:
            fp.write('range %08x %08x\n' % (BASE, at))
        r = subprocess.run([sys.executable, TOOL, repo, exe, os.path.join(self.tmp, 'tbl')], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return [l.split()[:3] for l in r.stdout.splitlines()]

    def test_a_name_two_functions_claim_goes_to_the_one_in_the_library_s_order(self):
        first, last = struct.pack('<16H', *ANCHOR), struct.pack('<8H', 0xE055, 0xE166, 0xE277, 0xE388, RTS, NOP, NOP, NOP)
        between = struct.pack('<8H', 0xE099, 0xE1AA, 0xE2BB, 0xE3CC, RTS, NOP, NOP, NOP)
        got = self.run_layout({'lib': [('first', 'filea', first), ('wanted', 'fileb', WANTED), ('last', 'filec', last)]},
                              [('first', first), (None, WANTED), (None, between), ('last', last), (None, WANTED)])
        self.assertEqual(got, [['%08x' % (BASE + 0x20), 'wanted', 'match']],
                         'the one between `first` and `last`, as in the library; the one after `last` is another function')

    def test_twins_from_files_with_no_named_function_are_told_apart_by_the_order_across_files(self):
        first, last = struct.pack('<16H', *ANCHOR), struct.pack('<8H', 0xE055, 0xE166, 0xE277, 0xE388, RTS, NOP, NOP, NOP)
        between = struct.pack('<8H', 0xE099, 0xE1AA, 0xE2BB, 0xE3CC, RTS, NOP, NOP, NOP)     # so the distances differ
        got = self.run_layout({'lib': [('first', 'filea', first), ('wanted', 'fileb', WANTED), ('last', 'filec', last),
                                       ('twin', 'filed', WANTED)]},
                              [('first', first), (None, WANTED), (None, between), ('last', last)])
        self.assertEqual(got, [['%08x' % (BASE + 0x20), 'wanted', 'twin,_link_order']],
                         '`twin` comes after `last` in the library, and this one is before it')

    def test_a_twin_its_own_file_does_not_rule_out_keeps_the_name_open(self):
        first, last = struct.pack('<16H', *ANCHOR), struct.pack('<8H', 0xE055, 0xE166, 0xE277, 0xE388, RTS, NOP, NOP, NOP)
        between = struct.pack('<8H', 0xE099, 0xE1AA, 0xE2BB, 0xE3CC, RTS, NOP, NOP, NOP)
        mate = struct.pack('<8H', 0xE0DD, 0xE1EE, 0xE2FF, 0xE312, RTS, NOP, NOP, NOP)
        rest = struct.pack('<64H', *([0xE4F0 + k for k in range(8)] * 8))           # the file is long enough to reach
        got = self.run_layout({'lib': [('first', 'filea', first), ('wanted', 'fileb', WANTED), ('last', 'filec', last),
                                       ('mate', 'filed', mate), ('twin', 'filed', WANTED), ('rest', 'filed', rest)]},
                              [('mate', mate), ('first', first), (None, WANTED), (None, between), ('last', last)])
        self.assertEqual(got, [], '`mate` is before it, as in `twin`\'s file: it can be `twin`')

    def test_a_named_function_further_away_than_its_file_is_long_is_not_a_neighbour(self):
        first, last = struct.pack('<16H', *ANCHOR), struct.pack('<8H', 0xE055, 0xE166, 0xE277, 0xE388, RTS, NOP, NOP, NOP)
        between = struct.pack('<8H', 0xE099, 0xE1AA, 0xE2BB, 0xE3CC, RTS, NOP, NOP, NOP)
        mate = struct.pack('<8H', 0xE0DD, 0xE1EE, 0xE2FF, 0xE312, RTS, NOP, NOP, NOP)
        got = self.run_layout({'lib': [('first', 'filea', first), ('wanted', 'fileb', WANTED), ('last', 'filec', last),
                                       ('mate', 'filed', mate), ('twin', 'filed', WANTED)]},
                              [('mate', mate), ('first', first), (None, WANTED), (None, between), ('last', last)])
        self.assertEqual(got, [['%08x' % (BASE + 0x30), 'wanted', 'twin,_link_order']],
                         '`twin`\'s file is 32 bytes and `mate` is 48 before it: it is not `twin`')

    def test_code_alone_does_not_name_a_function_among_another_library_s(self):
        first = struct.pack('<16H', *ANCHOR)
        got = self.run_layout({'lib': [('first', 'filea', first)], 'zlib': [('wanted', 'filex', WANTED)]},
                              [('first', first), (None, WANTED)])
        self.assertEqual(got, [], 'its only named neighbour is another library\'s function')

    def run_tool(self, lib_fn, game_fn, lib_syms=''):
        """a library `first` (at 0) then `wanted` (at 0x20); a game with `first` named and the code of `wanted` unnamed
        after it, and its own `_divls` further on. Returns the names the tool proposes."""
        link = os.path.join(self.tmp, 'tbl', 'link')
        repo = os.path.join(self.tmp, 'repo')
        os.makedirs(link)
        os.makedirs(repo)
        anchor = struct.pack('<16H', *ANCHOR)
        with open(os.path.join(link, 'lib.elf'), 'wb') as fp:
            fp.write(elf(anchor + lib_fn))
        with open(os.path.join(link, 'lib.map'), 'w') as fp:
            fp.write("_first        H'00000000  ENT\n_wanted       H'00000020  ENT\n" + lib_syms)
        exe = os.path.join(self.tmp, 'game.bin')
        with open(exe, 'wb') as fp:
            fp.write((anchor + game_fn).ljust(0x100, b'\0') + struct.pack('<2H', RTS, NOP))
        with open(os.path.join(repo, 'BASE'), 'w') as fp:
            fp.write('%08X\n' % BASE)
        with open(os.path.join(repo, 'functions.txt'), 'w') as fp:
            fp.write('F %08x 32 first\nF %08x %d FUN_%08x\nF %08x 4 _divls\n' % (BASE, BASE + 0x20, len(game_fn), BASE + 0x20, BASE + 0x100))
        with open(os.path.join(repo, 'sdk.txt'), 'w') as fp:
            fp.write('range %08x %08x\n' % (BASE, BASE + 0x100))
        r = subprocess.run([sys.executable, TOOL, repo, exe, os.path.join(self.tmp, 'tbl')], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return [l.split()[:3] for l in r.stdout.splitlines()]

    def test_a_pool_word_the_library_leaves_unresolved_is_not_a_name(self):
        got = self.run_tool(caller(0), caller(BASE + 0x100))
        self.assertEqual(got, [['%08x' % (BASE + 0x20), 'wanted', 'match']],
                         'the 0 the library has for a call out of it is not its first function')

    def test_a_pool_word_the_library_names_still_has_to_agree(self):
        got = self.run_tool(caller(0x40), caller(BASE + 0x100), "_other        H'00000040  DAT\n")
        self.assertEqual(got, [], 'the library calls `other` there and the game calls `_divls`')

    def test_words_no_instruction_reaches_are_not_compared(self):
        got = self.run_tool(skipper(0x11111111, 0x22222222, 0x33333333), skipper(0x8C123450, 0x8C123460, 0x8C123470))
        self.assertEqual(got, [['%08x' % (BASE + 0x20), 'wanted', 'match']],
                         'the three longs it branches over are another function\'s pool')

    def test_a_function_that_jumps_through_a_register_is_compared_whole(self):
        got = self.run_tool(skipper(0x11111111, 0x22222222, 0x33333333, jump=0x402B),
                            skipper(0x8C123450, 0x8C123460, 0x8C123470, jump=0x402B))
        self.assertEqual(got, [], 'what follows a `jmp @r0` may be code the walk cannot see')


if __name__ == '__main__':
    unittest.main()
