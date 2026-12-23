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
"""
import os
import re
import sys

PATH = 'compiler_scan.txt'
COMPILERS = ('shc', 'codewarrior')
HEAD = re.compile(r'\s*/\*\s*@unit\b.*?\s@shc\s+(\S+).*\*/')


def _mirror(a):
    """The address in the 0C mirror when it is RAM (the cached, uncached and plain addresses of the same word)."""
    p = a & 0x1FFFFFFF
    return 0x0C000000 | p if 0x0C000000 <= p < 0x0D000000 else a


def _lines():
    """(where, words, note) of each line of compiler_scan.txt that says something; none when there is no file."""
    if not os.path.exists(PATH):
        return
    with open(PATH) as fp:
        for n, line in enumerate(fp, 1):
            text, _, note = line.partition('#')
            if text.split():
                yield '%s line %d' % (PATH, n), text.split(), note.strip(), line.strip()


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


def _read():
    """(ranges, hints) of compiler_scan.txt, every line checked: an [ERROR] exit names the line that cannot be read, a range
    that crosses another, and a range written twice."""
    rs, hs = [], []
    for where, p, note, line in _lines():
        if p[0] == 'hint':
            hs.append(_hint(where, p, note, line))
        else:
            rs.append(_range(where, p, line))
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
    return rs, hs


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
