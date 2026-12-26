"""block.py [--jobs N] [--runtime DIR]: the game's compiled C for Windows, as one block of code and data at a fixed address.

The Windows program (the port's runtime, built with mingw-w64) holds the runtime at addresses that never move. Here the game's C is
compiled as for Linux (linux-x86-64/native_build.py, objects kept as x32 ELF) and linked against them at BASE, and build/native-windows/<name>
is written, which the program loads into memory at BASE. Only clang and opt are run: a link of objects of one kind at one address is no
more than link() below.

DIR (made/ beside this file) holds what building the program wrote: runtime.sym, the runtime's names and addresses ("<hex address> <name>"
a line); needs.txt, the names the runtime takes from the game.

The block's file: "PORTBLK1", BASE, the image's size, the memory it needs, the address of port_block_table, the number of its entries; then a
count and the addresses of needs.txt's names, in order; then the image. The runtime's source must define port_unimplemented and PORT_INTERP
(port.h), as the generated gen.c uses them. Only tried with the Bangai-O and Charge 'N Blast ports."""
import argparse, concurrent.futures as cf, os, re, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'linux-x86-64'))
import native_build as nb  # noqa: E402

BASE = 0x60000000                    # load.c knows it too
HOST = {n: 'os_' + n for n in ('memset', 'memcpy', 'memmove', 'setjmp', 'longjmp')}         # os.S: what the game's C takes from the C library


class Obj:
    """an x32 object: its sections that are loaded, and its symbols as (name, binding, section, value, size)"""
    def __init__(self, path):
        with open(path, 'rb') as fp:
            d = self.d = fp.read()
        if d[:5] != b'\x7fELF\x01' or struct.unpack_from('<H', d, 18)[0] != 62:
            sys.exit('block: %s is no x32 object' % path)
        at, = struct.unpack_from('<I', d, 32)
        size, n, names = struct.unpack_from('<3H', d, 46)
        self.sec = [struct.unpack_from('<10I', d, at + i * size) for i in range(n)]
        self.path, self.at, self.syms = path, {}, []
        for s in self.sec:
            if s[1] == 2:            # the symbol table
                for o in range(s[4], s[4] + s[5], 16):
                    name, value, size, info, _, shndx = struct.unpack_from('<3I2BH', d, o)
                    self.syms.append((self.text(self.sec[s[6]][4] + name), info >> 4, shndx, value, size))

    def text(self, at):
        return self.d[at:self.d.index(b'\0', at)].decode()

    def loaded(self):
        return [i for i, s in enumerate(self.sec) if s[2] & 2 and s[1] in (1, 8) and s[5]]            # allocated; not the unwind tables

    def defined(self):
        return [s[0] for s in self.syms if s[1] and s[2]]

    def undefined(self):
        return {s[0] for s in self.syms if s[1] and not s[2] and s[0]}


def link(objs, host, own):
    """(the image from BASE, {name: address}). host: {name: address} of what is elsewhere, which wins over the objects' own; of a name
    several objects define the first one's. own: names whose definition serves its own object only"""
    where, at = {}, BASE
    for bss in (False, True):
        for o in objs:
            for i in o.loaded():
                s = o.sec[i]
                if (s[1] == 8) == bss:
                    at = (at + max(s[8], 1) - 1) & -max(s[8], 1)
                    o.at[i] = at
                    at += s[5]
        if not bss:
            filled = at
    for o in objs:
        for name, bind, sec, value, size in o.syms:
            if not bind or not sec or name in own:
                continue
            if sec == 0xFFF2:                              # common: value is its alignment
                if name not in where:
                    at = (at + value - 1) & -value
                    where[name] = at
                    at += size
            elif name not in where:
                where[name] = value if sec == 0xFFF1 else o.at.get(sec, 0) + value
    wraps = {n[7:] for n in host if n.startswith('__wrap_')}
    names = dict(where, **host)
    names.update((n, host[h]) for n, h in HOST.items())
    image, lost = bytearray(filled - BASE), set()
    for o in objs:
        for i, a in o.at.items():
            s = o.sec[i]
            if s[1] == 1:
                image[a - BASE:a - BASE + s[5]] = o.d[s[4]:s[4] + s[5]]
        value = []
        for name, bind, sec, v, size in o.syms:
            if bind == 0 or (name in own and sec):
                value.append(v if sec == 0xFFF1 else o.at.get(sec, 0) + v)
            else:
                n = '__wrap_' + name if not sec and name in wraps else name
                value.append(names.get(n, 0 if bind == 2 else None))
        for s in o.sec:
            if s[1] != 4 or s[7] not in o.at:              # relocations, of a section that is loaded
                continue
            for r in range(s[4], s[4] + s[5], 12):
                off, info, add = struct.unpack_from('<2Ii', o.d, r)
                p, kind = o.at[s[7]] + off, info & 255
                v = value[info >> 8]
                if v is None:
                    lost.add(o.syms[info >> 8][0])
                    continue
                v += add
                if kind in (2, 4):                         # PC32, PLT32
                    v -= p
                elif kind not in (1, 10, 11):              # 64, 32, 32S
                    sys.exit('block: relocation %d in %s' % (kind, o.path))
                if not (-1 << 31) <= v < (1 << 31 if kind in (2, 4, 11) else 1 << 32):
                    sys.exit('block: %s out of reach in %s' % (o.syms[info >> 8][0], o.path))
                struct.pack_into('<q' if kind == 1 else '<I', image, p - BASE, v if kind == 1 else v & 0xFFFFFFFF)
    if lost:
        sys.exit('block: nowhere: ' + ' '.join(sorted(lost)))
    return image, names, at


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', type=int, default=os.cpu_count())
    ap.add_argument('--runtime', default=os.path.join(HERE, 'made'))
    a = ap.parse_args()
    host = {l.split()[1]: int(l.split()[0], 16) for l in open(os.path.join(a.runtime, 'runtime.sym'))}
    needs = open(os.path.join(a.runtime, 'needs.txt')).read().split()
    nb.OUT, nb.OBJ = nb.OUT + '-windows', os.path.join(nb.OUT + '-windows', 'obj')
    nb.AS_X32 = True
    nb.GAME_FLAGS.append('-mno-red-zone')                  # Windows puts what it has to say right under the stack's end
    os.makedirs(nb.OBJ, exist_ok=True)
    srcs, failed, failed_srcs = nb.game_sources(None), [], set()
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for i, (src, rc, err) in enumerate(ex.map(nb.compile_one, srcs), 1):
            if rc:
                failed.append('### %s\n%s' % (src, err))
                failed_srcs.add(src)
            print('step %d %d' % (i, len(srcs)), flush=True)
    # as native_build.py does: a unit that does not compile is left out (the library's sources that need the SDK's own headers; none of the game's own)
    open(os.path.join(nb.OUT, 'errors.txt'), 'w').write('\n'.join(failed))
    print('block: %d of %d files left out, errors.txt' % (len(failed_srcs), len(srcs)))
    srcs = [x for x in srcs if x not in failed_srcs and os.path.exists(nb.obj_of(x))]
    objs = [Obj(nb.obj_of(s)) for s in srcs]

    fns = nb.read_functions()
    defined = {n for o in objs for n in o.defined()}
    own = {n for n in nb.HOST_ONLY if n in defined}
    defined -= own
    known = defined | set(host) | set(HOST)
    need = sorted({n for o in objs for n in o.undefined()} - known)
    data = {n: v for n, v in nb.read_symbols().items() if n in need and n not in fns}
    stubs = [n for n in need if n not in data]
    interp = nb.interpreted([n for n in stubs if n in fns], fns, nb.ROOT)
    gen = ['#include "port.h"']
    for n in stubs:
        gen.append('PORT_INTERP(%s, 0x%08XU)' % (n, fns[n]) if n in interp else
                   'int port_stub_%s(void) __asm__("%s"); int port_stub_%s(void) { port_unimplemented("%s", 0x%08XU); return 0; }' % (n, n, n, n, fns.get(n, 0)))
    table = sorted((0x8C000000 | (at & 0xFFFFFF), n) for n, at in fns.items() if n in known or n in stubs)
    listed = {at for at, _ in table}
    table = sorted(table + [(int(n[11:], 16), n) for n in host if re.match(r'port_entry_[0-9a-f]{8}$', n) and int(n[11:], 16) not in listed])
    gen += ['extern char port_fn_%d[] __asm__("%s");' % (i, n) for i, (_, n) in enumerate(table)]
    gen.append('const struct port_entry port_block_table[] = {')
    gen += ['{0x%08XU, port_fn_%d, "%s", %d},' % (at, i, n, n in interp) for i, (at, n) in enumerate(table)]
    gen.append('};')
    src, out = os.path.join(nb.OUT, 'gen.c'), os.path.join(nb.OUT, 'gen.o')
    open(src, 'w').write('\n'.join(gen) + '\n')
    name, title = nb.program_name(nb.ROOT)
    r = subprocess.run(nb.GAME_CC + ['-O1', '-w', '-ffreestanding', '-mno-red-zone', '-fno-pic', '-fno-asynchronous-unwind-tables',
                                     '-I' + os.path.join(nb.ROOT, 'port', 'runtime'), '-DPORT_NAME="%s"' % name, '-DPORT_TITLE="%s"' % title] +
                       nb.aspect_defines(nb.ROOT) + ['-c', src, '-o', out], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr)
    image, names, end = link(objs + [Obj(out)], dict(data, **host), own)
    # a name the runtime wraps is the game's own under __real_
    plain = [names.get(n[7:] if n.startswith('__real_') else n, 0) for n in needs]
    missing = [n for n, at in zip(needs, plain) if not at]
    if missing:
        sys.exit('block: the runtime needs ' + ' '.join(missing))
    with open(os.path.join(nb.OUT, 'block.map'), 'w') as f:
        f.writelines('%08x %s\n' % (v, n) for n, v in sorted(names.items(), key=lambda x: x[1]) if BASE <= v < end)
    with open(os.path.join(nb.OUT, name), 'wb') as f:
        f.write(struct.pack('<8s5I', b'PORTBLK1', BASE, len(image), end - BASE, names['port_block_table'], len(table)))
        f.write(struct.pack('<I%dI' % len(plain), len(plain), *plain))
        f.write(image)
    print('block: %d functions, %d without C, %d bytes' % (len(table), len(stubs), len(image)))


if __name__ == '__main__':
    main()
