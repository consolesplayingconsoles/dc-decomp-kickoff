"""Which compiler built a part of the game, for the tools that compile: compiler_scan.txt in the repo, one address range per
line, and a C unit's own header. Stdlib only.

    <start hex> <end hex> <compiler> <release> [options]     # how it is known

    compiler   shc (Hitachi's) or codewarrior (Metrowerks')
    release    the compiler's release, as its folder is named: 5.1r13, 5.0r26, r9
    options    what that range was compiled with on top of the build's own flags, in the order written

A range holds its start and not its end, in either mirror of the same RAM (0C... or 8C...). A range may sit inside another:
the narrowest range around an address answers for it, so a file starts as one wide range and gets narrower ones as more is
known. Two ranges that cross without one being inside the other, and the same range twice, are refused. For example:
    8c010000 8c300000 shc 5.1r08           # the game
    8c2b9000 8c2ba000 shc 5.0r26           # one library's file, inside it
    8c2d0000 8c2e0000 shc 5.1r13 -speed    # a library built for speed

The repo's defaults are what everything else is compiled with: all that no range and no unit header speaks for. Which
compiler built a game is a fact of the game, so its repo says it, once for the game's own code and once for the library
code (the C under sdk/ and the addresses sdk.txt lists, which never take the game's default). No compiler is assumed: C
of a kind whose default is not defined ends the run, saying so:
    default game <compiler> <release> [options]     # how it is known
    default sdk <compiler> <release> [options]
For example:
    default game codewarrior r9            # the game's code
    default sdk shc 5.1r13                 # the libraries; the ranges below are the files another release built

The game's date, when the repo states it, on a line of its own: the date in the disc's header, or an earlier one a dated
prototype of the same code gives:
    dated <YYYY-MM-DD>                     # how it is known
A compiler cannot have built a game it is younger than. Each SHC release has the day it was built (shc-releases.tsv): a
default or a range naming a release built after the game's date ends the run, with both dates. Nothing else is decided by
the date: a release built before it stays the repo's to name, as does one the table has no build date for.

An overlay (overlays/<name>/, tools/overlay/README.md) is compiled in its own folder. A compiler_scan.txt there holds its
ranges, and a default of its own when it has one. A default it does not state is the repo's, from the root's file; the
root's ranges are addresses of the main executable and never speak for an overlay.

A hint is a place worth a look, not an answer: an address that shows a compiler's habit, with what it points to.
    hint <address hex> <quirk> <option> [<option> ...]     # note

    quirk      a name for what was seen there
    option     <compiler>/<release>, a compiler alone (its family: no release is named) or a flag (-...), one or more:
               what could have produced it. Several releases are a list of candidates
For example:
    hint 8c2b97fc small-integer-from-pool codewarrior/r9   # a small integer loaded with mov.l

A C unit says it in its first line, beside its range, which wins over the file:
    /* @unit 0C010000-0C010040 @shc 5.1r11 */
The header's other options stay the build's to read (tools/1-2-baseline/units.py): the entry of a header has none.

    entry(address, cfile)   {'compiler', 'release', 'options', 'from'} of the unit's header when it has @shc, else of the
                            narrowest range the address is in; None when neither says: the repo's one compiler and flags, as
                            without this file
    ranges()                [(start, end, entry)] of compiler_scan.txt in address order, in the 0C mirror; [] with no file
    hints(start, end)       [(address, {'quirk', 'options', 'note', 'from'})] in address order, all of them or those in a
                            stretch; a hint never changes what entry() answers

What to compile a piece of C with is one answer for every tool that compiles, the build, the comparer and the equivalence
check:

    candidates(address, cfile, defaults)
                            [{'compiler', 'release', 'flags', 'from'}], what to try in order. release None is the repo's
                            own compiler; flags are defaults (the build's own flags) with the speaker's options laid over
    settled(cfile, defaults)
                            the one of them a unit is built and checked with: the header's, else the range's around the
                            unit's start, else the repo's default for its kind of code (default game|sdk <compiler>
                            <release>); with none defined the run ends. Never a hint's: a guess orders what to try, it settles nothing.
                            A file with no @unit line answers by the ranges its functions are in (functions.txt); functions
                            of more than one compiler end the run: the file must pick one compiler or be split
    by_compiler(names, cfile)
                            [[names]] grouped by the compiler that built each: one C file per group
    merge(flags, options, whose)
                            flags with options laid over them

    release_of(program)     the release a compiler program says it is in its own text (`Ver. 5.1(Release11)`: 5.1r11); None
                            when it does not say
    compilers(sdk)          [(release, folder)] of every shc.exe under an SDK folder
    place(release, sdk, own)
                            the folder of the compiler to run. own is the folder of the repo's tools: its compiler when no
                            release is named, or the one named is the release it says it is. Else the release's folder in
                            DC_SDK_ROOT (environment or .env: one folder that holds every release, each as
                            shc-v<release>, shc-v<release>-dl or katana-r9-shc-v<release>), else the compiler under sdk
                            that says it is that release; when none does, the run ends and names those that are there
    verified(folder, release)
                            SHC is a driver: shc.exe runs the compiler's passes beside it. A release of shc-releases.tsv,
                            beside this file, is its shc.exe and its passes by their SHA-256; a folder that says it is one
                            and holds other bytes ends the run. A release the table does not have is taken at its word

    python3 tools/common/compiler_scan.py --unit <file.c> <flags file> <sdk> <own>
                            settled() and place() for build.sh, on two lines: the folder of the compiler, then the flags,
                            without the flags file's -include (the build writes its own)

Who speaks, the first that does:
    the unit's header       when it names a release (`@shc <release>`) or a compiler option: the
                            one candidate. Its data pieces (@data ...) and its + words are the build's, not the compiler's
    a range                 the narrowest around the address: the one candidate
    the hints               a guess, so it is tried first and the default after it. A hint answers from its address to the
                            end its note starts with (`# to <end hex>`, as tools/1-2-baseline/compiler_rules.py writes it),
                            or for its own address alone. The flags of every hint there join; releases are tried in the
                            order written. A family alone (`shc`, `codewarrior`) names nothing to compile with
    nobody                  the default alone

The flags the compiler is run with are the build's own, then the unit's options, as SHC takes them (FrescoFlacko's rules,
from the Power Stone, Power Stone 2 and SoulCalibur matching decomps):
    -speed                  leaves -size out
    -nosize, -fpu=mixed     leave -size, -fpu=single out and are not passed: they name the compiler's own mode with no option
    -round=zero             leaves -round=nearest out
    -cpu=sh3                leaves out what only the SH-4 takes: -cpu=sh4, -fpu=single, -division=cpu, -round=nearest
    -extra=...              the compiler keeps only the last one: a unit's replaces the build's, and a unit that wants two
                            bits writes them as one (`a=400` and `a=800`: `a=c00`). -noextra leaves every one out
    another value           goes after the build's (`-fpu=double`, `-optimize=0`): the compiler takes the last
    a release               is not given an option it does not take (the rejects of its row in shc-releases.tsv)
Nothing is written twice. Two options of one speaker that contradict each other are refused. The flags of several hints are
joined first, `-extra=a=` values as the bits they are.
"""
import hashlib
import os
import re
import sys

PATH = 'compiler_scan.txt'
COMPILERS = ('shc', 'codewarrior')
KINDS = ('game', 'sdk')                 # the two kinds of code a repo states a default for
HEAD = re.compile(r'\s*/\*\s*@unit\b.*?\s@shc\s+(\S+).*\*/')


_KEPT = {}


def _kept(path, read):
    """read() of a file of the repo, done once for the file as it is: a build asks about every function of every file. A
    file that changed (its time or its size) or that is another repo's is read again."""
    try:
        s = os.stat(path)
        key = (os.path.abspath(path), s.st_mtime_ns, s.st_size)
    except OSError:
        key = (os.path.abspath(path), None, None)
    if _KEPT.get(path, (None,))[0] != key:
        _KEPT[path] = (key, read())
    return _KEPT[path][1]


def _mirror(a):
    """The address in the 0C mirror when it is RAM (the cached, uncached and plain addresses of the same word)."""
    p = a & 0x1FFFFFFF
    return 0x0C000000 | p if 0x0C000000 <= p < 0x0D000000 else a


def _lines(path):
    """(where, words, note) of each line of a compiler_scan.txt that says something; none when there is no file."""
    if not os.path.exists(path):
        return
    with open(path) as fp:
        for n, line in enumerate(fp, 1):
            text, _, note = line.partition('#')
            if text.split():
                yield '%s line %d' % (path, n), text.split(), note.strip(), line.strip()


def _number(where):
    return int(where.rsplit(' ', 1)[1])


def _range(where, p, line):
    try:
        start, end = _mirror(int(p[0], 16)), _mirror(int(p[1], 16))
        compiler, release = p[2], p[3]
    except (ValueError, IndexError):
        sys.exit('[ERROR] %s: want <start hex> <end hex> <compiler> <release> [options], got: %s' % (where, line))
    if compiler not in COMPILERS:
        sys.exit('[ERROR] %s: compiler "%s" is none of: %s' % (where, compiler, ', '.join(COMPILERS)))
    if end <= start:
        sys.exit('[ERROR] %s: the range ends at or before its start: %s' % (where, line))
    return start, end, {'compiler': compiler, 'release': release, 'options': p[4:], 'from': where}


def _default(where, p, line):
    if len(p) < 4 or p[1] not in KINDS:
        sys.exit('[ERROR] %s: want default game|sdk <compiler> <release> [options], got: %s' % (where, line))
    if p[2] not in COMPILERS:
        sys.exit('[ERROR] %s: compiler "%s" is none of: %s' % (where, p[2], ', '.join(COMPILERS)))
    return p[1], {'compiler': p[2], 'release': p[3], 'options': p[4:], 'from': where}


def _hint(where, p, note, line):
    try:
        address = _mirror(int(p[1], 16))
        quirk, options = p[2], p[3:]
    except (ValueError, IndexError):
        sys.exit('[ERROR] %s: want hint <address hex> <quirk> <option> [<option> ...], got: %s' % (where, line))
    if not options:
        sys.exit('[ERROR] %s: a hint with no option: %s' % (where, line))
    for o in options:
        if o.startswith('-') or o in COMPILERS:
            continue
        compiler, slash, release = o.partition('/')
        if not slash or not release:
            sys.exit('[ERROR] %s: option "%s" is neither <compiler>/<release> nor a flag (-...)' % (where, o))
        if compiler not in COMPILERS:
            sys.exit('[ERROR] %s: compiler "%s" is none of: %s' % (where, compiler, ', '.join(COMPILERS)))
    return address, {'quirk': quirk, 'options': options, 'note': note, 'from': where}


DATE = re.compile(r'^\d{4}-\d{2}-\d{2}$')


def dated(path=PATH):
    """The game's date, YYYY-MM-DD: the `dated` line of compiler_scan.txt. None when the repo states none."""
    found = None
    for where, p, note, line in _lines(path):
        if p[0] != 'dated':
            continue
        if len(p) != 2 or not DATE.match(p[1]):
            sys.exit('[ERROR] %s: want dated <YYYY-MM-DD>, got: %s' % (where, line))
        if found:
            sys.exit('[ERROR] %s: the game\'s date is already stated at %s' % (where, found[0]))
        found = where, p[1]
    return found[1] if found else None


def younger(compiler, release, date):
    """The day a release was built when that is after date, else None: a compiler cannot have built a game it is younger
    than. None too with no date, and for a release the table has no build date for: nothing is known against it."""
    day = BUILT.get(release) if compiler == 'shc' else None
    return day if date and day and day > date else None


def _possible(said, date):
    """A default or a range as it is, unless its release was built after the game's date: that ends the run."""
    day = younger(said['compiler'], said['release'], date)
    if day:
        sys.exit('[ERROR] %s: %s %s was built on %s, after the game\'s date, %s (the dated line): it cannot have compiled '
                 'this game' % (said['from'], said['compiler'], said['release'], day, date))
    return said


def _read(path=PATH):
    return _kept(path, lambda: _read_file(path))


def _read_file(path):
    """(ranges, hints, defaults) of a compiler_scan.txt, every line checked: an [ERROR] exit names the line that cannot be read,
    a range that crosses another, a range written twice and a second default of a kind. defaults: {kind: entry}, of the
    kinds (game, sdk) a line states."""
    rs, hs, own = [], [], {}
    date = dated(path)
    for where, p, note, line in _lines(path):
        if p[0] == 'dated':
            continue
        if p[0] == 'default':
            kind, said = _default(where, p, line)
            _possible(said, date)
            if kind in own:
                sys.exit('[ERROR] %s: the default of the %s code is already stated at %s' % (where, kind, own[kind]['from']))
            own[kind] = said
        elif p[0] == 'hint':
            hs.append(_hint(where, p, note, line))
        else:
            rs.append(_range(where, p, line))
            _possible(rs[-1][2], date)
    rs.sort(key=lambda r: (r[0], -r[1]))
    around = []                                     # the ranges the one being read is inside, widest first
    for r in rs:
        while around and around[-1][1] <= r[0]:
            around.pop()
        if around:
            a = around[-1]
            first, second = sorted((a[2]['from'], r[2]['from']), key=_number)
            if (a[0], a[1]) == (r[0], r[1]):
                sys.exit('[ERROR] %s is the same range as %s: %08X-%08X' % (second, first, r[0], r[1]))
            if r[1] > a[1]:
                sys.exit('[ERROR] %s overlaps %s without being inside it: %08X-%08X and %08X-%08X'
                         % (second, first, r[0], r[1], a[0], a[1]))
        around.append(r)
    hs.sort(key=lambda h: (h[0], _number(h[1]['from'])))
    return rs, hs, own


def ranges():
    """[(start, end, entry)] of compiler_scan.txt in address order, a range before the ones inside it; [] with no file."""
    return _read()[0]


def hints(start=None, end=None):
    """[(address, {'quirk', 'options', 'note', 'from'})] of compiler_scan.txt in address order; with start and end, those
    from start up to and not including end."""
    out = _read()[1]
    if start is not None:
        out = [h for h in out if _mirror(start) <= h[0]]
    if end is not None:
        out = [h for h in out if h[0] < _mirror(end)]
    return out


def default(kind):
    """The repo's default for a kind of code (game, sdk), {'compiler', 'release', 'options', 'from'}; None when no line of
    compiler_scan.txt states it. In an overlay's folder, one its own file does not state is the one of the repo's root."""
    own = _read()[2].get(kind)
    if own is None and _in_overlay():
        own = _read('../../' + PATH)[2].get(kind)
    return own


def _in_overlay():
    """True when the current folder is an overlay's: overlays/<name>/ of a repo that lists its overlays."""
    return os.path.basename(os.path.dirname(os.getcwd())) == 'overlays' and os.path.exists('../../overlays.tsv')


def library(address=None, cfile=None):
    """True for library code: a C file under the repo's sdk/ folder, or an address sdk.txt lists (inside a `range` line, or
    the address of a `func` line)."""
    if cfile is not None:
        rel = os.path.relpath(os.path.abspath(cfile), os.getcwd()).replace(os.sep, '/')
        if rel.split('/')[0] == 'sdk':
            return True
    if address is not None:
        a = _mirror(address)
        spans, single = _kept('sdk.txt', _library_code)
        return a in single or any(start <= a < end for start, end in spans)
    return False


def _library_code():
    """([(start, end)] of the `range` lines, {address} of the `func` lines) of sdk.txt, in the 0C mirror; empty with no file."""
    spans, single = [], set()
    if os.path.exists('sdk.txt'):
        with open('sdk.txt', errors='replace') as fp:
            for line in fp:
                p = line.split('#')[0].split()
                try:
                    if len(p) >= 3 and p[0] == 'range':
                        spans.append((_mirror(int(p[1], 16)), _mirror(int(p[2], 16))))
                    elif len(p) >= 2 and p[0] == 'func':
                        single.add(_mirror(int(p[1], 16)))
                except ValueError:
                    pass
    return spans, single


def _last(defaults, kind='game'):
    """What is compiled with when nothing else speaks: the repo's default for that kind of code. A repo that does not define
    it ends the run: no compiler is assumed. Another compiler than SHC takes its own options and none of the build's."""
    own = default(kind)
    if own is None:
        sys.exit('[ERROR] %s: the default compiler of the %s code is not defined (default %s <compiler> <release>)'
                 % (PATH, kind, kind))
    if own['compiler'] != 'shc':
        return {'compiler': own['compiler'], 'release': own['release'], 'flags': list(own['options']), 'from': own['from']}
    return {'compiler': 'shc', 'release': own['release'],
            'flags': merge(defaults, own['options'], own['from'], own['release']), 'from': own['from']}


def entry(address=None, cfile=None):
    """The entry of the unit's header when it names a release (@shc), else of the narrowest range the address is in; None
    when neither says."""
    if cfile is not None and os.path.exists(cfile):
        with open(cfile, errors='replace') as fp:
            m = HEAD.match(fp.readline())
        if m:
            return {'compiler': 'shc', 'release': m.group(1), 'options': [], 'from': cfile}
    if address is not None:
        a = _mirror(address)
        inside = [(end - start, e) for start, end, e in ranges() if start <= a < end]
        if inside:
            return min(inside, key=lambda r: r[0])[1]
    return None


ADD_UP = ('include', 'define')
TO = re.compile(r'to\s+([0-9A-Fa-f]{8})\b')
UNIT = re.compile(r'\s*/\*\s*@unit\s+\S+\s*(.*?)\s*\*/')


def _key(option):
    """What an option is about: its name without the value and without `no`; size and speed are one subject."""
    name = option.lstrip('-').split('=')[0]
    if name.startswith('no') and len(name) > 2:
        name = name[2:]
    return 'size' if name in ('size', 'speed') else name


def _bits(option):
    """The bits of -extra=a=<hex>, None for any other option."""
    m = re.match(r'-extra=a=([0-9A-Fa-f]+)$', option)
    return int(m.group(1), 16) if m else None


def _lay(flags, option):
    """flags (changed in place) with one option laid over them."""
    key = _key(option)
    if key in ADD_UP:
        if option not in flags:
            flags.append(option)
        return
    for i, flag in enumerate(flags):
        if _key(flag) == key:
            both = _bits(flag), _bits(option)
            flags[i] = '-extra=a=%x' % (both[0] | both[1]) if None not in both else option
            return
    flags.append(option)


def merge(flags, options, whose, release=None):
    """The flags the compiler is run with: flags (the build's own), then options (a unit's, a range's), as SHC takes them for
    this release. Two of the options that contradict each other end the run: the message names both and whose they are."""
    said = {}
    for o in options:
        key = _key(o)
        other = said.setdefault(key, o)
        if key not in ADD_UP and other != o:
            sys.exit('[ERROR] %s: options %s and %s contradict each other' % (whose, other, o))
    both = list(flags) + list(options)
    extras = [f for f in both if f.startswith('-extra=')]
    out = []
    for f in both:
        if '-cpu=sh3' in both and f in ('-cpu=sh4', '-fpu=single', '-division=cpu', '-round=nearest'):
            continue
        if any(f == r or (r.endswith('=') and f.startswith(r)) for r in RELEASES.get(release, ('', '', '', (), ()))[4]):
            continue
        if '-fpu=mixed' in both and f in ('-fpu=single', '-fpu=mixed'):
            continue
        if '-nosize' in both and f in ('-size', '-nosize'):
            continue
        if '-speed' in both and f == '-size':
            continue
        if '-round=zero' in both and f == '-round=nearest':
            continue
        if f == '-noextra' or (f.startswith('-extra=') and ('-noextra' in both or f is not extras[-1])):
            continue
        if f not in out:
            out.append(f)
    return out


def _header(cfile):
    """(release or None, [compiler options]) of a C unit's first line; (None, []) when it says nothing about the compile."""
    if cfile is None or not os.path.exists(cfile):
        return None, []
    with open(cfile, errors='replace') as fp:
        m = UNIT.match(fp.readline())
    release, options = None, []
    words = iter(m.group(1).split() if m else [])
    for w in words:
        if w == '@shc':
            release = next(words, None)
            if release is None or release[0] in '-+@':
                sys.exit('[ERROR] %s: @shc names no release (@shc 5.1r11)' % cfile)
        elif w.startswith('@'):
            next(words, None)                       # a data piece and its range: the build's
        elif not w.startswith('+'):
            options.append(w)
    return release, options


def candidates(address=None, cfile=None, defaults=(), guesses=True):
    """[{'compiler', 'release', 'flags', 'from'}]: what to compile the C at address (the unit cfile) with, in the order to try.
    Without guesses, the hints are not read."""
    defaults = list(defaults)
    release, options = _header(cfile)
    kind = 'sdk' if library(address, cfile) else 'game'
    if release:
        return [{'compiler': 'shc', 'release': release, 'flags': merge(defaults, options, cfile, release), 'from': cfile}]
    if options:                                     # options and no release: the default's compiler, the header's options over it
        base = entry(address) if address is not None else None
        if not base or base['compiler'] == 'shc':   # a range of another compiler is never swapped for SHC
            base = default(kind) or _last(defaults, kind)
        if base['compiler'] != 'shc':
            return [{'compiler': base['compiler'], 'release': base['release'], 'flags': list(base['options']) + options, 'from': cfile}]
        return [{'compiler': 'shc', 'release': base['release'],
                 'flags': merge(merge(defaults, base['options'], base['from'], base['release']), options, cfile, base['release']),
                 'from': cfile}]
    if address is None:
        return [_last(defaults, kind)]
    e = entry(address)
    if e:
        if e['compiler'] != 'shc':                  # another compiler is never swapped for SHC: its release, its own options
            return [{'compiler': e['compiler'], 'release': e['release'], 'flags': list(e['options']), 'from': e['from']}]
        return [{'compiler': 'shc', 'release': e['release'],
                 'flags': merge(defaults, e['options'], e['from'], e['release']), 'from': e['from']}]
    a = _mirror(address)
    joined, releases, who = [], None, []
    for at, h in hints() if guesses else []:
        m = TO.match(h['note'])
        if not (at <= a < _mirror(int(m.group(1), 16)) if m else at == a):
            continue
        mine = [o for o in h['options'] if o.startswith('-')]
        named = [o.split('/')[1] for o in h['options'] if o.startswith('shc/')]
        if not mine and not named:
            continue
        who.append(h['from'])
        for o in mine:                              # a guess never stops a run: the later hint's flag stands
            _lay(joined, o)
        if named:
            both = [r for r in releases if r in named] if releases else named
            releases = both or releases + [r for r in named if r not in releases]
    last = _last(defaults, kind)                    # asked only when no header and no range speaks: it must be defined then
    if not who:
        return [last]
    out = [{'compiler': 'shc', 'release': r, 'flags': merge(defaults, joined, 'hints', r), 'from': ', '.join(who)}
           for r in releases or [last['release']]]
    return out if (last['release'], last['flags']) in [(c['release'], c['flags']) for c in out] else out + [last]


def _addresses():
    """{name: address} of the game's functions (functions.txt); {} with no file."""
    return _kept('functions.txt', _functions)


def _functions():
    out = {}
    if os.path.exists('functions.txt'):
        with open('functions.txt', errors='replace') as fp:
            for line in fp:
                p = line.split()
                if len(p) >= 4 and p[0] == 'F':
                    try:
                        out[p[3]] = int(p[1], 16)
                    except ValueError:
                        pass
    return out


TEXT = re.compile(r'/\*.*?\*/|//[^\n]*|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'', re.S)      # a comment, a string, a character
HEADED = re.compile(r'(\w+)\s*\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)\s*$')


def defined(text):
    """The names of the functions C text defines, in order: each body at the top level whose head ends in `name(...)`. The
    return type may be on the line before and a parameter may be a pointer to a function; a declaration, a call, a table
    and a typedef are not definitions."""
    clean = TEXT.sub(lambda m: ' ' if m.group(0)[0] == '/' else '0', text)
    clean = re.sub(r'(?m)^[ \t]*#(?:[^\n\\]|\\.|\\\n)*', ' ', clean)
    out, depth, seg = [], 0, 0
    for i, c in enumerate(clean):
        if c == '{':
            if depth == 0:
                head = clean[seg:i]
                m = HEADED.search(head)
                if m and '=' not in head and not re.match(r'\s*typedef\b', head):
                    out.append(m.group(1))
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                seg = i + 1
        elif c == ';' and depth == 0:
            seg = i + 1
    return out


def _said(address, cfile, defaults):
    """(what the function at address is compiled with, those words for a person: `shc 5.1r13 -fpu=double`)."""
    answer = candidates(address, cfile, defaults, guesses=False)[0]
    e = (entry(address) if address is not None else None) or default('sdk' if library(address, cfile) else 'game')
    words = [answer['compiler'], answer['release']] + list(e['options'] if e else [])
    return answer, ' '.join(words)


def by_compiler(names, cfile=None, defaults=()):
    """[[names]]: the functions grouped by the compiler and options that built each (the range its address is in, else the
    default), groups and names in the order given. A tool about to write functions to C files writes one file per group:
    a file is compiled by one compiler. cfile is where they would go (a file under sdk/ is library code)."""
    at, out = _addresses(), {}
    for n in names:
        words = _said(at.get(n), cfile, defaults)[1]      # as written: -nosize shows only over the build's own flags
        out.setdefault(words, []).append(n)
    return list(out.values())


def plain(cfile, defaults=()):
    """True when the C file is compiled as its kind's default says, with nothing of its own: what may share a compile with the
    other plain files of its kind (the build from C merges them)."""
    mine = settled(cfile, defaults)
    usual = _last(list(defaults), 'sdk' if library(None, cfile) else 'game')
    return (mine['compiler'], mine['release'], list(mine['flags'])) == (usual['compiler'], usual['release'], list(usual['flags']))


def settled(cfile, defaults=()):
    """{'compiler', 'release', 'flags', 'from'}: what the C file cfile is built and checked with. A unit answers by its header
    and the range around its start. A file with no @unit line answers by its functions: the compiler of the ranges the
    functions it defines are in (functions.txt gives their addresses; a function it does not list is not asked about).
    Functions of more than one compiler end the run: which compiler built a function is a fact of the game, a file is
    compiled by one, and no tool picks for the file or splits it."""
    start = None
    if cfile is not None and os.path.exists(cfile):
        with open(cfile, errors='replace') as fp:
            text = fp.read()
        m = re.match(r'\s*/\*\s*@unit\s+([0-9A-Fa-f]{8})-', text.split('\n', 1)[0])
        start = int(m.group(1), 16) if m else None
        if start is None and (ranges() or _read()[2]):       # a repo that says nothing has one answer for every function
            at, found = _addresses(), {}
            for n in defined(text):
                if n in at:
                    answer, words = _said(at[n], cfile, list(defaults))
                    key = answer['compiler'], answer['release'], tuple(answer['flags'])
                    found.setdefault(key, (answer, words, []))[2].append(n)
            if len(found) > 1:
                sys.exit('[ERROR] %s: its functions were built by more than one compiler (compiler_scan.txt), and a file is '
                         'compiled by one:\n%s\nThe file must pick one compiler or be split: the tools do neither.'
                         % (cfile, '\n'.join('  %s: %s' % (words, ', '.join(ns)) for _, words, ns in found.values())))
            if found:
                return list(found.values())[0][0]
    return candidates(start, cfile, defaults, guesses=False)[0]


SAYS = re.compile(br'Ver\. *(\d+\.\d+)[^()\x00]{0,8}\(Release *(\d+)\)')


def release_of(program):
    """The release a compiler program says it is in its own text, as the tools write it (5.1r11); None when it does not say."""
    try:
        with open(program, 'rb') as fp:
            m = SAYS.search(fp.read())
    except OSError:
        return None
    return '%sr%02d' % (m.group(1).decode(), int(m.group(2))) if m else None


def _shc(folder):
    """The compiler program in a folder, whatever the case of its name; None when it has none."""
    try:
        return next((os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.lower() == 'shc.exe'), None)
    except OSError:
        return None


def compilers(sdk):
    """[(release or None, folder)] of every shc.exe under sdk."""
    return [(release_of(_shc(folder)), folder) for folder, _, files in os.walk(sdk) if any(f.lower() == 'shc.exe' for f in files)]


PASSES = ('shcasm', 'shcfrt', 'shcgen', 'shcmdl', 'shcpep', 'shcpp', 'shcppfrt', 'shcprep', 'shcprm', 'shctil')
TABLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shc-releases.tsv')


def releases(path=TABLE):
    """{release: (what it says it is, SHA-256 of shc.exe, SHA-256 of its passes, the passes it ships without, the options
    it does not take)} of the table at path: one row per release, tab-separated, `-` for none."""
    out = {}
    with open(path) as fp:
        for line in fp:
            if line.strip() and not line.startswith('#'):
                release, text, driver, passes, without, rejects = line.rstrip('\n').split('\t')[:6]
                out[release] = (text, driver, passes, *(tuple(w for w in x.split(',') if w != '-') for x in (without, rejects)))
    return out


def built(path=TABLE):
    """{release: the day its driver was built, YYYY-MM-DD} of the table at path; a release whose row has none is not in it."""
    out = {}
    with open(path) as fp:
        for line in fp:
            p = line.rstrip('\n').split('\t')
            if line.strip() and not line.startswith('#') and len(p) > 6 and p[6] != '-':
                out[p[0]] = p[6]
    return out


RELEASES = releases()
BUILT = built()
NAMED = ('shc-v%s', 'shc-v%s-dl', 'katana-r9-shc-v%s')
SUBS = ('bin', os.path.join('utils', 'compiler', 'Shc', 'bin'), '')


def sdk_root():
    """DC_SDK_ROOT, the folder that holds every release, from the environment, else from .env; None when neither has it."""
    if os.environ.get('DC_SDK_ROOT'):
        return os.environ['DC_SDK_ROOT']
    if os.path.exists('.env'):
        with open('.env') as fp:
            m = re.search(r'^(?:export\s+)?DC_SDK_ROOT=["\']?([^"\'\n]+)', fp.read(), re.M)
        if m:
            return os.path.expandvars(os.path.expanduser(m.group(1)))
    return None


def _sha(path):
    with open(path, 'rb') as fp:
        return hashlib.sha256(fp.read()).hexdigest()


def passes_digest(folder, release):
    """SHA-256 of the `<pass>.exe <sha256>` lines of the compiler passes in folder, those the release ships."""
    names = {f.lower(): f for f in os.listdir(folder)}
    rows = []
    for name in PASSES:
        if name not in RELEASES.get(release, ('', '', '', ()))[3]:
            mine = name + '.exe'
            rows.append('%s %s\n' % (mine, _sha(os.path.join(folder, names[mine])) if mine in names else 'missing'))
    return hashlib.sha256(''.join(rows).encode()).hexdigest()


def verified(folder, release):
    """folder, when its compiler is the release's own bytes or the release is not one of RELEASES; else the run ends."""
    if release in RELEASES:
        driver, passes = RELEASES[release][1:3]
        if _sha(_shc(folder)) != driver:
            sys.exit('[ERROR] %s says it is SHC %s and is not that release\'s shc.exe (SHA-256)' % (_shc(folder), release))
        if passes_digest(folder, release) != passes:
            sys.exit('[ERROR] %s holds an shc.exe of SHC %s beside compiler passes that are not that release\'s (SHA-256)'
                     % (folder, release))
    return folder


def place(release, sdk, own, root=None):
    """The folder of the compiler to run for a release: own (the repo's tools) when none is named or its compiler says it is
    that release, else the release's folder in root (DC_SDK_ROOT when not given), else the compiler under sdk that says it is.
    None there ends the run, naming the releases that are. A release of RELEASES is checked by its bytes (verified)."""
    if release is None:
        return own
    if release_of(_shc(own) or '') == release:
        return verified(own, release)
    root = sdk_root() if root is None else root
    for base in (root, sdk):
        for folder in [os.path.join(base, name % release, sub) for name in NAMED for sub in SUBS] if base else []:
            if release_of(_shc(folder) or '') == release:
                return verified(os.path.normpath(folder), release)
    found = compilers(sdk)
    for r, folder in found:
        if r == release:
            return verified(folder, release)
    sys.exit('[ERROR] SHC %s is asked for and is not there: not in DC_SDK_ROOT (%s), not under %s (there: %s)'
             % (release, root or 'not set', sdk,
                ', '.join(sorted(set(r for r, _ in found if r))) or 'no compiler that says its release'))


def codewarrior(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'codewarrior-releases.tsv')):
    """{release: (kind, program, SHA-256)} of the table at path: one row per CodeWarrior the Katana SDK brings."""
    out = {}
    with open(path) as fp:
        for line in fp:
            if line.strip() and not line.startswith('#'):
                release, kind, program, sha = line.rstrip('\n').split('\t')
                out[release] = (kind, program, sha)
    return out


CODEWARRIOR = codewarrior()
# CodeWarrior's own, before a range's
CODEWARRIOR_FLAGS = '-lang c -Cpp_exceptions off -O4 -proc SH4 -endian little -mw_fp hard'
# a plugin's: the wrapper takes no processor, byte order or floating point
CODEWARRIOR_PLUGIN_FLAGS = '-lang c -Cpp_exceptions off -O4'
# A release whose compiler is a plugin of the CodeWarrior program is run by mwccwrap, which the tools image builds
# (tools/tools-image/mwccwrap). WRAPPER is how a shell step names it; MWCCWRAP says where another one is.
WRAPPER = '${MWCCWRAP:-/opt/mwccwrap/mwccwrap.exe}'
PLUGIN_C = ['-pragma', 'cplusplus off']      # as a shell step writes it: -pragma "cplusplus off"
WRAPPER_CHECK = ('[ -f "%s" ] || { echo "[ERROR] this unit is compiled by a CodeWarrior plugin, which mwccwrap runs, '
                 'and mwccwrap is not at %s: the tools image builds it (docker rmi dc-tools, and it is built again), '
                 'or MWCCWRAP says where it is"; exit 1; };'
                 % (WRAPPER, WRAPPER))


def wrapper():
    """Where mwccwrap is, for a tool that runs it itself."""
    return os.environ.get('MWCCWRAP') or '/opt/mwccwrap/mwccwrap.exe'


def codewarrior_flags(release):
    """CodeWarrior's own options for a release, before a range's: a plugin's or the command-line program's."""
    return CODEWARRIOR_PLUGIN_FLAGS if CODEWARRIOR.get(release, ('driver',))[0] == 'plugin' else CODEWARRIOR_FLAGS


def codewarrior_words(release, program):
    """What is run to compile with a CodeWarrior release, up to the range's options (program: where its file is): the program
    itself, or the wrapper given the plugin. A plugin is told the language outright (PLUGIN_C): it takes C or C++ from the
    file's name as the CodeWarrior program hands it over, and the wrapper hands the name over in another form, so a file
    with a short name was compiled as C++."""
    if CODEWARRIOR.get(release, ('driver',))[0] == 'plugin':
        return [WRAPPER, '-dll', program] + PLUGIN_C + CODEWARRIOR_PLUGIN_FLAGS.split()
    return [program] + CODEWARRIOR_FLAGS.split()


def _same_name(a, b):
    return a.lower().replace('_', ' ') == b.lower().replace('_', ' ')


def place_codewarrior(release, sdk, root=None, table=None):
    """The program of a CodeWarrior release: the file of its name and its bytes under the folder of releases (root, DC_SDK_ROOT
    when not given) or under sdk. CodeWarrior comes with the SDK the user supplies. None there ends the run by name: a compiler
    is never replaced by another."""
    table = CODEWARRIOR if table is None else table
    if release not in table:
        sys.exit('[ERROR] CodeWarrior %s is asked for and is none of the releases known: %s' % (release, ', '.join(sorted(table))))
    _, program, sha = table[release]
    root = sdk_root() if root is None else root
    others = []
    for base in (root, sdk):
        for folder, _, files in sorted(os.walk(base)) if base and os.path.isdir(base) else []:
            for f in sorted(files):
                if _same_name(f, program):
                    if _sha(os.path.join(folder, f)) == sha:
                        return os.path.join(folder, f)
                    others.append(os.path.join(folder, f))
    sys.exit('[ERROR] CodeWarrior %s (%s) is asked for and is not there: not in DC_SDK_ROOT (%s), not under %s%s'
             % (release, program, root or 'not set', sdk,
                ' (a file of that name with other bytes: %s)' % ', '.join(others) if others else ''))


def unit_answer(said, sdk, own, program=None):
    """The two lines build.sh reads for a unit (said: settled): the folder of its SHC and its flags; or, for a unit in a
    CodeWarrior range, `cw:` and CodeWarrior's program (found in the SDK when not given) and CodeWarrior's own options with
    the range's after them; `cwp:` and the plugin for a release whose compiler is one."""
    if said['compiler'] == 'codewarrior':
        plugin = CODEWARRIOR.get(said['release'], ('driver',))[0] == 'plugin'
        return '%s:%s\n%s' % ('cwp' if plugin else 'cw', program or place_codewarrior(said['release'], sdk),
                              ' '.join(codewarrior_flags(said['release']).split() + said['flags']))
    return '%s\n%s' % (place(said['release'], sdk, own), ' '.join(said['flags']))


if __name__ == '__main__':
    if len(sys.argv) != 6 or sys.argv[1] != '--unit':
        sys.exit(__doc__)
    with open(sys.argv[3]) as _f:
        _said = settled(sys.argv[2], [f for f in _f.read().split() if not f.startswith('-include=')])
    print(unit_answer(_said, sys.argv[4], sys.argv[5]))
