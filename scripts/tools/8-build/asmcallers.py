"""asmcallers.py: original-code functions that depend on what a C function leaves in registers C does not promise.

    python3 tools/8-build/asmcallers.py [FUNC ...]

equiv.py proves what a C caller can see: the result, memory, calls. A function kept as original code can call a C one and then read
r1-r7, fr1-fr11, macl, mach, fpul or T as the original callee left them (a result in r5, a pointer moved on in r4), or r0 / fr0 after a
C function that returns nothing there. Every such read is listed as  caller@address  register  callee. The walk follows branches, calls
of other original functions (what they read on entry, and what they leave from a C function they called) and jumps out of the function.
A call through a table of functions (a base from the pool, an index added or loaded with mov.l @(r0,Rn)) is a call of each listed
function in the table. Other calls through pointers are counted, not followed. Exit 1 when anything is listed."""
import os, re, struct, sys
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')))
import toolpath  # noqa: E402,F401
import classify, relocasm, shdis  # noqa: E402

VOL = frozenset(['r%d' % i for i in range(8)] + ['fr%d' % i for i in range(12)] + ['macl', 'mach', 'fpul', 'T'])
PURE = ('mov', 'mova', 'movt', 'sts', 'stc', 'neg', 'not', 'extu', 'exts', 'swap', 'fmov', 'flds', 'fsts', 'float', 'fldi0', 'fldi1', 'lds', 'ldc', 'ftrc', 'fsca', 'fcnvsd')
ENDS = ('rts', 'rte', 'jmp', 'bra', 'braf')


def uses_defs(mn, ops, sz):
    """(tracked registers read, tracked registers written) by one decoded instruction."""
    ops = ops.split(';')[0].strip()
    p = [x.strip() for x in re.split(r',(?![^(]*\))', ops)] if ops else []
    root = mn.split('.')[0].split('/')[0]
    use, dfn = set(), set()
    if root in ('bt', 'bf', 'movt') or mn in ('addc', 'subc', 'rotcl', 'rotcr', 'div1'):
        use.add('T')
    if root in ('cmp', 'tst', 'fcmp', 'sett', 'clrt', 'dt', 'shll', 'shlr', 'shal', 'shar', 'rotl', 'rotr', 'rotcl', 'rotcr', 'addc', 'subc',
                'addv', 'subv', 'negc', 'div0s', 'div0u', 'div1', 'tas'):
        dfn.add('T')
    if root in ('mul', 'muls', 'mulu'): dfn.add('macl')
    if root in ('dmuls', 'dmulu', 'clrmac'): dfn |= {'macl', 'mach'}
    if root == 'mac': use |= {'macl', 'mach'}

    def fregs(x):
        m = re.fullmatch(r'(fr|dr|fv)(\d+)', x)
        if not m: return []
        k, n = m.group(1), int(m.group(2))
        w = {'fr': 2 if sz and root == 'fmov' and not n & 1 else 1, 'dr': 2, 'fv': 4}[k]
        return ['fr%d' % i for i in range(n, n + w)]
    if root in ('fldi0', 'fldi1'):
        return use, dfn | set(fregs(p[0]))
    if len(p) == 2 and re.fullmatch(r'(r\d+),?', p[0]) and p[1].startswith('@-r15') or (root == 'fmov' and len(p) == 2 and p[1] == '@-r15'):
        return use | {'push ' + x for x in ([p[0]] if p[0][0] == 'r' else fregs(p[0]))}, dfn     # saves the caller's value, or hands on a result
    if len(p) == 2 and p[0] == p[1] and root in ('xor', 'sub', 'subc'):            # the old value does not matter
        return use, dfn | {p[0]}
    for i, x in enumerate(p):
        last = i == len(p) - 1
        isdst = last and not x.startswith('@') and root not in ('cmp', 'tst', 'fcmp', 'div0s', 'jmp', 'jsr', 'bsr', 'braf', 'bsrf', 'pref')
        names = fregs(x) or re.findall(r'\br\d+\b', x) or [k for k in ('macl', 'mach', 'fpul') if x == k]
        if isdst:
            dfn |= set(names)
            if root not in PURE: use |= set(names)
        else:
            use |= set(names)
    if root == 'ftrc': use.discard('fpul')
    if root in ('float', 'fcnvsd') and len(p) == 2 and fregs(p[1]) and not int(p[1][2:]) & 1:
        dfn.add('fr%d' % (int(p[1][2:]) + 1))                       # in double precision it writes the pair
    return use, dfn


def main():
    exe = open('1ST_READ.BIN', 'rb').read(); base = int(open('BASE').read(), 16)
    F = [(int(l.split()[1], 16), int(l.split()[2]), l.split()[3]) for l in open('functions.txt') if l.startswith('F ')]
    by = {a: (a, s, n) for a, s, n in F}; norm = lambda v: (v & 0x1FFFFFFF) | (base & 0xE0000000)

    def table_at(b):
        """The listed functions of a table that starts at b: its words run from b while each is an even address inside the image
        (code functions.txt does not list may sit between them), at most 256 of them."""
        out = []
        for _ in range(256):
            if not 0 <= b - base <= len(exe) - 4: break
            w = struct.unpack_from('<I', exe, b - base)[0]
            if w & 1 or not 0 <= norm(w) - base < len(exe): break
            if norm(w) in by: out.append(w)
            b += 4
        return frozenset(out)
    isc = set(open('tests/equivalent.txt').read().split()) - relocasm.asm_only()
    if '--with' in sys.argv:                                        # judge as if these too were C
        isc |= set(sys.argv[sys.argv.index('--with') + 1].split(','))
    void, isfloat = set(), set()
    import glob
    for f in glob.glob('src/*.c') + glob.glob('sdk/*/*.c'):
        for m in re.finditer(r'^(?:static )?(\w[\w \*]*?)[ \*]*\b(\w+)\([^;{}]*\)\s*\{', open(f, errors='replace').read(), re.M):
            t = m.group(1)
            if '*' in m.group(0).split('(')[0]: continue
            if t.split()[-1] == 'void': void.add(m.group(2))
            if t.split()[-1] in ('float', 'double'): isfloat.add(m.group(2))
    dec = {}

    def ins(pc):
        if pc not in dec:
            t, _, _, tgt = shdis.decode(struct.unpack_from('<H', exe, pc - base)[0], pc)
            mn, _, ops = t.partition(' '); dec[pc] = (mn, ops.split(';')[0].strip(), tgt)
        return dec[pc]
    reach = {}; target = {}; unknown = set()
    livein, leaks, writes = {n: {} for _, _, n in F}, {n: {} for _, _, n in F}, {}
    for a, s, n in F:
        reach[n] = set(classify.reachable(exe, base, a, s)); w = set()
        for pc in reach[n]:
            w |= uses_defs(ins(pc)[0], ins(pc)[1], True)[1]
        writes[n] = w
    found = {}

    def walk(a, s, n):
        """One pass over a function with what is known of its callees; True when its own summary grew."""
        R = reach[n]; seen = {}; grew = False
        work = [(a, {r: frozenset(['<']) for r in VOL}, False)]

        def read(r, st, pc):
            nonlocal grew
            for o in st.get(r, ()):
                if o == '<':
                    if r not in livein[n]: livein[n][r] = pc; grew = True
                elif n not in isc:
                    found[(n, pc, r, o)] = 1

        def after(st, callee, pc):
            """The state after a call (or at the return, for a jump out) of callee's address."""
            c = by.get(norm(callee)) if callee else None
            if c is None:
                unknown.add((n, pc)); return {}
            cn = c[2]
            for r in livein[cn]:
                if r != 'T' or cn not in isc: read(r, st, pc)
            if cn in isc:
                out = {r: frozenset([cn]) for r in VOL}
                if cn not in void and cn not in isfloat: out.pop('r0')
                if cn in isfloat: out.pop('fr0')
                return out
            out = {r: v for r, v in st.items() if r not in writes[cn] and r[0] not in '$%'}
            for r, v in leaks[cn].items(): out[r] = out.get(r, frozenset()) | v
            return out

        def after_any(st, callees, pc):
            """The state after a call of any one of callees (a table's functions): what each may leave."""
            out = {}
            for x in callees:
                for r, v in after(st, x, pc).items():
                    out[r] = out.get(r, frozenset()) | v
            return out

        def leave(st):
            nonlocal grew
            for r, v in st.items():
                if r[0] in '$%': continue
                v = v - {'<'}
                if v - leaks[n].get(r, frozenset()): leaks[n][r] = leaks[n].get(r, frozenset()) | v; grew = True
        while work:
            pc, st, sz = work.pop()
            while True:
                if pc not in R:
                    if not a <= pc < a + s: leave(after(st, pc, pc))
                    break
                old = seen.get((pc, sz))
                if old is not None and all(v <= old.get(r, frozenset()) for r, v in st.items()): break
                if old:
                    st = {r: st.get(r, frozenset()) | old.get(r, frozenset()) for r in set(st) | set(old)}
                seen[(pc, sz)] = dict(st); st = dict(st)
                mn, ops, tgt = ins(pc)
                delay = mn in ('bra', 'bsr', 'bt/s', 'bf/s', 'jsr', 'jmp', 'rts', 'rte', 'braf', 'bsrf')
                order = [(mn, ops)]
                if delay: order.append(ins(pc + 2)[:2])
                via = st.get('$' + ops[1:]) if mn in ('jsr', 'jmp') else None    # the pool word the register holds here
                via = sorted(via) if via else None
                for m_, o_ in order:
                    if m_ == 'fschg': sz = not sz
                    u, d = uses_defs(m_, o_, sz)
                    for r in u:
                        if r.startswith('push '):                   # only what a callee left counts: the caller's own is being saved
                            read(r[5:], {k: v - {'<'} for k, v in st.items() if k == r[5:]}, pc)
                        else: read(r, st, pc)
                    copy = re.fullmatch(r'r(\d+),r(\d+)', o_) if m_ == 'mov' else None
                    const = st.get('$r' + copy.group(1)) if copy else None
                    # a table of functions: a base from the pool ('$'), kept as a table base ('%') through an added index, then an entry loaded
                    # from it, which holds the table's functions ('$', as a pool word does)
                    tbase = st.get('%r' + copy.group(1)) if copy else None
                    entries = None
                    add = re.fullmatch(r'(r\d+|#-?\d+),(r\d+)', o_) if m_ == 'add' else None
                    if add:
                        tbase = st.get('%' + add.group(2)) or st.get('$' + add.group(2)) or (
                            st.get('%' + add.group(1)) or st.get('$' + add.group(1)) if add.group(1)[0] == 'r' else None)
                    ld = re.fullmatch(r'@\((r0|\d+),(r\d+)\),(r\d+)|@(r\d+)\+?,(r\d+)', o_) if m_ == 'mov.l' else None
                    if ld:
                        idx, rk = (ld.group(1), ld.group(2)) if ld.group(2) else (None, ld.group(4))
                        bs = st.get('%' + rk) or (st.get('$' + rk) or st.get('%r0') or st.get('$r0') if idx == 'r0' and rk != 'r0' else None)
                        disp = int(idx) if idx and idx != 'r0' else 0
                        if bs:
                            entries = frozenset().union(*(table_at(b + disp) for b in bs)) or None
                    for r in d: st.pop(r, None); st.pop('$' + r, None); st.pop('%' + r, None)
                    if const: st['$r' + copy.group(2)] = const
                    if tbase: st['%' + ('r' + copy.group(2) if copy else add.group(2))] = tbase
                    if entries: st['$' + (ld.group(3) or ld.group(5))] = entries
                    pool = None
                    if m_ == 'mov.l':
                        at = pc if (m_, o_) == order[0] and len(order) == 1 or o_ == ops and m_ == mn else pc + 2
                        pool = shdis.decode(struct.unpack_from('<H', exe, at - base)[0], pc if o_ == ops and m_ == mn else pc + 2)[1]
                    if pool is not None:
                        st['$' + o_.split(',')[-1].strip()] = frozenset([struct.unpack_from('<I', exe, pool - base)[0]])
                if mn in ('bsr', 'jsr', 'bsrf'):
                    keep = {k: v for k, v in st.items() if k[0] in '$%' and int(k[2:]) > 7}
                    st = {**after_any(st, via or [classify._call_target(exe, base, a, pc, mn, ops, tgt, R)], pc), **keep}
                elif mn in ('bt', 'bf', 'bt/s', 'bf/s'):
                    work.append((tgt, dict(st), sz))
                elif mn == 'bra':
                    pc = tgt; continue
                elif mn in ('rts', 'rte'):
                    leave(st); break
                elif mn in ('jmp', 'braf'):
                    nxt = [x for x in shdis.jump_targets(exe, base, a, a + s, pc)] if hasattr(shdis, 'jump_targets') else []
                    if nxt: work.extend((x, dict(st), sz) for x in nxt)
                    else: leave(after_any(st, via or [classify._call_target(exe, base, a, pc, 'jsr', ops, tgt, R)], pc))
                    break
                pc += 4 if delay else 2
        return grew
    for _ in range(12):
        if not any([walk(*f) for f in F]): break
    only = {x for x in sys.argv[1:] if x.startswith(('FUN_', '_'))} if '--with' not in sys.argv else set()
    rows = {}
    for (n, pc, r, o) in found: rows.setdefault((o, n), {}).setdefault(r, pc)
    for (o, n), rs in sorted(rows.items()):
        if not only or o in only or n in only:
            print('%-26s left registers read by %-26s %s' % (o, n, ' '.join('%s@%08X' % (r, p) for r, p in sorted(rs.items()))))
    if '-v' in sys.argv:
        for n, pc in sorted(unknown):
            if n not in isc: print('not followed: %s@%08X' % (n, pc))
    print('%d C functions, %d callers; %d calls in original code through pointers not followed' %
          (len({o for o, _ in rows}), len({n for _, n in rows}), len({x for x in unknown if x[0] not in isc})))
    return 1 if rows else 0


if __name__ == '__main__':
    sys.exit(main())
