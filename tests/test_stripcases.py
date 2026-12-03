#!/usr/bin/env python3
"""Hand cases for a strip walker (scripts/dev/stripcases.py): the stream of strips a library drawing routine walks, written in
the routine's own entry shape, and the shape and vertex size read from the routine. No game data, no compiler: the original's
run is a stand-in in this file, and the code is a few lines of disassembly text.

A walker reads a6 & 0x3FFF strips from a stream of shorts at r4: per strip a length (its absolute value, at least 3), then for
each vertex an entry of a fixed number of shorts whose first is an index into the vertex array at r5. Cases written with
another entry size than the routine's make it read a data short as the next length; a 0 there sends its count negative and it
never finishes.

    cases    every strip is a length then that many entries of the given size; indexes stay inside the vertex array
    entry    the entry size is the smallest from 1 to 8 on which the original finishes a 5-vertex strip and reads to its end
    stride   the vertex size is the shift applied to an index loaded from the stream
"""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'dev'))

import stripcases  # noqa: E402

STREAM = 0x0C800000


def strips(case, entry):
    """The strips of a case's stream: [[index, ...], ...], read back with the entry size."""
    raw = bytes.fromhex(case['poke']['%08X' % STREAM])
    words = struct.unpack('<%dh' % (len(raw) // 2), raw)
    count = int(case['regs']['r6'], 16) & 0x3FFF
    out, k = [], 0
    for _ in range(count):
        n = abs(words[k])
        k += 1
        out.append([words[k + entry * v] for v in range(n)])
        k += entry * n
    return out, words[k:]


class Cases(unittest.TestCase):
    def test_every_strip_reads_back_with_the_entry_size(self):
        for entry in (1, 4, 5, 6):
            got = stripcases.make_cases(32, entry, seed=1)
            for case in got['dev'] + got['holdout']:
                s, rest = strips(case, entry)
                self.assertTrue(s, 'each case has at least one strip')
                self.assertTrue(all(len(x) >= 3 for x in s), 'a strip has at least 3 vertices')
                self.assertTrue(all(v == 0 for v in rest), 'after the last strip the stream is zeros, entry %d' % entry)

    def test_indexes_stay_in_the_vertex_array(self):
        got = stripcases.make_cases(32, 4, seed=2)
        for case in got['dev'] + got['holdout']:
            s, _ = strips(case, 4)
            nv = len(bytes.fromhex(case['poke']['0C900000'])) // 32
            self.assertTrue(all(0 <= v < nv for x in s for v in x), 'every index names a vertex')

    def test_forty_cases_split_dev_and_holdout(self):
        got = stripcases.make_cases(64, 6, seed=3)
        self.assertEqual((len(got['dev']), len(got['holdout'])), (20, 20), '20 development cases and 20 held out')

    def test_a6_bits_14_15_clear(self):
        got = stripcases.make_cases(32, 4, seed=4)
        self.assertTrue(all(not (int(c['regs']['r6'], 16) >> 14) & 3 for c in got['dev'] + got['holdout']),
                        'a6 bits 14-15 are 0: no shorts outside the entry shape')

    def test_same_seed_same_cases(self):
        self.assertEqual(stripcases.make_cases(32, 5, seed=7), stripcases.make_cases(32, 5, seed=7), 'a seed gives the same cases')


class Entry(unittest.TestCase):
    def walker(self, shape):
        """A stand-in original that reads entries of `shape` shorts: it finishes a 5-vertex strip and reads to its end only when
        the stream it is given was written with that size; otherwise it loops."""
        def run(entry):
            if entry != shape:
                return False, list(range(3))
            return True, list(range(1 + 5 * shape))
        return run

    def test_finds_the_walkers_entry_size(self):
        for shape in (1, 4, 5, 6):
            self.assertEqual(stripcases.entry_size(self.walker(shape)), shape, 'a walker of %d shorts per entry' % shape)

    def test_skipped_shorts_still_count(self):
        def run(entry):       # reads the index, skips 2, reads 3: 6 per entry, 21 of the 31 shorts read
            if entry != 6:
                return False, [0]
            return True, [0] + [1 + 6 * v + k for v in range(5) for k in (0, 3, 4, 5)]
        self.assertEqual(stripcases.entry_size(run), 6, 'shorts a walker skips are part of its entry')

    def test_last_entrys_trailing_shorts_unread(self):
        def run(entry):       # reads only each entry's index (3 shorts per entry) and counts by the length: finishes on any stream
            return True, [0] + [1 + 3 * v for v in range(5)]
        self.assertEqual(stripcases.entry_size(run), 3, 'a walker that reads only the indexes, of 3-short entries')

    def test_size_whose_indexes_are_not_read_is_refused(self):
        def run(entry):       # a 6-short walker reading index, then 4 of the rest: on a 5-short stream it reads past no strip end
            return entry == 6 or entry == 5, [0] + [1 + 6 * v + k for v in range(5) for k in (0, 3, 4, 5)]
        self.assertEqual(stripcases.entry_size(run), 6, 'a size whose entry indexes the walker does not read is not its size')

    def test_no_size_finishes(self):
        self.assertIsNone(stripcases.entry_size(lambda entry: (False, [0])), 'no size from 1 to 8 finishes: none is given')


class Stride(unittest.TestCase):
    def test_shift_after_an_index_load(self):
        text = ('8c0000 6241  mov.w @r4+,r2\n8c0002 4208  shll2 r2\n8c0004 4208  shll2 r2\n8c0006 4200  shll r2\n'
                '8c0008 325c  add r5,r2\n')
        self.assertEqual(stripcases.stride(text), 32, 'shll2, shll2, shll: an index times 32')

    def test_default_when_no_index_load(self):
        self.assertEqual(stripcases.stride('8c0000 000b  rts\n'), 32, 'no shifted index load: 32 bytes')


if __name__ == '__main__':
    unittest.main()
