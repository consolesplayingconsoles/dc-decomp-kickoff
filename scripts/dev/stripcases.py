#!/usr/bin/env python3
"""Hand cases for a strip walker: a library drawing routine that walks strips of vertex indexes, whose random draw never finishes.

    stripcases.py shape REPO FUNCTION                       the vertex size and the entry size the original reads
    stripcases.py cases OUT.json --stride B --entry N [--seed S]

A walker reads a6 & 0x3FFF strips from a stream of shorts at r4: per strip a length (its absolute value, at least 3), then for each
vertex an entry of a fixed number of shorts, the first an index into the vertex array at r5 (index * stride). Cases written with
another entry size make it take a data short for the next length; a 0 there sends its count negative and it never finishes.

`shape` runs the original (REPO's tools/sim/sh4sim.py) on one 5-vertex strip written with each entry size from 1 to 8, and prints
the first on which it finishes and reads to the strip's end; the vertex size is the shift applied to an index loaded from the
stream (REPO's tools/sim/shdis.py). `cases` writes 40 cases ({"dev": 20, "holdout": 20}) for the repo's
tools/6-agentic/handcase.py: 1 to 3 strips of 3 to 8 vertices, the lengths' signs mixed, a6 bits 16-17 set in some, bits 14-15
never, the other shorts of an entry small numbers, vertex words floats around 1.0, and each call answered with an aligned pointer
into the output buffer at r7.
"""
import argparse
import json
import os
import random
import re
import struct
import subprocess
import sys

STREAM, VERTS, DST = 0x0C800000, 0x0C900000, 0x0CA00000
NV = 8                       # vertices in the array
PROBE = 5                    # vertices in the strip `shape` runs


def f32(x):
    return struct.unpack('<I', struct.pack('<f', x))[0]


def vertices(stride, rng):
    """NV vertices of stride bytes: floats around 1.0, the first word mostly over it (the code compares it with 1.0: over, a
    strip runs). Past 32 bytes, +32 is 0, 1 or a pointer (0 takes the default colour, else the word at +48)."""
    out = b''
    for _ in range(NV):
        w = [f32(rng.choice((0.5, 0.9, 1.0, 1.5, 2.0, -1.0, 3.25, 0.25))) for _ in range(stride // 4)]
        w[0] = f32(rng.choice((1.5, 2.0, 3.25)) if rng.random() < 0.7 else rng.choice((0.5, 0.9, 1.0)))
        if stride > 32:
            w[8] = rng.choice((0, 0, 1, 0x0C000000))
            w[12] = rng.randrange(1 << 32)
        out += struct.pack('<%dI' % len(w), *w)
    return out


def case(about, words, count, a6_high, stride, rng):
    """One case: the stream of shorts, count strips, the vertex array, an empty output buffer, 16 call answers."""
    stream = struct.pack('<%dh' % len(words), *words) + b'\0' * 64
    return {'about': about,
            'regs': {'r4': '%08X' % STREAM, 'r5': '%08X' % VERTS, 'r6': '%08X' % (count | a6_high << 16), 'r7': '%08X' % DST,
                     'fr4': '%08X' % f32(rng.choice((1.0, 0.5, 2.0)))},
            'poke': {'%08X' % STREAM: stream.hex(), '%08X' % VERTS: vertices(stride, rng).hex(), '%08X' % DST: (b'\0' * 0x1000).hex()},
            'calls': [{'r0': '%08X' % (DST + 0x800 + 0x40 * i)} for i in range(16)]}


def entries(n, entry, rng):
    """n entries of `entry` shorts: an index, then small numbers."""
    out = []
    for _ in range(n):
        out.append(rng.randrange(NV))
        out += [rng.randrange(-200, 200) for _ in range(entry - 1)]
    return out


def make_cases(stride, entry, seed=1):
    rng = random.Random(seed)
    cases = []
    for k in range(40):
        count = rng.choice((1, 1, 2, 2, 3))
        words, lengths = [], []
        for _ in range(count):
            n = rng.choice((3, 4, 5, 6, 8))
            lengths.append(n if rng.random() < 0.6 else -n)
            words.append(lengths[-1])
            words += entries(n, entry, rng)
        high = rng.randrange(4) if rng.random() < 0.3 else 0
        cases.append(case('case %d: %d strips of %s, %d shorts per entry' % (k, count, lengths, entry), words, count, high, stride, rng))
    return {'dev': cases[:20], 'holdout': cases[20:]}


def entry_size(run):
    """The walker's entry size: the first from 1 to 8 for which run(entry) -> (finished, short indexes read) finishes, reads the
    index of each of the PROBE entries (1 + entry * v) and nothing past the strip. A walker that counts by the length finishes on
    any stream and may leave the last entry's trailing shorts unread: what tells its size is where it reads the indexes. None when
    no size does."""
    for entry in range(1, 9):
        done, read = run(entry)
        if done and read and max(read) <= PROBE * entry and all(1 + entry * v in read for v in range(PROBE)):
            return entry
    return None


def stride(text):
    """The vertex size: the shift most often applied to an index loaded from the stream (mov.w, then shll/shll2/shll8 of that
    register within 6 instructions). 32 when none is found."""
    lines = [l.split(None, 2)[2] if len(l.split(None, 2)) > 2 else '' for l in text.splitlines() if re.match(r'[0-9a-f]{6,8} ', l)]
    got = {}
    for i, l in enumerate(lines):
        m = re.match(r'mov\.w @r\d+\+?,(r\d+)', l)
        if not m:
            continue
        rx, sh = m.group(1), 0
        for nxt in lines[i + 1:i + 6]:
            step = {'shll2 ' + rx: 2, 'shll ' + rx: 1, 'shll8 ' + rx: 8}.get(nxt.strip())
            if step:
                sh += step
            elif rx in nxt:
                break
        if sh >= 4:
            got[1 << sh] = got.get(1 << sh, 0) + 1
    return max(got, key=got.get) if got else 32


def shape(repo, fn):
    """(stride, entry) of a walker in repo, its original run in repo's simulator."""
    sys.path[:0] = [os.path.join(repo, 'tools', 'sim'), os.path.join(repo, 'tools')]
    os.chdir(repo)
    import sh4sim
    sizes = {p[3]: int(p[2]) for p in (l.split() for l in open('functions.txt')) if len(p) >= 4 and p[0] == 'F'}
    if fn not in sizes:
        sys.exit('[ERROR] %s is not in functions.txt' % fn)
    a, base = int(fn[4:], 16), open('BASE').read().strip()
    text = subprocess.run([sys.executable, 'tools/sim/shdis.py', '--func', fn], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          universal_newlines=True).stdout
    st = stride(text)

    def run(entry):
        rng = random.Random(entry)
        words = [PROBE] + entries(PROBE, entry, rng)
        c = case('probe', words, 1, 0, st, rng)
        r = sh4sim.run(dict(c, exe='1ST_READ.BIN', base=base, entry='%08X' % a, end='%08X' % (a + sizes[fn]), steps=300000), '.')
        read = [((x & 0x1FFFFFFF) - STREAM) // 2 for x in r.get('reads', []) if STREAM <= (x & 0x1FFFFFFF) < STREAM + 0x1000]
        return not r['error'], read
    return st, entry_size(run)


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    sub = p.add_subparsers(dest='cmd')
    s = sub.add_parser('shape')
    s.add_argument('repo')
    s.add_argument('function')
    c = sub.add_parser('cases')
    c.add_argument('out')
    c.add_argument('--stride', type=int, required=True)
    c.add_argument('--entry', type=int, required=True)
    c.add_argument('--seed', type=int, default=1)
    a = p.parse_args(argv)
    if a.cmd == 'shape':
        st, entry = shape(os.path.abspath(a.repo), a.function)
        if entry is None:
            print('%s stride %d: no entry size from 1 to 8 finishes' % (a.function, st))
            return 1
        print('%s stride %d entry %d' % (a.function, st, entry))
        return 0
    if a.cmd == 'cases':
        with open(a.out, 'w') as fp:
            json.dump(make_cases(a.stride, a.entry, a.seed), fp, indent=1)
        print('wrote %s: 40 cases, %d-byte vertices, %d shorts per entry' % (a.out, a.stride, a.entry))
        return 0
    p.print_help()
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
