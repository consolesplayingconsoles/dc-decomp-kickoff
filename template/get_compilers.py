#!/usr/bin/env python3
"""Fetch the Hitachi programs a Dreamcast decomp builds with from decomp.me's compiler archive, so no Katana SDK is needed.

    get_compilers.py <folder> [<decomp>] [--all]

Puts shc, asmsh, lnk, elf2bin and the optimizer (optlnksh, optsh) in <folder>/bin. With <decomp>, writes SDK_PATH="<folder>" into its .env, unless it names one already.
A decomp may compile a unit with another SHC release than the build's (`@shc <release>` in the unit's header, or a range of
compiler_scan.txt): each release <decomp> names is put in a folder apart, <folder>-releases/shc-v<release>/bin, and
DC_SDK_ROOT="<folder>-releases" is written into its .env, unless it names one already. --all takes every release the archive has.
Each archive is checked against its SHA-256. If a download or a check fails, use your own Katana SDK R10.1 instead: put its path in
the .env as SDK_PATH. The programs are Hitachi's: keep them on your own machine. Standard library only.
"""
import glob
import hashlib
import io
import os
import re
import sys
import tarfile
import urllib.request

URL = 'https://github.com/decompme/compilers/releases/download/compilers/'
# archive, its SHA-256, the members taken (None: every file of bin/)
ARCHIVES = (
    ('shc-v5.1r11.tar.gz', '5fda932494434e31dd8b50754ba7b76c4bd1fb32a0e7c595b2f0d67ecaa5de39', None),
    ('shc-v5.1r13.tar.gz', '0da9982adc576171d93ceeeedff15c946fc570b0473e39b388e18d9e4ee1427a',
     {'bin/LNK.EXE': 'lnk.exe', 'bin/elf2bin.exe': 'elf2bin.exe', 'bin/optlnksh.exe': 'OPTLNKSH.EXE', 'bin/optsh.exe': 'OPTSH.EXE'}),
)
# every SHC release the archive has (shc-v<release>.tar.gz) and the archive's SHA-256
RELEASES = {
    '5.0r10': '1932570b2f751c26b18e5c7f3a7f9ab453aa05a13d1c06787e60fba7711d0016',
    '5.0r26': 'a065c9b6bfe60af986c72c2d863b0b067fe839605b1131460ff786a8e0badc0d',
    '5.0r28': '27eebe4e3938b7a5e3b5f6d921501d1ec0eed862f2f7743f9ff1032fc2ec5789',
    '5.0r31': '1b67fce972207f3c72c72e1fd85db0371a5ef504f886a618079b25f1889e936b',
    '5.0r32': '21f26227e48a2c9325f0aaf954e569b29db8db1dd1174aff32623017d713fdf5',
    '5.1r01': 'd42a0ff0f7c43bd19319cbc926cfb5b96f76827d6aafb995857b60b76c863cc0',
    '5.1r03': 'a5c41c4b9499c7593d141ee99fcbb9bf3519dbb803cdec9f22318b84b19a06ea',
    '5.1r04': '277065890128db57816d40a968d510c6a7f9e3c97929d75fd45226755eebb34d',
    '5.1r08': '2bcc5598a71a429d5e79ae12c9f69adee8950051da2db74c87769144fb80b814',
    '5.1r11': '5fda932494434e31dd8b50754ba7b76c4bd1fb32a0e7c595b2f0d67ecaa5de39',
    '5.1r13': '0da9982adc576171d93ceeeedff15c946fc570b0473e39b388e18d9e4ee1427a',
}
HEADER = re.compile(r'\s*/\*\s*@unit\b.*?\s@shc\s+(\S+).*\*/')


def named(decomp):
    """The SHC releases a decomp names, sorted: the ranges and the defaults of its compiler_scan.txt and of each overlay's
    (`default game|sdk shc <release>` has the compiler and the release where a range has them), the headers of its units
    (src/, sdk/, modules/, events/, overlays/) and the header options of overlays/units.tsv."""
    found = set()
    for scan in [os.path.join(decomp, 'compiler_scan.txt')] + glob.glob(os.path.join(decomp, 'overlays', '*', 'compiler_scan.txt')):
        if not os.path.exists(scan):
            continue
        with open(scan, errors='replace') as f:
            for line in f:
                words = line.split('#')[0].split()
                if len(words) >= 4 and words[2] == 'shc':
                    found.add(words[3])
    for top in ('src', 'sdk', 'modules', 'events', 'overlays'):
        for folder, _, files in os.walk(os.path.join(decomp, top)):
            for name in files:
                if name.endswith('.c'):
                    with open(os.path.join(folder, name), errors='replace') as f:
                        said = HEADER.match(f.readline())
                    if said:
                        found.add(said.group(1))
    units = os.path.join(decomp, 'overlays', 'units.tsv')
    if os.path.exists(units):
        with open(units, errors='replace') as f:
            for line in f:
                if not line.startswith('#'):
                    found.update(re.findall(r'@shc\s+(\S+)', line))
    return sorted(found)


def note(env, key, value):
    """key="value" in the .env file, unless the file gives the key a value already: at the end, or in place of a line that
    names the key with no value (KEY="", as the sample .env has it)."""
    text = open(env).read() if os.path.exists(env) else ''
    lines = text.splitlines()
    mine = [i for i, line in enumerate(lines) if line.startswith(key + '=')]
    if any(lines[i][len(key) + 1:].strip().strip('"\'') for i in mine):
        print('%s already names %s %s: left as it is' % (env, 'an' if key[0] in 'AEIOUS' else 'a', key))
        return
    if mine:
        lines[mine[0]] = '%s="%s"' % (key, value)
        text = '\n'.join(lines) + '\n'
    else:
        text += ('' if not text or text.endswith('\n') else '\n') + '%s="%s"\n' % (key, value)
    with open(env, 'w') as f:
        f.write(text)
    print('%s written to %s' % (key, env))


def fetch(name, digest):
    with urllib.request.urlopen(URL + name, timeout=60) as response:
        data = response.read()
    got = hashlib.sha256(data).hexdigest()
    if got != digest:
        raise ValueError('%s has SHA-256 %s, expected %s' % (name, got, digest))
    return data


def main(argv):
    every = '--all' in argv
    argv = [a for a in argv if a != '--all']
    if not 2 <= len(argv) <= 3:
        sys.exit(__doc__)
    folder = os.path.abspath(argv[1])
    out = os.path.join(folder, 'bin')
    others = folder + '-releases'              # apart from the SDK's own tools: under SDK_PATH there is one compiler to find
    wanted = sorted(RELEASES) if every else named(argv[2]) if len(argv) == 3 else []
    missing = [r for r in wanted if r not in RELEASES]
    if missing:
        sys.exit('[ERROR] SHC %s: the archive has no such release (it has %s)\nUse your own copy: put the folder that holds it, '
                 'as shc-v<release>, in the decomp\'s .env as DC_SDK_ROOT.' % (', '.join(missing), ', '.join(sorted(RELEASES))))
    try:
        archives = [(fetch(name, digest), members) for name, digest, members in ARCHIVES]
        releases = [(r, fetch('shc-v%s.tar.gz' % r, RELEASES[r])) for r in wanted]
    except (OSError, ValueError) as error:
        sys.exit('[ERROR] %s\nUse your own Katana SDK R10.1 instead: put SDK_PATH="/path/to/it" in the decomp\'s .env.' % error)
    os.makedirs(out, exist_ok=True)
    for data, members in archives:
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as tar:
            for member in tar.getmembers():
                target = os.path.basename(member.name) if members is None else members.get(member.name)
                if member.isfile() and target and (members is not None or os.path.dirname(member.name) == 'bin'):
                    with open(os.path.join(out, target), 'wb') as f:
                        f.write(tar.extractfile(member).read())
    print('compilers in %s' % out)
    for release, data in releases:
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as tar:
            for member in tar.getmembers():
                parts = member.name.split('/')
                if member.isfile() and parts[0] == 'bin' and '..' not in parts and '' not in parts:
                    target = os.path.join(others, 'shc-v' + release, *parts)
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    with open(target, 'wb') as f:
                        f.write(tar.extractfile(member).read())
        print('SHC %s in %s' % (release, os.path.join(others, 'shc-v' + release, 'bin')))
    if len(argv) == 3:
        env = os.path.join(argv[2], '.env')
        note(env, 'SDK_PATH', folder)
        if releases:
            note(env, 'DC_SDK_ROOT', others)


if __name__ == '__main__':
    main(sys.argv)
