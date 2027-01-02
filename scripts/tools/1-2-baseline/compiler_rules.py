#!/usr/bin/env python3
"""compiler_rules.py: where in the game's code a compiler rule decides, and what it says there. Run in the repo.

    python3 tools/1-2-baseline/compiler_rules.py <rules> [<start> <end>] [--write]

<rules> is a rule file, or a folder: every `.rule` file under it is a rule, named by its path. The game's code is read
from 1ST_READ.BIN, BASE and functions.txt; only words a function's code reaches are instructions, so a pool is never
read as one. Nothing is compiled. Each line printed is a stretch of code where a rule decides:

    8c220000-8c240000  flags/nop-after-mov-r0  find 120 against 0  -extra=a=400  (from: ...)

A rule is a text file of `key value` lines; `#` starts a comment:

    find     60?3 0009      not in a delay slot
    against  60?3 !0009     not in a delay slot
    over     0x10000
    when     find >= 8 and against <= 1
    includes -extra=a=400
    from     the decomps it was learned from

    find, against   what is counted: instruction words one after the other, then a place (`in a delay slot`,
                    `not in a delay slot`, or none: anywhere). A word is four digits: a hex digit, `?` (any digit) or a
                    letter g-z (any digit, the same one wherever the letter is in the line); `!` before a word means a
                    word that is not this one. Or `probe <name> <values>`, for what a word cannot say:
                        probe start-on <n>      a function that starts on a multiple of n
                        probe start-off <n>     a function that does not
                        probe after-gap-on <n>  a function that starts on a multiple of n, with something between it
                                                and the last instruction of the function before it (a pool, padding)
                        probe after-gap-off <n> a function after such a gap that does not
                        probe pool-float <long> ...     a float loaded through r0 (`mova`, `fmov.s @r0,FRn`) whose pool
                                                        long is one of these
                        probe named <name> ...  a function with one of these names (functions.txt)
                    Several find lines, or several against lines, count together.
    over            what the counts are taken over, and so what the rule decides for:
                        file        one original source file at a time, as far as the code shows one: the functions a
                                    `bsr`, a branch or a shared pool ties together (tools/5-generated/srcmap.py). A
                                    compiler and its options are chosen for a source file, so this is the stretch for a
                                    rule about either; a file that shows nothing stays undecided. The file is a guess,
                                    and one guess can cover two source files: the stretch printed runs from the first
                                    function with a `find` to the last, and the functions around them stay undecided
                        <bytes>     blocks of that many bytes of address (default 0x10000)
                        game        the game's own code at once: what is found anywhere, in a library too, decides
                                    for the code that is not a library's (sdk.txt); library code is left to the rules
                                    that read it. The stretch printed runs from the first function to the end of the
                                    last (a rule over the game takes no `needs`)
    when            when the rule decides for a stretch: `find` or `against`, a comparison (>=, <=, >, <, ==) and a
                    number, joined by `and` (default: find >= 1)
    needs           another rule, by name: this one decides only for a stretch that lies inside the stretches that one
                    decided for (a rule true of one compiler's code needs the rule that finds that code). Several
                    needs lines: every one of them. The rule it needs is read in the same run.
    includes        what the code of a stretch the rule decides for can have been built with, one or more options:
                    `<compiler>/<release>`, a compiler alone (`shc`, `codewarrior`: the family, when the rule names no
                    release) or a flag starting with `-`. Several releases are a list of candidates: the rule cannot
                    tell them apart. (`says` is read as the same key.)
    excludes        what cannot have built it, one or more `<compiler>/<release>`: the rule knows nothing of any other
                    release. Those releases are left out of what the other rules include for code in that stretch, in
                    the lines printed and in the hints; a rule left with no release there is printed as contradicted
                    by this one and writes no hint. The rule's own line says what it excludes; it writes no hint. A
                    rule has `includes` or `excludes`, not both.
    bridge          a number of bytes: the rule also answers for code that shows nothing, when it lies between two
                    of the rule's stretches, is no bigger than either of them and no bigger than this. A small
                    function shows none of a compiler's habits; between two files built one way it was very likely
                    built that way too. That answer is a guess: a bridged stretch never counts as a stretch for another
                    bridge, however often this runs. Between a stretch of one rule and a stretch of another nothing is
                    said: either could have built that code
    from            where the rule was learned

Stretches side by side where the same rule decides are printed as one, with their counts added. A bridged stretch has
its own line, with no counts:

    8c220400-8c220480  family/shc  between two stretches of it  shc  (from: ...)

--write puts each stretch into compiler_scan.txt as a hint line (tools/common/compiler_scan.py), for the tools that compile
to read: `hint <start> <rule> <what it says>   # to <end>: find <n>, against <m>`, and a bridged stretch with what it lies
between in place of the counts. The hints these rules left in an earlier
run are replaced; every other line of the file, ranges and hints written by hand, stays as it is.

The game's date, when compiler_scan.txt states it (`dated <YYYY-MM-DD>`): a compiler cannot have built a game it is younger
than, so a release built after that date (the `built` column of tools/common/shc-releases.tsv) is left out of what a rule
says, in the lines printed and in the hints. A rule left with no release is printed as contradicted by the date and writes
no hint. After the stretches, the game's date and the build date of each release the rules named are printed: every
release built before the date stays a candidate, and which of them it was is the reader's to decide.
"""
import os as _tp_os, sys as _tp_sys  # noqa: E401  every tools folder on the import path (tools/toolpath.py)
_tp_sys.path.insert(0, _tp_os.path.normpath(_tp_os.path.join(_tp_os.path.dirname(_tp_os.path.abspath(__file__)), '..')))
import toolpath  # noqa: E402,F401
import os
import re
import struct
import sys

import compiler_scan
import shdis
import srcmap

PLACES = {'': None, 'in a delay slot': True, 'not in a delay slot': False}
WORD = re.compile(r'^!?[0-9a-fA-F?g-z]{4}$')
TEST = re.compile(r'^(find|against)\s*(>=|<=|==|>|<)\s*(\d+)$')
TESTS = {'>=': lambda a, b: a >= b, '<=': lambda a, b: a <= b, '==': lambda a, b: a == b,
         '>': lambda a, b: a > b, '<': lambda a, b: a < b}


class _Bad(Exception):
    pass


def _over(text):
    return text if text in ('file', 'game') else _number(text)


def _number(text):
    try:
        return int(text, 0)
    except ValueError:
        raise _Bad('%r is not a number' % text)


def _start_on(exe, base, start, size, code, args, before):
    return [start] if start % args[0] == 0 else []


def _start_off(exe, base, start, size, code, args, before):
    return [] if start % args[0] == 0 else [start]


def _after_gap_on(exe, base, start, size, code, args, before):
    return [start] if before is not None and start - before > 2 and start % args[0] == 0 else []


def _after_gap_off(exe, base, start, size, code, args, before):
    return [start] if before is not None and start - before > 2 and start % args[0] != 0 else []


def _pool_float(exe, base, start, size, code, args, before):
    out, pool = [], None
    for pc in sorted(code):
        w = struct.unpack_from('<H', exe, pc - base)[0]
        if w >> 8 == 0xC7:                                  # mova @(disp,pc),r0
            pool = (pc & ~3) + 4 + 4 * (w & 0xFF)
        elif w & 0xF0FF == 0xF008 and pool is not None and 0 <= pool - base <= len(exe) - 4:     # fmov.s @r0,FRn
            if struct.unpack_from('<I', exe, pool - base)[0] in args:
                out.append(pc)
    return out


def _named(exe, base, start, size, code, args, before, name=None):
    return [start] if name in args else []


def _hex(text):
    try:
        return int(text, 16)
    except ValueError:
        raise _Bad('%r is not a hex long' % text)


# name: (the function that lists the addresses counted in one function, how a value is read, how many values)
PROBES = {'start-on': (_start_on, _number, 1), 'start-off': (_start_off, _number, 1), 'pool-float': (_pool_float, _hex, None),
          'after-gap-on': (_after_gap_on, _number, 1), 'after-gap-off': (_after_gap_off, _number, 1),
          'named': (_named, str, None)}
BY_NAME = ('named',)                                       # the probes that are told the function's name


def _pattern(text):
    """One find or against line: {'probe', 'args'} or {'words': [(negated, digits)], 'slot': True, False or None}."""
    p = text.split()
    if p and p[0] == 'probe':
        if len(p) < 2 or p[1] not in PROBES:
            raise _Bad('no probe named %r (there is: %s)' % (' '.join(p[1:2]), ', '.join(sorted(PROBES))))
        _, read, n = PROBES[p[1]]
        if len(p) < 3 or (n is not None and len(p) != 2 + n):
            raise _Bad('probe %s takes %s' % (p[1], 'one value' if n == 1 else 'one or more values'))
        return {'probe': p[1], 'args': [read(x) for x in p[2:]]}
    words = []
    while p and WORD.match(p[0]):
        w = p.pop(0)
        digits = [None if c == '?' else int(c, 16) if c in '0123456789abcdefABCDEF' else c for c in w.lstrip('!')]
        words.append((w.startswith('!'), digits))
    if not words or words[0][0]:
        raise _Bad('it starts with no instruction word (four digits: hex, ? or a letter g-z)')
    if ' '.join(p) not in PLACES:
        raise _Bad('%r is not a word or a place (in a delay slot, not in a delay slot)' % ' '.join(p))
    return {'words': words, 'slot': PLACES[' '.join(p)]}


def _when(text):
    out = []
    for part in re.split(r'\s+and\s+', text.strip()):
        m = TEST.match(part)
        if not m:
            raise _Bad('cannot read %r (find or against, a comparison, a number; joined by and)' % part)
        out.append((m.group(1), m.group(2), int(m.group(3))))
    return out


def _says(text):
    for o in text.split():
        if o.startswith('-') or o in compiler_scan.COMPILERS:
            continue
        compiler, slash, release = o.partition('/')
        if not slash or not release:
            raise _Bad('%r is neither a flag (-...) nor <compiler>/<release>' % o)
        if compiler not in compiler_scan.COMPILERS:
            raise _Bad('%r is not a compiler (%s)' % (compiler, ', '.join(compiler_scan.COMPILERS)))
    if not text.split():
        raise _Bad('it says nothing')
    return text.split()


def parse(text, name):
    """The rule written in text, read under name. A line that cannot be read ends the run and names the rule and the line."""
    rule = {'name': name, 'find': [], 'against': [], 'needs': [], 'over': 0x10000, 'when': [('find', '>=', 1)]}
    seen = set()
    for n, line in enumerate(text.splitlines(), 1):
        line = line.split('#')[0].strip()
        if not line:
            continue
        key, _, value = line.partition(' ')
        value = value.strip()
        if key == 'includes':                               # the key's name; `says` is its older spelling
            if 'says' in seen:
                sys.exit('[ERROR] rule %s line %d: includes and says are the same key: a second one' % (name, n))
            key = 'says'
        try:
            if key in ('find', 'against'):
                rule[key].append(_pattern(value))
                continue
            if key == 'needs':
                if len(value.split()) != 1:
                    raise _Bad('needs takes one rule name')
                rule[key].append(value)
                continue
            if key not in ('over', 'when', 'says', 'excludes', 'from', 'bridge'):
                raise _Bad('%r is not a key (find, against, needs, over, when, includes, excludes, bridge, from)' % key)
            if key in seen:
                raise _Bad('a second %s line' % ('includes' if key == 'says' else key))
            seen.add(key)
            rule[key] = {'over': _over, 'when': _when, 'says': _says, 'excludes': _excludes, 'from': str,
                         'bridge': _number}[key](value)
            if key == 'over' and rule[key] not in ('file', 'game') and rule[key] <= 0:
                raise _Bad('over is file, game, or a number of bytes above 0')
        except _Bad as e:
            sys.exit('[ERROR] rule %s line %d: %s' % (name, n, e))
    for key in ('find', 'from'):
        if not rule.get(key):
            sys.exit('[ERROR] rule %s: no %s line' % (name, key))
    if bool(rule.get('says')) == bool(rule.get('excludes')):
        sys.exit('[ERROR] rule %s: it has %s (one of the two)' % (
            name, 'both an includes and an excludes line' if rule.get('says') else 'no includes and no excludes line'))
    if rule['over'] == 'game' and rule['needs']:
        sys.exit('[ERROR] rule %s: a rule over the game takes no needs line' % name)
    rule.setdefault('says', [])
    return rule


def load(path):
    """The rules of a rule file, or of every .rule file under a folder (named by their path under it), in name order."""
    if os.path.isfile(path):
        return [parse(open(path).read(), os.path.splitext(os.path.basename(path))[0])]
    found = []
    for folder, _, files in os.walk(path):
        for f in files:
            if f.endswith('.rule'):
                full = os.path.join(folder, f)
                found.append((os.path.relpath(full, path)[:-len('.rule')].replace(os.sep, '/'), full))
    if not found:
        sys.exit('[ERROR] no rule in %s (a .rule file, or a folder with some)' % path)
    return [parse(open(full).read(), name) for name, full in sorted(found)]


def _delayed(w):
    """Is this word a branch that runs the next instruction before it goes."""
    return (w in (0x000B, 0x002B) or w & 0xF0FF in (0x402B, 0x400B, 0x0023, 0x0003)
            or w >> 12 in (0xA, 0xB) or w >> 8 in (0x8D, 0x8F))


def _hits(pattern, exe, base, start, size, code, before=None, name=None):
    """The addresses in one function where a pattern shows. name: the function's, for the probes that go by it."""
    if 'probe' in pattern:
        more = (name,) if pattern['probe'] in BY_NAME else ()
        return PROBES[pattern['probe']][0](exe, base, start, size, code, pattern['args'], before, *more)

    def word(a):
        return struct.unpack_from('<H', exe, a - base)[0]

    out = []
    for pc in code:
        if pattern['slot'] is not None and (pc - 2 in code and _delayed(word(pc - 2))) != pattern['slot']:
            continue
        bound = {}
        for k, (negated, digits) in enumerate(pattern['words']):
            a = pc + 2 * k
            if a not in code:                               # past the code: no word here, so not the word named either
                same = False
            else:
                w, trial = word(a), dict(bound)
                same = True
                for i, d in enumerate(digits):
                    have = w >> (12 - 4 * i) & 15
                    if d is None:
                        continue
                    if isinstance(d, int):
                        same = same and d == have
                    else:
                        same = same and trial.setdefault(d, have) == have
                if same and not negated:
                    bound = trial
            if same == negated:
                break
        else:
            out.append(pc)
    return out


def scan(rules, exe, base, funcs, start=None, end=None):
    """[(start, end, rule, find, against)]: the stretches where each rule decides, in the base's mirror, by rule then address.
    funcs: [(address, size, name)]; with start and end, only the functions that start in [start, end)."""
    top = base & 0xE0000000

    def here(a):
        return (a & 0x1FFFFFFF) | top

    listed = sorted(set((here(f[0]), f[1], f[2]) for f in funcs if f[1] > 0))
    cell, extent = {}, []                                   # a function's start: its file; a file: where it starts and ends
    if any(rule['over'] == 'file' for rule in rules):
        for first, last in srcmap.build_cells(listed, srcmap.code_text(exe, base, listed))[0]:
            for f in listed[first:last + 1]:
                cell[f[0]] = len(extent)
            extent.append((listed[first][0], listed[last][0] + listed[last][1]))
    counts = [{} for _ in rules]
    shown = [{} for _ in rules]                             # a rule's file: its first and last function with a find
    after = None                                            # where the code of the function before this one ends
    span = (listed[0][0], listed[-1][0] + listed[-1][1]) if listed else (base, base)     # all of the game's code

    def key_of(rule, a, pc):
        return cell[a] if rule['over'] == 'file' else 0 if rule['over'] == 'game' else pc // rule['over']

    for a, size, fname in listed:
        before, after = after, None
        if (start is not None and a < here(start)) or (end is not None and a >= here(end)):
            continue
        if size < 2 or a < base or a + size - base > len(exe):
            continue
        code = shdis.reachable(exe, base, a, a + size)
        after = max(code) + 2 if code else None
        for rule, count, seen in zip(rules, counts, shown):
            for i, key in enumerate(('find', 'against')):
                for pattern in rule[key]:
                    for pc in _hits(pattern, exe, base, a, size, code, before, fname):
                        count.setdefault(key_of(rule, a, pc), [0, 0])[i] += 1
                        if rule['over'] == 'file' and key == 'find':
                            lo, hi = seen.get(cell[a], (a, a + size))
                            seen[cell[a]] = (min(lo, a), max(hi, a + size))
    names = {rule['name']: i for i, rule in enumerate(rules)}
    done, busy, whole = {}, set(), {}                       # whole: the files a rule decided for, for the rules that need it

    def decided(i):
        """[[start, end, find, against]] for rule i, stretches side by side joined."""
        if i in done:
            return done[i]
        rule = rules[i]
        if i in busy:
            sys.exit('[ERROR] rule %s needs itself, through the rules it needs' % rule['name'])
        busy.add(i)
        inside = []
        for other in rule['needs']:
            if other not in names:
                sys.exit('[ERROR] rule %s needs rule %s, which is not among the rules read' % (rule['name'], other))
            decided(names[other])
            inside.append(whole[names[other]])
        got, before, whole[i] = [], None, []
        for k in sorted(counts[i]):                         # k: a file, or a block of addresses
            n = dict(zip(('find', 'against'), counts[i][k]))
            lo, hi = (extent[k] if rule['over'] == 'file' else span if rule['over'] == 'game'
                      else (k * rule['over'], (k + 1) * rule['over']))
            if not all(TESTS[op](n[what], than) for what, op, than in rule['when']):
                continue
            if not all(any(a <= lo and hi <= b for a, b in spans) for spans in inside):
                continue
            if whole[i] and whole[i][-1][1] == lo:
                whole[i][-1] = (whole[i][-1][0], hi)
            else:
                whole[i].append((lo, hi))
            lo, hi = shown[i].get(k, (lo, hi)) if rule['over'] == 'file' else (lo, hi)
            if before == k - 1 and got[-1][1] == lo:
                got[-1][1:] = [hi, got[-1][2] + n['find'], got[-1][3] + n['against']]
            else:
                got.append([lo, hi, n['find'], n['against']])
            before = k
        busy.discard(i)
        done[i] = got
        return got

    return [(lo, hi, rule, f, g) for i, rule in enumerate(rules) for lo, hi, f, g in decided(i)]


def bridges(found, funcs, base):
    """[(start, end, rule)], by address: the code between two stretches of scan()'s found that a rule with a `bridge` line
    answers for. Both stretches are that rule's own, no rule decided anything between them, and the code holds at least one
    function of funcs and is no bigger than either stretch nor than the rule's bridge bytes. Only stretches a rule decided
    are edges, never what this returns, so running it again changes nothing."""
    top = base & 0xE0000000
    starts = sorted(set((f[0] & 0x1FFFFFFF) | top for f in funcs if f[1] > 0))
    edges = sorted(((lo, hi, rule) for lo, hi, rule, _, _ in found if rule.get('bridge')),
                   key=lambda e: (e[0], e[1], e[2]['name']))
    out = []
    for (alo, ahi, ra), (blo, bhi, rb) in zip(edges, edges[1:]):
        size = blo - ahi
        if ra is not rb or size <= 0 or size > min(ahi - alo, bhi - blo) or size > ra['bridge']:
            continue
        if any(lo < blo and ahi < hi for lo, hi, _, _, _ in found):      # something was decided there: it shows something
            continue
        if any(ahi <= a < blo for a in starts):
            out.append((ahi, blo, ra))
    return out


def _repo(rules, start=None, end=None):
    """(scan(), bridges()) for the repo this runs in."""
    with open('BASE') as f:
        base = int(f.read().strip(), 16)
    with open('1ST_READ.BIN', 'rb') as f:
        exe = f.read()
    funcs = []
    with open('functions.txt') as f:
        for line in f:
            p = line.split()
            if len(p) >= 4 and p[0] == 'F':
                funcs.append((int(p[1], 16), int(p[2]), p[3]))
    found = scan(rules, exe, base, funcs, start, end)
    return found, bridges(found, funcs, base)


def _decided(rules, start=None, end=None):
    """scan() for the repo this runs in."""
    with open('BASE') as f:
        base = int(f.read().strip(), 16)
    with open('1ST_READ.BIN', 'rb') as f:
        exe = f.read()
    funcs = []
    with open('functions.txt') as f:
        for line in f:
            p = line.split()
            if len(p) >= 4 and p[0] == 'F':
                funcs.append((int(p[1], 16), int(p[2]), p[3]))
    return scan(rules, exe, base, funcs, start, end)


def _excludes(text):
    for o in text.split():
        compiler, slash, release = o.partition('/')
        if o.startswith('-') or not slash or not release or compiler not in compiler_scan.COMPILERS:
            raise _Bad('excludes takes <compiler>/<release> (%s), and %r is not one' % (', '.join(compiler_scan.COMPILERS), o))
    if not text.split():
        raise _Bad('excludes names no release')
    return text.split()


def included(rule):
    """What the rule includes (its `includes` line, or `says`): empty for a rule that excludes."""
    return rule.get('says') or []


def _release(option):
    """(compiler, release) of a `<compiler>/<release>` option; None for a flag or a family."""
    compiler, slash, release = option.partition('/')
    return (compiler, release) if slash and not option.startswith('-') else None


def possible(rule, date):
    """(what the rule says that can be, the releases it names that cannot: [(option, built)]) for a game of that date. A
    release built after the date is left out; a rule whose releases are all left out says nothing: it is contradicted."""
    says, out = [], []
    for option in rule['says']:
        day = compiler_scan.younger(*_release(option), date) if _release(option) else None
        if day:
            out.append((option, day))
        else:
            says.append(option)
    if out and not any(_release(o) for o in says):
        says = []
    return says, out


def left(rule, lo, hi, date, found):
    """(what the rule includes for its stretch lo-hi that can be, why nothing is left or None). Out go the releases built
    after the game's date (possible()) and those a rule of found excludes for code the stretch shares; a rule over the game
    excludes nothing for a stretch of library code (sdk.txt). A rule left with no
    release includes nothing there."""
    can, late = possible(rule, date)
    if not can:
        return [], _contradicted(late, date) if late else None
    gone = [(o, other['name']) for blo, bhi, other, _, _ in found if other.get('excludes') and blo < hi and lo < bhi
            and not (other['over'] == 'game' and compiler_scan.library(lo))       # a rule over the game: its own code only
            for o in can if o in other['excludes']]
    rest = [o for o in can if o not in set(o for o, _ in gone)]
    if gone and not any(_release(o) for o in rest):
        by = sorted(set(n for _, n in gone))
        out = sorted(set(o for o, _ in gone))
        return [], 'contradicted by %s: %s cannot have built this code' % (', '.join(by), ', '.join(out))
    return rest, None


def _contradicted(out, date):
    return 'contradicted by the date: %s, and the game is dated %s' % (
        ', '.join('%s was built %s' % o for o in out), date)


def _dates(rules, date):
    """The lines that set the game's date beside the build date of every release the rules named."""
    named = []
    for rule in rules:
        for option in rule['says']:
            if _release(option) and option not in named:
                named.append(option)
    lines = ['dated %s: the game (compiler_scan.txt); a release built after it cannot have compiled it' % date]
    for option in sorted(named):
        compiler, release = _release(option)
        day = compiler_scan.BUILT.get(release) if compiler == 'shc' else None
        when = 'after the game: not a candidate' if day and day > date else 'before the game'
        lines.append('  %-16s %s' % (option, 'built %s, %s' % (day, when) if day else 'no build date known'))
    return lines


def report(rules, start=None, end=None):
    """The lines for the repo this runs in."""
    found, between = _repo(rules, start, end)
    date = compiler_scan.dated()

    def says(rule, lo, hi):
        if rule.get('excludes'):
            return 'excludes ' + ' '.join(rule['excludes'])
        can, why = left(rule, lo, hi, date, found)
        return ' '.join(can) if can else why

    lines = ['%08x-%08x  %s  find %d against %d  %s  (from: %s)'
             % (lo, hi, rule['name'], f, g, says(rule, lo, hi), rule['from']) for lo, hi, rule, f, g in found]
    lines += ['%08x-%08x  %s  between two stretches of it  %s  (from: %s)'
              % (lo, hi, rule['name'], says(rule, lo, hi), rule['from']) for lo, hi, rule in between]
    if date and lines:
        lines += _dates([rule for _, _, rule, _, _ in found], date)
    return lines


def write_hints(rules, start=None, end=None):
    """Write each stretch the rules decide for as a hint line of compiler_scan.txt (tools/common/compiler_scan.py): the rule's
    name is the quirk, what it says are the options. The hints these rules left in an earlier run are replaced (with start and
    end, only those in that part); every other line of the file stays as it is. How many were written."""
    names = set(rule['name'] for rule in rules)

    def here(a):
        return a & 0x1FFFFFFF

    def ours(line):
        p = line.split('#')[0].split()
        if len(p) < 3 or p[0] != 'hint' or p[2] not in names:
            return False
        try:
            a = here(int(p[1], 16))
        except ValueError:
            return False
        return (start is None or a >= here(start)) and (end is None or a < here(end))

    kept = []
    if os.path.exists(compiler_scan.PATH):
        with open(compiler_scan.PATH) as f:
            kept = [line for line in f.read().splitlines() if not ours(line)]
    found, between = _repo(rules, start, end)
    date = compiler_scan.dated()

    def can(rule, lo, hi):                                  # a rule the date or another rule contradicts writes no hint
        return left(rule, lo, hi, date, found)[0]

    hints = ['hint %08x %s %s    # to %08x: find %d, against %d' % (lo, rule['name'], ' '.join(can(rule, lo, hi)), hi, f, g)
             for lo, hi, rule, f, g in sorted(found, key=lambda r: (r[0], r[2]['name'])) if can(rule, lo, hi)]
    hints += ['hint %08x %s %s    # to %08x: between two stretches of it' % (lo, rule['name'], ' '.join(can(rule, lo, hi)), hi)
              for lo, hi, rule in between if can(rule, lo, hi)]
    if hints or os.path.exists(compiler_scan.PATH):            # a file with nothing left in it stays, empty
        with open(compiler_scan.PATH, 'w') as f:
            f.write(''.join(line + '\n' for line in kept + hints))
    return len(hints)


def main(args):
    write = '--write' in args
    args = [a for a in args if a != '--write']
    if len(args) not in (1, 3):
        sys.exit(__doc__)
    part = [int(x, 16) for x in args[1:]]
    rules = load(args[0])
    if write:
        print('%d hints written to %s' % (write_hints(rules, *part), compiler_scan.PATH))
        return
    lines = report(rules, *part)
    print('\n'.join(lines) if lines else 'no rule decides anywhere')


if __name__ == '__main__':
    main(sys.argv[1:])
