#!/usr/bin/env python3
"""xlate.py: the SH-4 code of the functions that have no C, as C the host compiles ahead of time.

The port runs such a function from the original code in an interpreter (port/runtime/sh4.c), one instruction at a time. This writes
`xlate.inc`, which sh4.c includes, and `xlate_N.c`, which the build compiles with the runtime, in parallel (the whole translation in one file
takes the host compiler minutes): for each such function, a C function with each of its instructions as a call of the interpreter's own
`exec` (sh4_exec.h) with the instruction's address and word as constants. The compiler folds the decode away and leaves what the instruction does, so the
meaning of an instruction is written once (in sh4_exec.h) and the translated code cannot differ from the interpreted code.

Control flow: a branch to an address that begins a block (the function's entry, a branch target, the address after a call, the address after
a jump or a return) is a `goto` through one `switch` on the pc; anything else (a function that is not translated, the interpreter's return
address) leaves the translated function, and the interpreter goes on from there. So a translated function that meets an instruction or an
address it does not know does what the interpreter would have done.

The code in memory is compared with what the build read once, at the first call (xl_check): code the game changes or loads there later
runs in the interpreter as it is then, and the translated functions still run what the build read. PORT_XLATE=0 turns the translation off.

    python3 tools/A-port/xlate.py ROOT OUT.inc NAME=ADDRESS ...      (the port's folder, the file to write, the functions)

xlate.inc has the table of translated functions, the code hashes and xlate_run; xlate_N.c, beside it, the functions, about CHUNK instructions
to a file. A file is written again only when its text changed, so the objects made from the others stay.

Reads ROOT/1ST_READ.BIN, ROOT/BASE and ROOT/functions.txt; stdlib only.
"""
import os as _tp_os, sys as _tp_sys  # noqa: E401  every tools folder on the import path (tools/toolpath.py)
_tp_sys.path.insert(0, _tp_os.path.normpath(_tp_os.path.join(_tp_os.path.dirname(_tp_os.path.abspath(__file__)), '..')))
import os
import struct
import sys

import toolpath  # noqa: E402,F401
import shdis  # noqa: E402

DELAYED = ('bra', 'bsr', 'bt/s', 'bf/s', 'jsr', 'jmp', 'rts', 'rte', 'braf', 'bsrf')
STOPS = ('bra', 'jmp', 'rts', 'rte', 'braf')          # control does not go on to the next address
CALLS = ('bsr', 'jsr', 'bsrf', 'bt/s', 'bf/s')        # the address after the slot is a place control comes back to


def function_sizes(root):
    """{address: size} from functions.txt (F lines: F address size name)."""
    sizes = {}
    with open(os.path.join(root, 'functions.txt')) as f:
        for line in f:
            p = line.split()
            if len(p) >= 4 and p[0] in ('F', 'B'):
                sizes[int(p[1], 16)] = int(p[2])
    return sizes


def gaps(root, hand=(), hand_limit=8192):
    """[(address, size)]: the bytes after a function in hand (the ones with no C, which are translated) and before the next entry, up to
    hand_limit: assembly written by hand keeps its routines in one run. Mostly the function's literal pool and padding, and sometimes code
    the analysis did not list as a function (a routine reached only through a computed jump): a translated jump into such code stays
    translated. The bytes after a function that has C are not taken: nothing translated runs there, and they are mostly literal pools (in
    one game 98,624 of the 108,021 translated instructions), which make the host compiler very slow."""
    ents = []
    with open(os.path.join(root, 'functions.txt')) as f:
        for line in f:
            p = line.split()
            if len(p) >= 3 and p[0] in ('F', 'D', 'B'):
                ents.append((int(p[1], 16), int(p[2]), p[0]))
    ents.sort()
    out = []
    for (a, s, k), (b, _s, _k) in zip(ents, ents[1:]):
        end = a + s if k == 'F' else a
        end += end & 1
        if k == 'F' and a in hand and 2 <= b - end <= hand_limit:
            out.append((end, (b - end) & ~1))
    # a data range (D) right after a function in hand: hand-written code holds its tables and its routines in one run, and the analysis may have
    # taken a routine's code for data
    for (a, s, k), (b, s2, k2) in zip(ents, ents[1:]):
        if k == 'F' and a in hand and k2 == 'D' and 2 <= s2 <= hand_limit and b - (a + s) <= 64:
            out.append((b + (b & 1), s2 & ~1))
    return out


def fnv(data):
    h = 0x811C9DC5
    for b in bytearray(data):
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return h


def analyse(exe, base, addr, size):
    """(code addresses in order, {address: (op name, static target or None)}) of one function."""
    end = addr + size
    code = sorted(a for a in shdis.reachable(exe, base, addr, end) if addr <= a < end and a - base + 2 <= len(exe))
    info = {}
    for a in code:
        w = struct.unpack_from('<H', exe, a - base)[0]
        text, _pool, _size, tgt = shdis.decode(w, a)
        info[a] = (w, text.split()[0] if text else '', tgt)
    return code, info


CHUNK = 2500                # instructions to a translated file


def generate(root, funcs, chunk=CHUNK):
    """(the text of xlate.inc, [the text of each xlate_N.c]) for funcs: [(name, address)]."""
    with open(os.path.join(root, '1ST_READ.BIN'), 'rb') as f:
        exe = f.read()
    with open(os.path.join(root, 'BASE')) as f:
        base = int(f.read().strip(), 16)
    sizes = function_sizes(root)
    parsed = []
    for name, addr in funcs:
        if addr not in sizes or addr - base + sizes[addr] > len(exe):
            continue
        code, info = analyse(exe, base, addr, sizes[addr])
        if code:
            parsed.append((name, addr, sizes[addr], code, info))
    for addr, size in gaps(root, hand=set(a for _n, a in funcs)):                # every address of a gap may be a place a jump lands: a label at each
        if addr - base + size > len(exe):
            continue
        code = list(range(addr, addr + size, 2))
        info = {}
        for a in code:
            w = struct.unpack_from('<H', exe, a - base)[0]
            text, _pool, _size, tgt = shdis.decode(w, a)
            info[a] = (w, text.split()[0] if text else '', tgt)
        parsed.append(('gap_%08x' % addr, addr, size, code, info))
    # every address some translated code branches to: a label in whichever function holds it
    targets = set()
    for _n, _a, _s, _code, info in parsed:
        for w, op, tgt in info.values():
            if tgt is not None and op in ('bra', 'bsr', 'bt', 'bf', 'bt/s', 'bf/s'):
                targets.add(tgt)
    out = ['/* generated by tools/A-port/xlate.py: the functions with no C, as C. Do not edit. */',
           '/* xl_ok is declared in sh4.c; the functions are in xlate_N.c */']
    where = {}
    bodies = []
    for idx, (name, addr, size, code, info) in enumerate(parsed):
        cset = set(code)
        labels = {addr}
        if name.startswith('gap_'):
            labels = set(code)
        prev_falls = False
        for a in code:
            w, op, tgt = info[a]
            if not prev_falls:
                labels.add(a)
            if a in targets:
                labels.add(a)
            if op in CALLS and a + 4 in cset:
                labels.add(a + 4)
            prev_falls = op not in STOPS and a + 2 in cset
            if op in DELAYED:
                prev_falls = False if op in STOPS else prev_falls
        # the address after a delayed branch and its slot is reached by a jump, not by the statements before it
        for a in code:
            if info[a][1] in DELAYED and a + 4 in cset:
                labels.add(a + 4)
        for a in labels:
            where[a] = idx
        b = ['/* %s %08X, %d bytes */' % (name, addr, size), 'void xl_%d(void)' % idx, '{', '    struct pend pd, p2;',
             '    (void)&p2;', '  D:', '    if ((++sh4_safe_n & 255) == 0) sh4_safe_point();', '    switch (c.pc) {']
        for a in sorted(labels):
            b.append('    case 0x%08XU: goto L%08X;' % (a, a))
        b += ['    default: return;', '    }']
        for a in code:
            w, op, tgt = info[a]
            if a in labels:
                b.append('  L%08X:;' % a)
            if op in DELAYED:
                slot = struct.unpack_from('<H', exe, a + 2 - base)[0] if a + 2 - base + 2 <= len(exe) else 0x0009
                b.append('    if (exec(0x%08XU, 0x%04XU, 0, &pd)) { (void)exec(0x%08XU, 0x%04XU, 1, &p2); finish(&pd); }' % (a, w, a + 2, slot))
                b.append('    goto D;')
            elif op in ('bt', 'bf'):
                b.append('    (void)exec(0x%08XU, 0x%04XU, 0, &pd);' % (a, w))
                b.append('    if (c.pc != 0x%08XU) goto D;' % (a + 2))
            else:
                b.append('    (void)exec(0x%08XU, 0x%04XU, 0, &pd);' % (a, w))
                if a + 2 not in cset:
                    b.append('    goto D;')
        b += ['}', '']
        bodies.append('\n'.join(b))
    # a function's labels also hold the targets other functions branch to (they were added above only where the target is code of the function)
    out.append('')
    out += ['void xl_%d(void);' % i for i in range(len(bodies))]
    out.append('')
    out.append('static void (*xl_lookup(u32 pc))(void)\n{\n    switch (pc) {')
    for a in sorted(where):
        out.append('    case 0x%08XU: return xl_%d;' % (a, where[a]))
    out.append('    }\n    return 0;\n}\n')
    out.append('/* the code as the build read it must be the code in memory */')
    out.append('static int xl_check(void)\n{\n    static const struct { u32 a, n, h; } f[] = {')
    for name, addr, size, code, info in parsed:
        h = fnv(exe[addr - base:addr - base + size])
        out.append('        {0x%08XU, %d, 0x%08XU},' % (addr, size, h))
    out.append('    };\n    unsigned i, k;\n    const char *e = getenv("PORT_XLATE");\n    if (e && e[0] == \'0\') return 0;')
    out.append('    for (i = 0; i < sizeof f / sizeof f[0]; i++) {\n        u32 h = 0x811C9DC5u;')
    out.append('        for (k = 0; k < f[i].n; k++) h = (h ^ ((const unsigned char *)guest_addr(f[i].a))[k]) * 0x01000193u;')
    out.append('        if (h != f[i].h) { printf("xlate: the code at %08X is not the code the build read: translation is off\\n", f[i].a); return 0; }')
    out.append('    }\n    return 1;\n}\n')
    out.append('static int xlate_run(void)\n{\n    void (*f)(void);\n    int ran = 0;\n    if (xl_ok < 0) xl_ok = xl_check();\n    if (!xl_ok) return 0;')
    out.append('    while ((f = xl_lookup(c.pc)) != 0) {\n        f();\n        ran = 1;\n    }\n    return ran;\n}')
    # the functions, in files of about chunk instructions
    files, cur, n = [], [], 0
    for body in bodies:
        cur.append(body)
        n += body.count('exec(')
        if n >= chunk:
            files.append(cur)
            cur, n = [], 0
    if cur:
        files.append(cur)
    head = '/* generated by tools/A-port/xlate.py: the functions with no C, as C. Do not edit. */\n#include "sh4_exec.h"\n\n'
    return '\n'.join(out) + '\n', [head + '\n'.join(f) for f in files]


def write_if_changed(path, text):
    old = None
    if os.path.exists(path):
        with open(path) as f:
            old = f.read()
    if old != text:
        with open(path, 'w') as f:
            f.write(text)


def write(root, funcs, path):
    """xlate.inc at path and xlate_N.c beside it; returns the paths of the xlate_N.c files. A file whose text is the same is not written."""
    inc, chunks = generate(root, funcs)
    folder = os.path.dirname(os.path.abspath(path))
    paths = [os.path.join(folder, 'xlate_%d.c' % i) for i in range(len(chunks))]
    for stale in os.listdir(folder):
        if stale.startswith('xlate_') and stale.endswith('.c') and os.path.join(folder, stale) not in paths:
            os.remove(os.path.join(folder, stale))
    for p, t in zip(paths, chunks):
        write_if_changed(p, t)
    write_if_changed(path, inc)
    return paths


def main(argv):
    if len(argv) < 3:
        sys.exit(__doc__)
    funcs = [(a.split('=')[0], int(a.split('=')[1], 16)) for a in argv[3:]]
    write(argv[1], funcs, argv[2])


if __name__ == '__main__':
    main(sys.argv)
