#!/usr/bin/env python3
"""cw_object.py: a CodeWarrior object as assembly source for the Hitachi assembler. Stdlib only.

    python3 tools/common/cw_object.py <unit.o> <unit.src> [p=<section>,c=<section>,d=<section>,b=<section>]

CodeWarrior writes ELF objects, and the Hitachi linker takes none. The object is read here and written again as source
asmsh takes, so a unit CodeWarrior compiled is linked as every other object is:

    .text      the same bytes, as words, in section P; CodeWarrior gives each function a .text of its own, and they follow
               each other in the order of the object
    .data      the same bytes, in section D; .rodata in C; .bss as reserved space in B
    sections   other names for the four, as SHC's -section option gives them: the build from C sends the code and the constants
               of each part of the game to one section (p=PB1,c=PB1,d=D,b=B)
    names      a global the object defines is exported and labelled where it is; one it needs is imported; a local one is a label;
               a name with a character asmsh does not take (CodeWarrior's own _@stringBase0) is written without it
    addresses  CodeWarrior leaves one kind of work to the linker: a 32-bit slot that takes an address (in a function's
               constant pool, or in data). The slot is written as the name it points at, with its offset; an address inside
               the object is a label of the section it is in

What it does not know ends the run and says which: an object that is not little-endian SuperH, a relocation of another
kind, a slot that is not empty, another section with contents.
"""
import re
import struct
import sys

SECTIONS = {'.text': ('P', 'CODE'), '.data': ('D', 'DATA'), '.rodata': ('C', 'DATA'), '.bss': ('B', 'DATA')}
PROGBITS, SYMTAB, STRTAB, RELA, NOBITS, REL = 1, 2, 3, 4, 8, 9
DIR32 = 1
ALLOC = 2


def _name(strings, at):
    return strings[at:strings.index(b'\0', at)].decode('ascii', 'replace')


def _spelt(name):
    """The name as the assembler takes it. CodeWarrior names what it makes itself (a file's strings: _@stringBase0) with a
    character asmsh does not take in a name: such a name is written __cw_stringBase0."""
    clean = re.sub(r'[^A-Za-z0-9_$]', '_', name)
    return name if clean == name else '__cw_' + clean.lstrip('_')


def read(data):
    """([(index, section name, bytes or the size of a .bss)] in the order of the object, [(name, section index or None, value,
    is global, is a section's own, is a function)], {section index: {offset: (symbol index, addend)}}) of a CodeWarrior object. CodeWarrior
    gives each function a .text section of its own, so a name is there more than once and a section is known by its index."""
    if (len(data) < 52 or data[:7] != b'\x7fELF\x01\x01\x01' or struct.unpack_from('<HH', data, 16) != (1, 42)):
        raise ValueError('not a little-endian SuperH object (a relocatable ELF, as CodeWarrior writes)')
    shoff, = struct.unpack_from('<I', data, 32)
    entsize, count, strndx = struct.unpack_from('<HHH', data, 46)
    if entsize != 40 or shoff + count * 40 > len(data) or not strndx < count:
        raise ValueError('not a little-endian SuperH object: its section table cannot be read')
    rows = [struct.unpack_from('<10I', data, shoff + i * 40) for i in range(count)]
    strings = data[rows[strndx][4]:rows[strndx][4] + rows[strndx][5]]
    names = [_name(strings, r[0]) for r in rows]
    sections, body, symbols, relocs = [], {}, [], {}
    for i, (name, r) in enumerate(zip(names, rows)):
        if r[5] and (r[1] == NOBITS or r[1] == PROGBITS and (r[2] & ALLOC or name in SECTIONS)):
            if name not in SECTIONS:
                raise ValueError('section %s: not one this reader knows (%s)' % (name, ', '.join(sorted(SECTIONS))))
            body[i] = r[5] if r[1] == NOBITS else data[r[4]:r[4] + r[5]]
            sections.append((i, name, body[i]))
    for name, r in zip(names, rows):
        if r[1] == SYMTAB:
            text = data[rows[r[6]][4]:rows[r[6]][4] + rows[r[6]][5]]
            for i in range(r[5] // 16):
                at, value, _, info, _, shndx = struct.unpack_from('<IIIBBH', data, r[4] + i * 16)
                symbols.append((_spelt(_name(text, at)), shndx if 0 < shndx < count else None, value, info >> 4 == 1, info & 15 == 3,
                                info & 15 == 2))
        elif r[1] == REL:
            raise ValueError('section %s: relocations without their addends, which CodeWarrior does not write' % name)
        elif r[1] == RELA:
            target, where = r[7], names[r[7]] if r[7] < count else '?'
            for i in range(r[5] // 12):
                off, info, add = struct.unpack_from('<IIi', data, r[4] + i * 12)
                if info & 255 != DIR32:
                    raise ValueError('section %s, offset %X: a relocation of kind %d, where only a 32-bit address slot (%d) '
                                     'is known' % (where, off, info & 255, DIR32))
                if target not in body or isinstance(body[target], int) or off + 4 > len(body[target]):
                    raise ValueError('section %s, offset %X: a relocation outside the section' % (where, off))
                if body[target][off:off + 4] != b'\0\0\0\0':
                    raise ValueError('section %s, offset %X: the slot the linker is to fill is not empty' % (where, off))
                relocs.setdefault(target, {})[off] = (info >> 8, add)
    return sections, symbols, relocs


def code_end(words):
    """How many of a function's words are its code: up to the first entry of its constant pool, which is where its first
    pc-relative load (mov.l or mov.w @(disp,pc)) inside it points. A function without one is all code."""
    end = len(words)
    for i, w in enumerate(words):
        if i >= end:
            break
        if w >> 12 == 0xD:
            target = ((2 * i) & ~3) + 4 + (w & 0xFF) * 4
        elif w >> 12 == 0x9:
            target = 2 * i + 4 + (w & 0xFF) * 2
        else:
            continue
        if 2 * i < target < 2 * end:
            end = target // 2
    return end


def inner_slots(slots, end):
    """The offsets of the address slots that lie inside a function's code (before end, in bytes): CodeWarrior writes a switch
    as a table of addresses in the middle of the function. slots: [(kind, offset, [names])] of the function's .DATA.L lines."""
    return [off + 4 * j for _, off, names in slots for j in range(len(names)) if off + 4 * j < end]


LETTERS = {'p': '.text', 'c': '.rodata', 'd': '.data', 'b': '.bss'}      # SHC's letters for the four


def placed(sections):
    """{kind: (section, CODE or DATA)} for a string as SHC's -section option takes it (p=PB1,c=PB1,d=D,b=B); a section the
    code goes to is a code section for everything in it."""
    names = {kind: name for kind, (name, _) in SECTIONS.items()}
    for word in (sections or '').split(','):
        if word:
            letter, _, name = word.partition('=')
            if letter not in LETTERS or not name:
                raise ValueError('sections %s: %s is not p, c, d or b with a section name' % (sections, word))
            names[LETTERS[letter]] = name
    return {kind: (name, 'CODE' if name == names['.text'] else 'DATA') for kind, name in names.items()}


def source(data, functions=False, sections=None):
    """The assembly source of a CodeWarrior object (its bytes): what asmsh assembles to the same code. The sections of one
    kind follow each other in the order of the object, each at a multiple of four, as CodeWarrior aligns them. functions: the
    label of each function is marked `; function: <name>`, as SHC marks them in the source it writes (the comparer reads it).
    sections: other names for the four sections, as placed() takes them."""
    sections_to = sections
    sections, symbols, relocs = read(data)
    kept = {i for i, _, _ in sections}
    start = {i: '__cw%s_%d' % (name.replace('.', '_'), i) for i, name, _ in sections}      # a label at the start of each section
    exports = sorted(n for n, where, _, glob, own, _ in symbols if n and where in kept and glob and not own)
    imports = sorted({n for n, where, _, glob, own, _ in symbols if n and where is None})
    marked = {n for n, _, _, _, _, func in symbols if func} if functions else set()
    out = ['          .EXPORT     %s' % n for n in exports] + ['          .IMPORT     %s' % n for n in imports]

    def target(index, add):
        name, where, value, _, own, _ = symbols[index]
        if where in kept and (own or not name):
            name, add = start[where], add + value
        elif not name:
            raise ValueError('a relocation against a symbol with no name and no section')
        return name + (("+H'%X" % add) if add > 0 else ("-H'%X" % -add) if add < 0 else '')

    sent = placed(sections_to)
    for kind in ('.text', '.rodata', '.data', '.bss'):      # the constants after the code, for when one section holds both
        mine = [(i, body) for i, name, body in sections if name == kind]
        if mine:
            out.append('          .SECTION    %s, %s, ALIGN=4' % sent[kind])
        for k, (i, body) in enumerate(mine):
            size = body if isinstance(body, int) else len(body)
            labels = {}
            for n, where, value, _, own, _ in symbols:
                if n and where == i and not own:
                    labels.setdefault(value, []).append(n)
            if any(at > size for at in labels):
                raise ValueError('section %s: a name past its end' % kind)
            if k:
                out.append('          .ALIGN      4')
            out.append('%s:' % start[i])
            slots = relocs.get(i, {})
            at = 0
            while at <= size:
                out += ['%s:%s' % (n, '                   ; function: %s' % n.lstrip('_') if n in marked else '')
                        for n in sorted(labels.get(at, []))]
                if at == size:
                    break
                nxt = min([size] + [a for a in list(labels) + list(slots) if a > at])
                if isinstance(body, int):
                    out.append('          .RES.B     %d' % (nxt - at))
                    at = nxt
                elif at in slots:
                    out.append('          .DATA.L    %s' % target(*slots[at]))
                    at += 4
                elif kind == '.text' and at % 2 == 0 and at + 2 <= nxt:
                    out.append("          .DATA.W    H'%04X" % struct.unpack_from('<H', body, at))
                    at += 2
                else:
                    out.append("          .DATA.B    H'%02X" % body[at])
                    at += 1
    return '\n'.join(out + ['          .END']) + '\n'


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    with open(sys.argv[1], 'rb') as _f:
        try:
            _text = source(_f.read(), sections=sys.argv[3] if len(sys.argv) == 4 else None)
        except ValueError as e:
            sys.exit('[ERROR] %s: %s' % (sys.argv[1], e))
    with open(sys.argv[2], 'w') as _f:
        _f.write(_text)
