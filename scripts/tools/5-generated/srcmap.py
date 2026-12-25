#!/usr/bin/env python3
"""srcmap.py: the original source files of the executable, from the code alone. Stdlib only.

    python3 tools/5-generated/srcmap.py [--out state/srcmap.tsv]

A source file is a contiguous run of functions in the link order. Two functions belong to the same file when one reads a
literal-pool word placed inside the other (SHC shares one pool among the functions of a file), calls it with `bsr` (a
`bsr` only reaches its own file) or branches into it (`bra`/`bt`/`bf`); every function between them is then in that file
too. The runs this evidence ties together are the cells. A cell that starts at an address that is 2 mod 4 is joined to the
one before it: a file starts 4-aligned. Cells are the finest split the evidence allows: two cells next to each other may
still be one file (two functions of one file need not share anything), so a cell is a lower bound on a file, not a file.
Only a word a function's code reaches is read as an instruction: a pool word that looks like a `bsr` ties nothing.

Writes one line per cell: `<start> <end> <functions> <first function> <last function>` (end exclusive).
"""
import os as _tp_os, sys as _tp_sys  # noqa: E401  every tools folder on the import path (tools/toolpath.py)
_tp_sys.path.insert(0, _tp_os.path.normpath(_tp_os.path.join(_tp_os.path.dirname(_tp_os.path.abspath(__file__)), '..')))
import toolpath  # noqa: E402,F401
import bisect
import os
import re
import struct
import sys

import shdis

PAT = re.compile(r'^([0-9a-f]{8}) [0-9a-f]{4}\s+(mov\.[lw]\s+@\(0x([0-9a-f]+),pc\)|mova\s+@\(0x([0-9a-f]+),pc\)|'
                 r'(?:bsr|bra|bt|bf|bt/s|bf/s)\s+0x([0-9a-f]+))', re.M)


def code_text(exe, base, funcs):
    """The disassembly build_cells reads, one line for each word the code of a function reaches (shdis.reachable): pools, tables
    and padding are left out, so nothing in them is taken for a call, a branch or a load. exe: the executable's bytes, loaded
    at base; funcs: [(address, size, name)], in either mirror of the base."""
    out = []
    for a, size, _ in funcs:
        here = (base & 0x1FFFFFFF) | (a & 0xE0000000)          # the base in the mirror this function is listed in
        if a < here or a + size - here > len(exe):
            continue
        for pc in sorted(shdis.reachable(exe, here, a, a + size)):
            w = struct.unpack_from('<H', exe, pc - here)[0]
            text, _, _, target = shdis.decode(w, pc)
            if target is not None and not text.startswith('mova'):
                text += ' 0x%08x' % target
            out.append('%08x %04x  %s' % (pc, w, text))
    return '\n'.join(out)


def build_cells(funcs, dis):
    """The cells of funcs, [(address, size, name)] sorted, from the disassembly text dis of their span: ([(first, last)] as indexes, links used)."""
    starts = [f[0] for f in funcs]

    def owner(a):
        i = bisect.bisect_right(starts, a) - 1
        if i >= 0 and a < funcs[i][0] + funcs[i][1]:
            return i
        return None

    reach = list(range(len(funcs)))     # reach[i]: the highest index tied to i by evidence; ties are runs, so a sweep suffices
    links = 0
    for m in PAT.finditer(dis):
        pc = int(m.group(1), 16)
        tgt = int(m.group(3) or m.group(4) or m.group(5), 16)
        a, b = owner(pc), owner(tgt)
        if a is None or b is None or a == b:
            continue
        i, j = min(a, b), max(a, b)
        if reach[i] < j:
            reach[i] = j
        links += 1
    cells = []
    i = 0
    n = len(funcs)
    while i < n:
        j, far = i, reach[i]
        while j < far:
            j += 1
            far = max(far, reach[j])
        cells.append([i, j])
        i = j + 1
    merged = []
    for c in cells:
        if merged and funcs[c[0]][0] % 4 == 2:
            merged[-1][1] = c[1]
        else:
            merged.append(c)
    return [tuple(c) for c in merged], links


def write_cells(funcs, merged, out):
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    with open(out, 'w') as fh:
        fh.write('# start\tend\tfunctions\tfirst\tlast\n')
        for i, j in merged:
            fh.write('%08x\t%08x\t%d\t%s\t%s\n' % (funcs[i][0], funcs[j][0] + funcs[j][1], j - i + 1, funcs[i][2], funcs[j][2]))


def main(argv):
    out = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join('state', 'srcmap.tsv')
    funcs = []
    for line in open('functions.txt'):
        p = line.split()
        if len(p) >= 4 and p[0] == 'F' and int(p[2]) > 0:
            funcs.append((int(p[1], 16), int(p[2]), p[3]))
    funcs.sort()
    with open('1ST_READ.BIN', 'rb') as fh:
        exe = fh.read()
    with open('BASE') as fh:
        base = int(fh.read().strip(), 16)
    merged, links = build_cells(funcs, code_text(exe, base, funcs))
    write_cells(funcs, merged, out)
    print('%d functions, %d crossing links, %d cells -> %s' % (len(funcs), links, len(merged), out))


if __name__ == '__main__':
    main(sys.argv)
