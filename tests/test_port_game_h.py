#!/usr/bin/env python3
"""The game's addresses the port's runtime needs, read from its code (scripts/tools/10-port/game_h.py) instead of by hand. No
game data, no compiler: a few functions of synthetic SH-4 code, a functions.txt naming them, the template's game.h. Stdlib only.

Each value comes from the instruction that shows it, and the tool prints that instruction's address; one it cannot find stays 0
and is named, never guessed.

    start chain     the start code is the function that calls _INITSCT (an entry may jump through code it copies, so the
                    entry is not followed); its calls from there are _INITSCT, the next (_INITLIBH), the next (main)
    unlisted        a start code functions.txt does not list: the call to _INITSCT found in the executable, the start code
                    beginning where a literal points (the entry's jump) before it
    unnamed         no _INITSCT in functions.txt: the start code, _INITLIBH and main are not guessed
    mirror          an address read in another mirror (0x0C..., 0xAC...) is given in the cached one, 0x8C...
    errno           the address a division helper stores a constant to (the division by 0 path)
    syintinit       the two words syHwInit loads into r4 and r5 for its call to syIntInit
    intevt          the address the word read from INTEVT (0xFF000028) is stored to: a literal address, or one built from
                    immediates (mov #-1, shll16, shll8, add #40), which no search for the literal finds
    default         the constant syIntInit stores into the interrupt table (at VBR + an offset): the library's default
                    handler, also when functions.txt does not list it
    kamui           kmiInterruptHandlerSH by name
    nl              no NAOMI library function: the list pointers are 0; with one, they are left for the hand and named
    write           --write fills port/runtime/game.h, uncomments an optional value it found and removes the #error only
                    when every required value was found
"""
import contextlib
import importlib.util
import io
import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
TOOL = os.path.join(SKILL, 'scripts', 'tools', '10-port', 'game_h.py')
TEMPLATE_GAME_H = os.path.join(SKILL, 'template', 'port', 'runtime', 'game.h')

BASE = 0x8C010000
NOP, RTS = 0x0009, 0x000B
ERRNO, ARG1, ARG2, COPY, DEFAULT = 0x8C020000, 0x8C020004, 0x8C020008, 0x8C02000C, 0x8C010A00


def movl_pc(pc, lit, n):
    """mov.l @(disp,pc),Rn loading the word at lit"""
    disp = (lit - ((pc & ~3) + 4)) // 4
    assert 0 <= disp < 256 and lit % 4 == 0
    return 0xD000 | n << 8 | disp


def bsr(pc, target):
    return 0xB000 | ((target - (pc + 4)) // 2 & 0xFFF)


jsr = lambda n: 0x400B | n << 8
jmp = lambda n: 0x402B | n << 8
store = lambda m, n: 0x2002 | n << 8 | m << 4          # mov.l Rm,@Rn
load = lambda m, n: 0x6002 | n << 8 | m << 4           # mov.l @Rm,Rn
mov_imm = lambda i, n: 0xE000 | n << 8 | (i & 0xFF)
add_imm = lambda i, n: 0x7000 | n << 8 | (i & 0xFF)
shll16 = lambda n: 0x4028 | n << 8
shll8 = lambda n: 0x4018 | n << 8
stc_vbr = lambda n: 0x0022 | n << 8


class Image:
    def __init__(self):
        self.mem, self.fns = {}, []

    def words(self, addr, *ws):
        for i, w in enumerate(ws):
            self.mem[addr + 2 * i] = w

    def long(self, addr, v):
        self.words(addr, v & 0xFFFF, v >> 16)

    def fn(self, name, addr, size):
        self.fns.append((addr, size, name))

    def write(self, root):
        end = max(self.mem) + 2
        raw = bytearray(end - BASE)
        for a, w in self.mem.items():
            struct.pack_into('<H', raw, a - BASE, w)
        with open(os.path.join(root, '1ST_READ.BIN'), 'wb') as f:
            f.write(raw)
        with open(os.path.join(root, 'BASE'), 'w') as f:
            f.write('%08X\n' % BASE)
        with open(os.path.join(root, 'functions.txt'), 'w') as f:
            f.writelines('F %08x %d %s\n' % fn for fn in sorted(self.fns))


def game(initsct='_INITSCT', intevt='literal', nl=False, errno=ERRNO, start_listed=True):
    """the synthetic game: entry, start code, division helper, syIntInit, syHwInit, the INTEVT copy, Kamui's handler"""
    g = Image()
    g.words(0x8C010000, movl_pc(0x8C010000, 0x8C010008, 0), jmp(0), NOP, NOP)
    g.long(0x8C010008, 0x8C010100)
    g.fn('FUN_8c010000', 0x8C010000, 12)
    s = 0x8C010100
    g.words(s, bsr(s, 0x8C010200), NOP, bsr(s + 4, 0x8C010240), NOP, movl_pc(s + 8, s + 0x14, 2), jsr(2), NOP, RTS, NOP, NOP)
    g.long(s + 0x14, 0x8C010280)
    if start_listed:
        g.fn('FUN_8c010100', s, 0x18)
    for a, name in ((0x8C010200, initsct), (0x8C010240, 'FUN_8c010240'), (0x8C010280, 'mainInit')):
        g.words(a, RTS, NOP)
        g.fn(name, a, 4)
    d = 0x8C010300
    g.words(d, movl_pc(d, d + 0xC, 1), movl_pc(d + 2, d + 0x10, 2), store(2, 1), RTS, NOP, NOP)
    g.long(d + 0xC, errno)
    g.long(d + 0x10, 0x44E)
    g.fn('_divls', d, 0x14)
    i = 0x8C010400                                     # syIntInit: the table at VBR + 0x200, every slot the default handler
    g.words(i, stc_vbr(3), add_imm(64, 3), movl_pc(i + 4, i + 0x10, 7), store(7, 3), RTS, NOP, NOP, NOP)
    g.long(i + 0x10, DEFAULT)
    g.fn('syIntInit', i, 0x14)
    h = 0x8C010500
    g.words(h, movl_pc(h, h + 0x10, 2), movl_pc(h + 2, h + 0x14, 1), movl_pc(h + 4, h + 0x18, 3), load(2, 5), jsr(1), load(3, 4),
            RTS, NOP)
    g.long(h + 0x10, ARG2)
    g.long(h + 0x14, 0x8C010400)
    g.long(h + 0x18, ARG1)
    g.fn('syHwInit', h, 0x1C)
    e = 0x8C010600
    if intevt == 'literal':
        g.words(e, movl_pc(e, e + 0xC, 1), load(1, 1), movl_pc(e + 4, e + 0x10, 0), store(1, 0), RTS, NOP)
        g.long(e + 0xC, 0xFF000028)
        g.long(e + 0x10, COPY)
        g.fn('FUN_8c010600', e, 0x14)
    else:
        g.words(e, mov_imm(-1, 1), shll16(1), shll8(1), add_imm(40, 1), load(1, 1), movl_pc(e + 10, e + 0x10, 0), store(1, 0), RTS,
                NOP, NOP)
        g.long(e + 0x10, COPY)
        g.fn('FUN_8c010600', e, 0x14)
    g.words(0x8C010700, RTS, NOP)
    g.fn('kmiInterruptHandlerSH', 0x8C010700, 4)
    g.words(DEFAULT, RTS, NOP)                         # the default handler: code, not in functions.txt
    if nl:
        g.words(0x8C010800, RTS, NOP)
        g.fn('nlInitLibrary', 0x8C010800, 4)
    return g


class Repo(unittest.TestCase):
    """a temp repo with the template's game.h, and the tool loaded from the skill"""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix='game_h')
        self.addCleanup(shutil.rmtree, self.root, True)
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        os.makedirs(os.path.join(self.root, 'port', 'runtime'))
        shutil.copy(TEMPLATE_GAME_H, os.path.join(self.root, 'port', 'runtime', 'game.h'))
        spec = importlib.util.spec_from_file_location('game_h_under_test', TOOL)
        self.tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.tool)


class GameH(Repo):
    def found(self, **kw):
        game(**kw).write(self.root)
        os.chdir(self.root)
        return self.tool.find('.')

    def value(self, got, name):
        return got[name][0]

    def test_start_chain(self):
        got = self.found()
        self.assertEqual(self.value(got, 'GAME_START'), 0x8C010100, 'the start code: the function that calls _INITSCT, not the entry')
        self.assertEqual(self.value(got, 'GAME_INITSCT'), 0x8C010200, '_INITSCT: the start code\'s call by that name')
        self.assertEqual(self.value(got, 'GAME_INITLIBH'), 0x8C010240, '_INITLIBH: the call after _INITSCT')
        self.assertEqual(self.value(got, 'GAME_MAIN'), 0x8C010280, 'main: the call after that, through a literal')

    def test_start_code_not_in_functions_txt(self):
        got = self.found(start_listed=False)
        self.assertEqual(self.value(got, 'GAME_START'), 0x8C010100, 'the start code, where the entry\'s literal points before the call')
        self.assertEqual(self.value(got, 'GAME_INITLIBH'), 0x8C010240, '_INITLIBH: still the call after _INITSCT')
        self.assertEqual(self.value(got, 'GAME_MAIN'), 0x8C010280, 'main: still the call after that')

    def test_start_chain_without_initsct_is_not_guessed(self):
        got = self.found(initsct='FUN_8c010200')
        for name in ('GAME_START', 'GAME_INITSCT', 'GAME_INITLIBH', 'GAME_MAIN'):
            self.assertIsNone(self.value(got, name), '%s: no _INITSCT in functions.txt, nothing to count the calls from' % name)
            self.assertIn('_INITSCT', got[name][1], '%s: the note says why' % name)

    def test_errno(self):
        self.assertEqual(self.value(self.found(), 'GAME_ERRNO'), ERRNO, 'the address the division helper stores a constant to')

    def test_address_in_another_mirror_is_given_cached(self):
        self.assertEqual(self.value(self.found(errno=0x0C020000), 'GAME_ERRNO'), ERRNO, 'read as 0x0C020000, given as 0x8C020000')

    def test_syintinit_args(self):
        got = self.found()
        self.assertEqual(self.value(got, 'GAME_SYINTINIT_ARG1'), ARG1, 'the word syHwInit loads into r4 (in the call\'s delay slot)')
        self.assertEqual(self.value(got, 'GAME_SYINTINIT_ARG2'), ARG2, 'the word syHwInit loads into r5')

    def test_intevt_copy_by_literal(self):
        self.assertEqual(self.value(self.found(), 'GAME_INTEVT_COPY'), COPY, 'INTEVT read through a literal, stored to a literal address')

    def test_intevt_copy_built_from_immediates(self):
        self.assertEqual(self.value(self.found(intevt='immediates'), 'GAME_INTEVT_COPY'), COPY,
                         'INTEVT\'s address built from mov #-1, shll16, shll8, add #40: no literal 0xFF000028 to search for')

    def test_default_handler_not_in_functions_txt(self):
        self.assertEqual(self.value(self.found(), 'GAME_DEFAULT_HANDLER'), DEFAULT,
                         'the constant syIntInit stores at VBR + an offset, a function functions.txt does not list')

    def test_kamui_handler(self):
        self.assertEqual(self.value(self.found(), 'GAME_KAMUI_HANDLER'), 0x8C010700, 'kmiInterruptHandlerSH by name')

    def test_no_naomi_library_no_list_pointers(self):
        self.assertEqual(self.value(self.found(), 'GAME_NL_LIST_PTRS'), 0, 'no nl function: the game has no NAOMI list pointers')

    def test_naomi_library_list_pointers_left_for_the_hand(self):
        got = self.found(nl=True)
        self.assertIsNone(self.value(got, 'GAME_NL_LIST_PTRS'), 'a NAOMI library game: the list pointers are not guessed')
        self.assertIn('NAOMI', got['GAME_NL_LIST_PTRS'][1], 'the note says why')

    def test_each_value_names_where_it_came_from(self):
        got = self.found()
        self.assertIn('8c010304', got['GAME_ERRNO'][1].lower(), 'the errno note names the store\'s address')
        self.assertIn('8c010606', got['GAME_INTEVT_COPY'][1].lower(), 'the INTEVT note names the store\'s address')

    def write(self, **kw):
        game(**kw).write(self.root)
        os.chdir(self.root)
        with contextlib.redirect_stdout(io.StringIO()):
            code = self.tool.main(['--write'])
        return code, open(os.path.join('port', 'runtime', 'game.h')).read()

    def test_write_fills_game_h(self):
        code, text = self.write()
        self.assertEqual(code, 0, 'every required value found')
        self.assertNotRegex(text, r'\n#error ', 'the #error line goes once every required value is in')
        self.assertRegex(text, r'\n#define GAME_INTEVT_COPY\s+0x8C02000Cu', 'a required value is written in place')
        self.assertRegex(text, r'\n#define GAME_DEFAULT_HANDLER\s+0x8C010A00u', 'an optional value found is uncommented')
        self.assertRegex(text, r'\n#define GAME_KAMUI_HANDLER\s+0x8C010700u', 'and so is Kamui\'s handler')
        self.assertRegex(text, r'/\* #define GAME_SUB_MODE', 'an optional value it does not look for stays commented out')

    def test_write_keeps_the_error_when_a_value_is_missing(self):
        code, text = self.write(initsct='FUN_8c010200')
        self.assertEqual(code, 1, 'a required value not found')
        self.assertRegex(text, r'\n#error ', 'the #error line stays: game.h is not finished')
        self.assertRegex(text, r'\n#define GAME_ERRNO\s+0x8C020000u', 'the values it found are still written')


class Boot(Repo):
    """GAME_BOOT: the disc file the runner loads as the game's executable. The disc's boot file unless the agent gives another
    (--boot): a disc whose boot file is a loader of the real executable"""

    def run_tool(self, *args):
        game().write(self.root)
        os.chdir(self.root)
        with contextlib.redirect_stdout(io.StringIO()):
            self.tool.main(['--write'] + list(args))
        return open(os.path.join('port', 'runtime', 'game.h')).read()

    def test_template_names_the_boot_file(self):
        self.assertRegex(open(TEMPLATE_GAME_H).read(), r'\n#define GAME_BOOT\s+"1ST_READ\.BIN"',
                         'the template\'s default: the disc\'s boot file')

    def test_boot_given_is_written(self):
        text = self.run_tool('--boot', 'GAME_PAL.BIN')
        self.assertRegex(text, r'\n#define GAME_BOOT\s+"GAME_PAL\.BIN"', '--boot names the file the runner loads')
        self.assertEqual(text.count('GAME_BOOT'), 1, 'written in place, not added twice')

    def test_boot_not_given_keeps_the_one_in_game_h(self):
        self.run_tool('--boot', 'GAME_PAL.BIN')
        text = self.run_tool()
        self.assertRegex(text, r'\n#define GAME_BOOT\s+"GAME_PAL\.BIN"', 'a run without --boot leaves the name chosen before')

    def test_boot_added_to_a_game_h_without_it(self):
        path = os.path.join(self.root, 'port', 'runtime', 'game.h')
        text = open(path).read()
        with open(path, 'w') as f:
            f.write('\n'.join(l for l in text.split('\n') if 'GAME_BOOT' not in l))
        text = self.run_tool('--boot', 'GAME_PAL.BIN')
        self.assertRegex(text, r'\n#define GAME_BOOT\s+"GAME_PAL\.BIN"[^\n]*\n(.*\n)*#endif', 'added before the closing #endif')


if __name__ == '__main__':
    unittest.main()
