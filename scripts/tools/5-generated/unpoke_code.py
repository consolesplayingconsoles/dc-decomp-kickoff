#!/usr/bin/env python3
"""Take the code out of what a test case may change. Run in the repo.

    python3 tools/5-generated/unpoke_code.py                            report
    python3 tools/5-generated/unpoke_code.py --apply                    rewrite tests/*/*.json
    python3 tools/5-generated/unpoke_code.py --apply tests/a/F.json ... only those case files
    python3 tools/5-generated/unpoke_code.py --same-fault tests/a/F.json ...   mark every case of those files same_fault
    python3 tools/5-generated/unpoke_code.py --drop-faulting tests/a/F.json ...  take out the cases the original faults on

The cases give some memory words made-up values, and a read of the original's own literal pools was one of those places: the
original then compared against, or computed with, a value the console never holds. On the console the code is read-only, and a
build from the C reads none of it (tools/6-agentic/poolconst.py turns those reads into constants), so a case that changes a pool word
tests something that cannot happen. This removes every poke into the code (strip: every function functions.txt lists, with
its pool, and layout.txt's `code` region when there is one), from the "poke" entries of the cases, and gives every poked image
word that holds a code address (a jump table's entry) the image's value back (code_pointers). Functions are checked again
afterwards; one that only passed because of a made-up pool value fails then, which is the point. Name the files to limit the
changes, and the re-checks, to their functions.
"""
import os as _tp_os, sys as _tp_sys  # noqa: E401  every tools folder on the import path (tools/toolpath.py)
_tp_sys.path.insert(0, _tp_os.path.normpath(_tp_os.path.join(_tp_os.path.dirname(_tp_os.path.abspath(__file__)), '..')))
import toolpath  # noqa: E402,F401
import glob
import json
import os
import sys

import layout  # noqa: E402

_AREA = {}


def code_area():
    """The code a case may not change, as (starts, ends): sorted, merged spans of physical addresses (0C...). Every function
    functions.txt lists, with its pool, and layout.txt's `code` region when the repo has one. Read again when
    either file changes."""
    import bisect  # noqa: F401
    key = tuple((f, os.stat(f).st_mtime_ns, os.stat(f).st_size) if os.path.exists(f) else (f,)
                for f in ('functions.txt', layout.PATH))
    if _AREA.get('key') != key:
        spans = []
        if os.path.exists('functions.txt'):
            with open('functions.txt', errors='replace') as fp:
                for line in fp:
                    p = line.split()
                    if len(p) >= 3 and p[0] == 'F':
                        try:
                            a = (int(p[1], 16) & 0x1FFFFFFF)
                            spans.append((a, a + int(p[2])))
                        except ValueError:
                            pass
        region = layout.region('code')
        if region and region[1]:
            spans.append((region[0] & 0x1FFFFFFF, region[1] & 0x1FFFFFFF))
        merged = []
        for a, b in sorted(spans):
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            elif b > a:
                merged.append([a, b])
        _AREA.update(key=key, area=([a for a, _ in merged], [b for _, b in merged]))
    return _AREA['area']


def _overlaps(a, n, area):
    """The parts of [a, a+n) (physical) that are code: [(start, end)], in order."""
    import bisect
    starts, ends = area
    out = []
    i = max(bisect.bisect_right(starts, a) - 1, 0)
    while i < len(starts) and starts[i] < a + n:
        lo, hi = max(starts[i], a), min(ends[i], a + n)
        if lo < hi:
            out.append((lo, hi))
        i += 1
    return out


def in_code(address, size=1):
    """Whether any byte of the span is code, in any mirror of the address."""
    return bool(_overlaps(address & 0x1FFFFFFF, size, code_area()))


def strip(poke):
    """The pokes with every byte that lies in the code taken out: a block that runs into a function keeps the part before it
    and the part after it, each under its own address. The code is read-only on the console, so a case that changes a word of
    it (a literal pool the original reads a constant from) tests something that cannot happen. A dict with nothing in the
    code comes back equal."""
    area = code_area()
    out = {}
    for k, h in poke.items():
        a = int(k, 16)
        n = len(h) // 2
        cut = _overlaps(a & 0x1FFFFFFF, n, area)
        if not cut:
            out[k] = h
            continue
        phys, at = a & 0x1FFFFFFF, a & 0x1FFFFFFF
        for lo, hi in cut + [(phys + n, phys + n)]:
            if at < lo:
                out[('%08x' if k != k.upper() else '%08X') % (a + (at - phys))] = h[2 * (at - phys):2 * (lo - phys)]
            at = hi
    return out


def code_pointers(poke, image, base, spans):
    """The pokes with every whole word that lies in the image and holds a code address there (a function's start or any
    address inside it, in any mirror) set back to the image's value. A jump table's entries are such words: a case that
    draws them makes the original jump to garbage and fault (Zombie Revenge FUN_0c0b4f84, its table at 0C203FBC filled by the
    case drawing's "table indexed by a loaded value"), which tests nothing the console can do. Data words are left as drawn.
    spans: [(start, size)] of the listed functions."""
    import bisect
    import struct
    starts = sorted(spans)
    keys = [s for s, _ in starts]

    def is_code(v):
        if (v & 0x1FFFFFFF) >> 24 != 0x0C:           # main RAM through any mirror (0C, 8C, AC) or nothing
            return False
        a = (v & 0x1FFFFFFF) | 0x0C000000
        i = bisect.bisect_right(keys, a) - 1
        return i >= 0 and a < starts[i][0] + starts[i][1]
    out = {}
    for k, h in poke.items():
        a = (int(k, 16) & 0x1FFFFFFF) | 0x0C000000
        b = bytearray.fromhex(h)
        for w in range((a + 3) & ~3, a + len(b) - 3, 4):
            o = w - base
            if 0 <= o <= len(image) - 4 and is_code(struct.unpack_from('<I', image, o)[0]):
                b[w - a:w - a + 4] = image[o:o + 4]
        out[k] = b.hex()
    return out


def mark_same_fault(path):
    """Every case of one case file marked same_fault: where the original faults, the C passes only by faulting the same way
    (equiv.py), and every other case is compared as before. For a function whose drawn state indexes past the end of its
    jump table (Zombie Revenge FUN_0c0b5344: a state number past the last entry jumps into the data after the table), an
    input the game never makes; both sides read the same word and stop the same way."""
    d = json.load(open(path))
    for v in (d.values() if isinstance(d, dict) else [d]):
        for c in v:
            c['same_fault'] = True
    json.dump(d, open(path, 'w'), indent=1)


def drop_faulting(path, entry, end, run):
    """The cases of one case file on which the ORIGINAL stops (a fault, not a step limit) taken out; returns how many. Such a
    case decides nothing: equiv.py throws the same cases away when it draws its own (fuzz). Zombie Revenge FUN_0c0a89e6 and
    FUN_0c0b5344: a drawn state number past the end of a jump table sends the original's jmp to a data word (00000009,
    0C204007), and the simulator stops at the fetch while checking for a shared epilogue; the C calls through the same word
    with jsr, which the simulator records as a call, so not even same_fault holds. run: sh4sim.run."""
    d = json.load(open(path))
    sets = d if isinstance(d, dict) else {'dev': d}
    gone = 0
    for k in list(sets):
        keep = []
        for c in sets[k]:
            r = run(dict(c, exe='1ST_READ.BIN', base=open('BASE').read().strip() if os.path.exists('BASE') else '0C010000',
                         entry='%08X' % entry, end='%08X' % end), '.')
            if r['error'] and not str(r['error']).startswith('more than'):
                gone += 1
                continue
            keep.append(c)
        sets[k] = keep
    json.dump(sets if isinstance(d, dict) else sets['dev'], open(path, 'w'), indent=1)
    return gone


def main(argv):
    apply = '--apply' in argv
    named = [a for a in argv[1:] if a.endswith('.json')]
    if '--drop-faulting' in argv:
        import sh4sim
        funcs = {p[3]: (int(p[1], 16), int(p[2])) for p in (l.split() for l in open('functions.txt')) if len(p) >= 4 and p[0] == 'F'}
        for f in named:
            s_, z_ = funcs[os.path.splitext(os.path.basename(f))[0]]
            print('%s: %d cases the original faults on taken out' % (f, drop_faulting(f, s_, s_ + z_, sh4sim.run)))
        return
    if '--same-fault' in argv:
        for f in named:
            mark_same_fault(f)
        print('%d case files marked same_fault' % len(named))
        return
    image = open('1ST_READ.BIN', 'rb').read()
    base = int(open('BASE').read().strip(), 16)
    spans = [(int(p[1], 16), int(p[2])) for p in (l.split() for l in open('functions.txt')) if len(p) >= 4 and p[0] == 'F']
    files = changed = removed = 0
    for f in named or sorted(glob.glob('tests/*/*.json')):
        d = json.load(open(f))
        sets = d if isinstance(d, dict) else {'dev': d}
        hit = 0
        for v in sets.values():
            for c in v:
                p = c.get('poke')
                if not p:
                    continue
                kept = strip(p)
                hit += sum(1 for k in p if kept.get(k) != p[k])
                p.clear()
                p.update(kept)
                q = code_pointers(p, image, base, spans)
                hit += sum(1 for k in p if q[k] != p[k])
                p.update(q)
                if not p:
                    del c['poke']
        files += 1
        if hit:
            changed += 1
            removed += hit
            if apply:
                json.dump(d, open(f, 'w'), indent=1)
    print('%d case files, %d with pokes into code or over code addresses, %d pokes %s' % (files, changed, removed, 'fixed' if apply else 'would change'))


if __name__ == '__main__':
    main(sys.argv)
