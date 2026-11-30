#!/usr/bin/env python3
"""Which words of a function are code: one walk from the entry that reads every form of jump table (scripts/tools/sim/shdis.py
switch_at, reachable), used by the checker's instruction total and by the classifier. No game data, no compiler. Stdlib only.

A function's bytes hold code, literal pools, jump tables and padding. The tools told them apart each in its own way: the checker's
walk followed tables of 16-bit offsets only, the classifier's followed none, and the instruction total took a pool load decoded out
of a constant for a real one. Arms reached only through a table of addresses were no code to them: never counted, never checked for
size. The total also left out a `nop` until a case ran it, so it grew with the cases and the share run was overstated.

    switch_at      the table, its count and its targets, for a table of 16-bit offsets (`mov.w`, `braf`) and one of 32-bit
                   addresses (`mov.l`, `jmp`) loaded into any register; the count from the bounds check before it
    reachable      arms are code, table words are not; a table inside an arm is followed too
    classify       the classifier's walk is the same walk
    total          the instruction total is the walk: constants that decode as a pool load take nothing away, and a `nop` in a
                   delay slot counts whether or not a case ran it
"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
TOOLS = os.path.join(SCRIPTS, 'tools')
BASE = 0x8C010000
NOP, RTS = 0x0009, 0x000B


def image(size, words=None, longs=None, fill=0xFFFF):
    """size bytes of `fill` words, with 16-bit words and 32-bit longs put at their offsets."""
    b = bytearray(struct.pack('<H', fill) * (size // 2))
    for off, w in (words or {}).items():
        struct.pack_into('<H', b, off, w)
    for off, v in (longs or {}).items():
        struct.pack_into('<I', b, off, v)
    return bytes(b)


def bt(at, to):
    return 0x8900 | ((to - at - 4) // 2 & 0xFF)


def bra(at, to):
    return 0xA000 | ((to - at - 4) // 2 & 0xFFF)


def two_bounds_switch():
    """mov #12,r0 / cmp/hi r0,r5 / bt default / mov r5,r2 / mov #3,r0 / cmp/hs r0,r5 / bf default / sub r0,r2 / shll2 r2 /
    mova table,r0 / mov.l @(r0,r2),r0 / jmp @r0 / nop: a table for the values 3 to 12 whose arms are all one return."""
    w = {0x00: 0xE00C, 0x02: 0x3506, 0x04: bt(0x04, 0x4C), 0x06: 0x6253, 0x08: 0xE003, 0x0A: 0x3502, 0x0C: 0x8B1E,
         0x0E: 0x3208, 0x10: 0x4208, 0x12: 0xC702, 0x14: 0x002E, 0x16: 0x402B, 0x18: NOP, 0x44: RTS, 0x46: NOP, 0x4C: RTS, 0x4E: NOP}
    return image(0x50, w, {0x1C + 4 * k: BASE + 0x44 for k in range(10)})


class TestTwoBounds(unittest.TestCase):
    def test_the_count_is_the_values_between_the_bounds(self):
        sys.path.insert(0, os.path.join(TOOLS, 'sim'))
        import shdis
        sw = shdis.switch_at(two_bounds_switch(), BASE, BASE + 0x16, BASE, BASE + 0x50)
        self.assertEqual((sw['count'], len(sw['targets'])), (10, 10))


def offsets_switch():
    """mov #3,r2 / cmp/hs r2,r1 / bt default / add r1,r1 / mova table,r0 / mov.w @(r0,r1),r0 / braf r0 / nop / a table of three
    offsets and a fourth word that would be a valid offset to 0x28 / three arms / the default / a data word at 0x28."""
    w = {0x00: 0xE203, 0x02: 0x3122, 0x04: bt(0x04, 0x24), 0x06: 0x311C, 0x08: 0xC701, 0x0A: 0x001D, 0x0C: 0x0023, 0x0E: NOP,
         0x10: 0x18 - 0x10, 0x12: 0x1C - 0x10, 0x14: 0x20 - 0x10, 0x16: 0x28 - 0x10,
         0x18: RTS, 0x1A: 0xE001, 0x1C: RTS, 0x1E: 0xE002, 0x20: RTS, 0x22: 0xE003, 0x24: RTS, 0x26: NOP}
    return image(0x2C, w)


OFFSETS_CODE = set(range(0x00, 0x10, 2)) | set(range(0x18, 0x28, 2))


def addresses_switch(reg=0, mirror=False):
    """mov #2,r2 / cmp/hi r2,r1 / bt default / shll2 r1 / mova table,r0 / mov.l @(r0,r1),rN / jmp @rN / nop / a table of three
    addresses / three arms / the default. mirror: the table holds the 0C addresses of a game linked at 8C."""
    w = {0x00: 0xE202, 0x02: 0x3126, 0x04: bt(0x04, 0x28), 0x06: 0x4108, 0x08: 0xC701, 0x0A: 0x001E | reg << 8,
         0x0C: 0x402B | reg << 8, 0x0E: NOP,
         0x1C: RTS, 0x1E: 0xE001, 0x20: RTS, 0x22: 0xE002, 0x24: RTS, 0x26: 0xE003, 0x28: RTS, 0x2A: NOP}
    at = (BASE & 0x1FFFFFFF) | 0x0C000000 if mirror else BASE
    return image(0x2C, w, {0x10: at + 0x1C, 0x14: at + 0x20, 0x18: at + 0x24})


ADDRESSES_CODE = set(range(0x00, 0x10, 2)) | set(range(0x1C, 0x2C, 2))


class Base(unittest.TestCase):
    def setUp(self):
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        modules = dict(sys.modules)
        self.addCleanup(self._restore_modules, modules)
        for name in [n for n, m in sys.modules.items() if (getattr(m, '__file__', None) or '').startswith(SCRIPTS)]:
            del sys.modules[name]
        sys.path[:0] = [os.path.join(TOOLS, '5-generated'), os.path.join(TOOLS, 'sim'), os.path.join(TOOLS, 'common'), TOOLS]

    @staticmethod
    def _restore_modules(modules):
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)

    def reach(self, exe):
        import shdis
        return {a - BASE for a in shdis.reachable(exe, BASE, BASE, BASE + len(exe))}


class TestSwitchAt(Base):
    def test_table_of_offsets(self):
        import shdis
        exe = offsets_switch()
        sw = shdis.switch_at(exe, BASE, BASE + 0x0C, BASE, BASE + len(exe))
        self.assertIsNotNone(sw, 'mova / mov.w @(r0,rX),r0 / braf r0 is a jump table')
        self.assertEqual((sw['table'] - BASE, sw['width'], sw['index']), (0x10, 2, 'r1'), 'its table, the size of an entry, the index register')
        self.assertEqual([t - BASE for t in sw['targets']], [0x18, 0x1C, 0x20],
                         'three targets, the count of the bounds check (mov #3 / cmp/hs): the fourth word is not an entry')

    def test_table_of_addresses(self):
        import shdis
        exe = addresses_switch()
        sw = shdis.switch_at(exe, BASE, BASE + 0x0C, BASE, BASE + len(exe))
        self.assertIsNotNone(sw, 'mova / mov.l @(r0,rX),r0 / jmp @r0 is a jump table')
        self.assertEqual((sw['table'] - BASE, sw['width'], sw['index']), (0x10, 4, 'r1'))
        self.assertEqual([t - BASE for t in sw['targets']], [0x1C, 0x20, 0x24], 'three targets: mov #2 / cmp/hi lets 0, 1 and 2 through')

    def test_address_loaded_into_another_register(self):
        import shdis
        exe = addresses_switch(reg=3)
        sw = shdis.switch_at(exe, BASE, BASE + 0x0C, BASE, BASE + len(exe))
        self.assertIsNotNone(sw, 'mov.l @(r0,rX),r3 / jmp @r3 is the same jump table')
        self.assertEqual([t - BASE for t in sw['targets']], [0x1C, 0x20, 0x24])

    def test_addresses_in_the_other_mirror(self):
        import shdis
        exe = addresses_switch(mirror=True)
        sw = shdis.switch_at(exe, BASE, BASE + 0x0C, BASE, BASE + len(exe))
        self.assertIsNotNone(sw, 'a table of 0C addresses in a game linked at 8C names the same code')
        self.assertEqual([t - BASE for t in sw['targets']], [0x1C, 0x20, 0x24], 'the targets as addresses of this function')

    def test_no_bounds_check_stops_at_the_first_arm(self):
        import shdis
        w = {0x00: 0xC701, 0x02: 0x001D, 0x04: 0x0023, 0x06: NOP,      # mova 0x08 / mov.w / braf / nop; the base is 0x08
             0x08: 0x0C - 0x08, 0x0A: 0x10 - 0x08, 0x0C: RTS, 0x0E: NOP, 0x10: RTS, 0x12: NOP}
        exe = image(0x14, w)
        sw = shdis.switch_at(exe, BASE, BASE + 0x04, BASE, BASE + len(exe))
        self.assertEqual([t - BASE for t in sw['targets']], [0x0C, 0x10],
                         'with no count, the table ends where its first arm begins: the rts at 0x0C is no entry')

    def test_plain_jump_is_no_table(self):
        import shdis
        exe = image(8, {0x00: 0xD001, 0x02: 0x402B, 0x04: NOP})      # mov.l @(pool),r0 / jmp @r0 / nop
        self.assertIsNone(shdis.switch_at(exe, BASE, BASE + 0x02, BASE, BASE + len(exe)), 'a jump through a pool constant is no table')


class TestReachable(Base):
    def test_arms_of_an_offset_table_are_code(self):
        self.assertEqual(self.reach(offsets_switch()), OFFSETS_CODE, 'the code and the arms; not the table, not the data word past the count')

    def test_arms_of_an_address_table_are_code(self):
        self.assertEqual(self.reach(addresses_switch()), ADDRESSES_CODE, 'the code and the arms; not the table')

    def test_arms_through_another_register_are_code(self):
        self.assertEqual(self.reach(addresses_switch(reg=3)), ADDRESSES_CODE)

    def test_table_inside_an_arm_is_followed(self):
        # an address table of one arm at 0x10, whose arm (0x14) is an offset table of two arms (0x20, 0x24)
        w = {0x00: 0xC703, 0x02: 0x001E, 0x04: 0x402B, 0x06: NOP,                       # mova 0x10 / mov.l @(r0,r1),r0 / jmp @r0 / nop
             0x14: 0xC701, 0x16: 0x001D, 0x18: 0x0023, 0x1A: NOP,                       # mova 0x1C / mov.w @(r0,r1),r0 / braf r0 / nop
             0x1C: 0x20 - 0x1C, 0x1E: 0x24 - 0x1C, 0x20: RTS, 0x22: NOP, 0x24: RTS, 0x26: NOP}
        exe = image(0x28, w, {0x10: BASE + 0x14})
        self.assertEqual(self.reach(exe), set(range(0x00, 0x08, 2)) | set(range(0x14, 0x1C, 2)) | set(range(0x20, 0x28, 2)),
                         'the inner table is read from the arm of the outer one')

    def test_jump_to_own_code_through_the_uncached_mirror_is_followed(self):
        # mov.l @(pool),r0 / jmp @r0 / nop / pad / the pool: this function's 0x10 with the uncached-mirror bits (AC...) / rts / nop
        exe = image(0x14, {0x00: 0xD001, 0x02: 0x402B, 0x04: NOP, 0x10: RTS, 0x12: NOP}, {0x08: (BASE | 0xA0000000) + 0x10})
        self.assertEqual(self.reach(exe), {0x00, 0x02, 0x04, 0x10, 0x12}, 'a jump to the function\'s own code by its other address stays inside it')

    def test_jump_to_own_label_ored_with_the_mirror_bits_is_followed(self):
        # mova label,r0 / mov.l @(pool),r1 / or r1,r0 / jmp @r0 / nop / the pool: A0000000 / label: rts / nop
        exe = image(0x18, {0x00: 0xC704, 0x02: 0xD102, 0x04: 0x201B, 0x06: 0x402B, 0x08: NOP, 0x14: RTS, 0x16: NOP}, {0x0C: 0xA0000000})
        self.assertEqual(self.reach(exe), {0x00, 0x02, 0x04, 0x06, 0x08, 0x14, 0x16},
                         'the rest of the function runs through its uncached address: still this function')

    def test_register_set_again_is_no_longer_the_loaded_address(self):
        # mov.l @(pool),r0 (this function's 0x10) / mov #0,r0 / jmp @r0 / nop: the jump no longer goes to the pool's address
        exe = image(0x14, {0x00: 0xD001, 0x02: 0xE000, 0x04: 0x402B, 0x06: NOP, 0x10: RTS, 0x12: NOP}, {0x08: BASE + 0x10})
        self.assertEqual(self.reach(exe), {0x00, 0x02, 0x04, 0x06}, 'r0 was set again before the jump: 0x10 is not reached through it')


class TestClassify(Base):
    def test_classifier_walk_follows_tables(self):
        import classify
        for name, exe, want in (('offsets', offsets_switch(), OFFSETS_CODE), ('addresses', addresses_switch(reg=3), ADDRESSES_CODE)):
            got = {a - BASE for a in classify.reachable(exe, BASE, BASE, len(exe))}
            self.assertEqual(got, want, 'a table of %s: the classifier sees the arms as code' % name)


class TestTotal(Base):
    def test_code_addresses_are_the_walk(self):
        import equiv
        exe = addresses_switch(reg=3)
        self.assertEqual(equiv.code_addresses(exe, BASE, BASE, len(exe)), sorted(BASE + a for a in ADDRESSES_CODE),
                         'the instructions of a function: what the walk reaches, arms included, in address order')

    def test_constant_that_decodes_as_a_pool_load_takes_no_code_away(self):
        import equiv
        # bra 0x30 / nop / the float 0.01 (words D70A 3C23): D70A decodes as mov.l @(0x30,pc),r7, a "pool" over the code at 0x30
        w = {0x00: bra(0x00, 0x30), 0x02: NOP, 0x04: 0xD70A, 0x06: 0x3C23, 0x30: 0xE001, 0x32: RTS, 0x34: NOP}
        exe = image(0x38, w)
        self.assertEqual([a - BASE for a in equiv.code_addresses(exe, BASE, BASE, len(exe))], [0x00, 0x02, 0x30, 0x32, 0x34],
                         'the code at 0x30 and 0x32 is code: no instruction loads from there, only a constant that decodes as one')

    def test_total_does_not_depend_on_what_ran(self):
        import equiv
        exe = image(8, {0x00: RTS, 0x02: NOP, 0x04: NOP, 0x06: NOP})
        self.assertEqual([a - BASE for a in equiv.instruction_total(exe, BASE, BASE, 8)], [0x00, 0x02],
                         'rts and the nop in its delay slot, whether or not a case ran them; the padding after is not code')

    def test_total_counts_a_body_before_the_entry(self):
        import equiv
        exe = image(0x0C, {0x00: 0xE001, 0x02: RTS, 0x04: NOP, 0x08: bra(0x08, 0x00), 0x0A: NOP})
        got = [a - BASE for a in equiv.instruction_total(exe, BASE, BASE + 8, 4, body_start=BASE)]
        self.assertEqual(got, [0x00, 0x02, 0x04, 0x08, 0x0A], 'the body laid out before the entry, then the entry')


class TestListing(Base):
    """shdis.py --func, the listing the generator and people read: data is what the function's code reads as data."""

    def listing(self, exe, size=None):
        import contextlib
        import io
        import shutil
        import tempfile
        from unittest import mock
        self.addCleanup(os.chdir, os.getcwd())
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        os.chdir(tmp)
        open('1ST_READ.BIN', 'wb').write(exe)
        open('BASE', 'w').write('%08X\n' % BASE)
        open('functions.txt', 'w').write('F %08x %d f\n' % (BASE, size or len(exe)))
        import shdis
        out = io.StringIO()
        with mock.patch.object(sys, 'argv', ['shdis.py', '--func', 'f']), contextlib.redirect_stdout(out):
            shdis.main()
        return {int(l[:8], 16) - BASE: l[9:].split(None, 1)[1].strip() for l in out.getvalue().splitlines()
                if len(l) > 9 and l[8] == ' ' and all(c in '0123456789abcdef' for c in l[:8])}

    def test_constant_that_decodes_as_a_load_names_no_pool_word(self):
        # bra 0x0C / nop / the float 0.01 (D70A 3C23; D70A decodes as a load of the word at 0x30) / mov #1,r0 / rts / nop
        w = {0x00: bra(0x00, 0x0C), 0x02: NOP, 0x04: 0xD70A, 0x06: 0x3C23, 0x0C: 0xE001, 0x0E: RTS, 0x10: NOP, 0x30: 0x1234, 0x32: 0x5678}
        lines = self.listing(image(0x34, w))
        self.assertNotIn('.long', lines[0x30], 'no instruction loads the word at 0x30: it is not listed as a pool word')

    def test_pool_word_of_a_reached_load_is_data(self):
        # mov.l @(0x08,pc),r0 / rts / nop / pad / the pool word
        lines = self.listing(image(0x0C, {0x00: 0xD001, 0x02: RTS, 0x04: NOP}, {0x08: 0x12345678}))
        self.assertTrue(lines[0x08].startswith('.long 0x12345678'), 'the word a reached load names: %r' % lines[0x08])

    def test_offset_table_is_listed_as_words(self):
        lines = self.listing(offsets_switch())
        self.assertEqual([lines[a] for a in (0x10, 0x12, 0x14)], ['.word 8', '.word 12', '.word 16'], 'the three entries, as data')
        self.assertFalse(lines[0x16].startswith('.word'), 'the word past the count is no entry')

    def test_address_table_is_listed_as_longs(self):
        lines = self.listing(addresses_switch(reg=3))
        self.assertEqual([lines.get(a, '')[:5] for a in (0x10, 0x14, 0x18)], ['.long'] * 3, 'the three addresses, as data')


if __name__ == '__main__':
    unittest.main()
