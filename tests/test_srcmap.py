#!/usr/bin/env python3
"""srcmap.py (scripts/tools/5-generated/srcmap.py): the original source files of an executable, found from its code alone. No game data. Stdlib only.

A source file is a run of functions in link order. Two functions are of one file when one reads a literal-pool word placed inside the other
(`mov.l @(addr,pc)`, `mova`), calls it with `bsr`, or branches into it; every function between them is of that file too. A cell that starts at an
address that is 2 mod 4 joins the one before it (a file starts 4-aligned).

    check.py      pool       a literal read inside the next function:                  one cell of the two
                  chain      a bsr two functions on:                                    the one between is in the cell
                  alone      a branch inside its own function:                          no tie
                  aligned    a cell starting at 2 mod 4:                                joined to the one before
                  rows       the file srcmap writes:                                    start end count first last, end exclusive
                  code       the text the cells are built from, read from the bytes:    only words a function's code reaches
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '5-generated'))
import srcmap  # noqa: E402

FUNCS = [(0x1000, 0x20, 'A'), (0x1020, 0x20, 'B'), (0x1040, 0x20, 'C'), (0x1060, 0x22, 'D'), (0x1082, 0x20, 'E')]


def ins(pc, text):
    return '%08x 0000  %s' % (pc, text)


class TestSrcmap(unittest.TestCase):
    def names(self, dis, funcs=FUNCS):
        cells, links = srcmap.build_cells(funcs, '\n'.join(dis))
        return [(funcs[i][2], funcs[j][2]) for i, j in cells], links

    def test_pool(self):
        got, links = self.names([ins(0x1004, 'mov.l   @(0x00001030,pc),r1')])
        self.assertEqual(got[0], ('A', 'B'))
        self.assertEqual(links, 1)

    def test_chain(self):
        got, _ = self.names([ins(0x1000, 'bsr     0x00001040'), ins(0x1002, 'mova    @(0x00001050,pc),r0')])
        self.assertEqual(got[0], ('A', 'C'))                      # B is between

    def test_alone(self):
        got, links = self.names([ins(0x1004, 'bra     0x00001010')])
        self.assertEqual(links, 0)
        self.assertEqual(got[0], ('A', 'A'))

    def test_aligned(self):
        got, _ = self.names([])
        self.assertEqual(got, [('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'E')])

    def test_rows(self):
        d = tempfile.mkdtemp()
        old = os.getcwd()
        self.addCleanup(os.chdir, old)
        os.chdir(d)
        with open('functions.txt', 'w') as fh:
            fh.write(''.join('F %x %d %s\n' % (a, n, name) for a, n, name in FUNCS))
        srcmap.write_cells(FUNCS, [(0, 1), (2, 4)], os.path.join(d, 'out', 'cells.tsv'))
        with open(os.path.join(d, 'out', 'cells.tsv')) as fh:
            rows = [l.split('\t') for l in fh.read().splitlines() if not l.startswith('#')]
        self.assertEqual(rows, [['00001000', '00001040', '2', 'A', 'B'], ['00001040', '000010a2', '3', 'C', 'E']])



class TestCodeOnly(unittest.TestCase):
    """Only an instruction ties two functions: a word of a function's pool is data, whatever instruction it looks like."""
    BASE = 0x8C010000

    def names(self, sizes, words):
        import struct
        funcs, at = [], self.BASE
        for name, size in zip('ABC', sizes):
            funcs.append((at, size, name))
            at += size
        exe = struct.pack('<%dH' % len(words), *words)
        cells, links = srcmap.build_cells(funcs, srcmap.code_text(exe, self.BASE, funcs))
        return [(funcs[i][2], funcs[j][2]) for i, j in cells], links

    def test_pool_word_that_looks_like_a_bsr(self):
        # A: rts, nop, then its pool: a word that decodes as `bsr C`. B and C: rts, nop.
        got, links = self.names((8, 4, 4), [0x000B, 0x0009, 0xB002, 0x0009, 0x000B, 0x0009, 0x000B, 0x0009])
        self.assertEqual(links, 0, 'a pool word is not a call')
        self.assertEqual(got, [('A', 'A'), ('B', 'B'), ('C', 'C')], 'nothing ties the three')

    def test_pool_word_that_looks_like_a_load(self):
        # A: rts, nop, then a word that decodes as `mov.l @(B,pc),r1`.
        got, links = self.names((8, 4, 4), [0x000B, 0x0009, 0xD100, 0x0009, 0x000B, 0x0009, 0x000B, 0x0009])
        self.assertEqual((links, got[0]), (0, ('A', 'A')), 'a pool word is not a load')

    def test_real_bsr(self):
        # A: bsr C, nop, rts, nop.
        got, links = self.names((8, 4, 4), [0xB004, 0x0009, 0x000B, 0x0009, 0x000B, 0x0009, 0x000B, 0x0009])
        self.assertEqual((links, got), (1, [('A', 'C')]), 'an instruction that calls C ties A to C, and B between them')

    def test_real_load(self):
        # A: mov.l @(B,pc),r1, rts, nop, nop: it reads a long placed inside B.
        got, links = self.names((8, 4, 4), [0xD101, 0x000B, 0x0009, 0x0009, 0x000B, 0x0009, 0x000B, 0x0009])
        self.assertEqual((links, got[0]), (1, ('A', 'B')), 'an instruction that reads a word inside B ties A to B')

    def test_other_mirror(self):
        import struct
        funcs = [(0x0C010000, 8, 'A'), (0x0C010008, 4, 'B'), (0x0C01000C, 4, 'C')]
        exe = struct.pack('<8H', 0xB004, 0x0009, 0x000B, 0x0009, 0x000B, 0x0009, 0x000B, 0x0009)
        cells, links = srcmap.build_cells(funcs, srcmap.code_text(exe, self.BASE, funcs))
        self.assertEqual((links, cells), (1, [(0, 2)]), 'functions listed in the other mirror of the base are read the same')


if __name__ == '__main__':
    unittest.main()
