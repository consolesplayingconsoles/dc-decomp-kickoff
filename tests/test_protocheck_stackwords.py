#!/usr/bin/env python3
"""A call that passes fewer stack words than the original pushes before the same call (scripts/tools/8-build/protocheck.py --lost).
No game data, no compiler. Stdlib only.

The file's own prototype is what its calls pass. When it is short of what the original pushes before
every call of that callee in the caller, and the callee takes those words, the call lost an argument: Jet Set Radio mwSbOpenPort
called sdPstmOpenPortMw with six arguments (two stack words) where the original pushes three, and music played on one side.

    scan_lost_words (the original's call sites and what each callee takes are given):
        short      the prototype passes two words, the original writes three, the callee reads three: listed, 2 against 3
        enough     another caller of the same callee where the original writes two: not listed
        local      the original writes two words, the callee reads one: the second is the caller's own, not listed
        walks      a callee that walks its stack arguments takes every word written: each caller short of its own calls is listed,
                   and the callee is to declare the most any call gives
        open       a prototype with `...` or with empty parentheses says nothing: left alone
        no game    a repo with no executable lists nothing
    stack_sites, on an executable assembled here by hand:
        pushed     two `mov.l rN,@-r15` before the call: 2
        stored     `add #-8,r15`, then stores at @(4,r15) and @r15: 0, a store writes a local as often as an argument
        saved      the pushes of r14 and pr at the entry are the function's own: 0
        late       r14 and pr saved after another instruction are still the function's own; the word pushed after them counts: 1
        around     a register pushed before the call and popped back after it was kept across the call, not passed: 1 of the 2
        paths      two paths that each push one word and meet at the same call: 1, not 2
    a callee that returns a structure gets the address for it as a stack word the C does not write out: not listed
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)

A_C = ("int port(int, int, int, int, int, int);\nint two(int, int, int, int, int);\nint pr(int, int, int, int, int);\n"
       "int dots(int, ...);\nint bare();\n"
       "void stereo(void)\n{\n    port(1, 2, 3, 4, 5, 6);\n}\n\n"
       "void mono(void)\n{\n    port(1, 2, 3, 4, 5, 6);\n}\n\n"
       "void loc(void)\n{\n    two(1, 2, 3, 4, 5);\n}\n\n"
       "void c1(void)\n{\n    pr(1, 2, 3, 4, 5);\n}\n\n"
       "void c2(void)\n{\n    pr(1, 2, 3, 4, 5);\n}\n\n"
       "void c3(void)\n{\n    pr(1, 2, 3, 4, 5);\n}\n\n"
       "void open(void)\n{\n    dots(1, 2);\n    bare();\n}\n")
SITES = {'stereo': [('port', 3)], 'mono': [('port', 2)], 'loc': [('two', 2)], 'c1': [('pr', 2)], 'c2': [('pr', 3)], 'c3': [('pr', 1)],
         'open': [('dots', 4), ('bare', 4)]}
TAKES = "{'port': 3, 'two': 1, 'pr': protocheck.EVERY_WORD, 'dots': protocheck.EVERY_WORD, 'bare': 4}"
PRE = "import sys; sys.path.insert(0, 'tools'); import toolpath; sys.path.insert(0, 'tools/8-build'); import protocheck\n"


def py(tmp, body):
    r = subprocess.run([sys.executable, '-c', PRE + body], cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    return sorted(r.stdout.split('\n')[:-1])


def exe():
    b = bytearray(0x110)
    # f_push: mov.l r1,@-r15 ; mov.l r2,@-r15 ; mov.l @(pool,pc),r3 ; jsr @r3 ; nop ; add #8,r15 ; rts ; nop ; pool
    struct.pack_into('<8HI', b, 0x00, 0x2F16, 0x2F26, 0xD302, 0x430B, 0x0009, 0x7F08, 0x000B, 0x0009, 0x8C010100)
    # f_store: add #-8,r15 ; mov.l r1,@(4,r15) ; mov.l r2,@r15 ; mov.l @(pool,pc),r3 ; jsr @r3 ; nop ; add #8,r15 ; rts ; nop ; nop ; pool
    struct.pack_into('<10HI', b, 0x20, 0x7FF8, 0x1F11, 0x2F22, 0xD303, 0x430B, 0x0009, 0x7F08, 0x000B, 0x0009, 0x0009, 0x8C010100)
    # f_saved: mov.l r14,@-r15 ; sts.l pr,@-r15 ; mov.l @(pool,pc),r3 ; jsr @r3 ; nop ; lds.l @r15+,pr ; mov.l @r15+,r14 ; rts ; nop ; nop ; pool
    struct.pack_into('<10HI', b, 0x40, 0x2FE6, 0x4F22, 0xD303, 0x430B, 0x0009, 0x4F26, 0x6EF6, 0x000B, 0x0009, 0x0009, 0x8C010100)
    # f_late: tst r4,r4 ; mov.l r14,@-r15 ; sts.l pr,@-r15 ; mov.l r1,@-r15 ; load ; jsr @r3 ; nop ; add #4,r15 ; lds.l @r15+,pr ; mov.l @r15+,r14 ; rts ; nop ; pool
    struct.pack_into('<12HI', b, 0x60, 0x2448, 0x2FE6, 0x4F22, 0x2F16, 0xD303, 0x430B, 0x0009, 0x7F04, 0x4F26, 0x6EF6, 0x000B, 0x0009, 0x8C010100)
    # f_around: mov.l r4,@-r15 ; mov.l r1,@-r15 ; load ; jsr @r3 ; nop ; add #4,r15 ; mov.l @r15+,r4 ; rts ; nop ; nop ; pool
    struct.pack_into('<10HI', b, 0x80, 0x2F46, 0x2F16, 0xD303, 0x430B, 0x0009, 0x7F04, 0x64F6, 0x000B, 0x0009, 0x0009, 0x8C010100)
    # f_paths: bf other ; mov #1,r1 ; bra call ; mov.l r1,@-r15 ; other: mov #2,r1 ; mov.l r1,@-r15 ; nop ; call: load ; jsr @r3 ; nop ; rts ; nop ; pool
    struct.pack_into('<12HI', b, 0xA0, 0x8B02, 0xE101, 0xA003, 0x2F16, 0xE102, 0x2F16, 0x0009, 0xD302, 0x430B, 0x0009, 0x000B, 0x0009, 0x8C010100)
    struct.pack_into('<2H', b, 0x100, 0x000B, 0x6043)                              # g: rts ; mov r4,r0
    return bytes(b), ('F 8c0100a0 28 f_paths\nF 8c010000 20 f_push\nF 8c010020 24 f_store\nF 8c010040 24 f_saved\nF 8c010060 28 f_late\nF 8c010080 24 f_around\n'
                      'F 8c010100 4 g\n')


class ProtocheckStackWords(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='protocheck_words')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        shutil.copytree(os.path.join(SKILL, 'scripts', 'tools'), os.path.join(self.tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
        os.makedirs(os.path.join(self.tmp, 'src'))
        with open(os.path.join(self.tmp, 'src', 'a.c'), 'w') as fp:
            fp.write(A_C)

    def lost(self):
        return py(self.tmp, "S = %r\nT = %s\nfor c, f, n, passes, writes, most in protocheck.scan_lost_words(stack_sites_of=S.get, takes_of=T.get):\n"
                            "    print(c, f, n, passes, writes, most)\n" % (SITES, TAKES))

    def test_short_call_is_listed_and_the_others_are_not(self):
        got = self.lost()
        self.assertIn('stereo src/a.c port 2 3 3', got, 'two words passed where the original writes three and the callee reads three')
        self.assertFalse([l for l in got if l.startswith('mono ')], 'a caller whose original writes what the prototype passes')
        self.assertFalse([l for l in got if l.startswith('loc ')], 'a word the callee does not read is the caller\'s own')
        self.assertFalse([l for l in got if l.startswith('open ')], 'a prototype with `...` or empty parentheses says nothing')

    def test_a_callee_that_walks_its_words_declares_the_most_any_call_gives(self):
        got = self.lost()
        self.assertIn('c1 src/a.c pr 1 2 3', got, 'one word passed, the original writes two; three is the most any call gives')
        self.assertIn('c2 src/a.c pr 1 3 3', got)
        self.assertFalse([l for l in got if l.startswith('c3 ')], 'a call that gives as many words as its original writes')

    def test_a_call_in_the_sdk_c_is_listed_too(self):
        os.makedirs(os.path.join(self.tmp, 'sdk', 'lib'))
        with open(os.path.join(self.tmp, 'sdk', 'lib', 'b.c'), 'w') as fp:
            fp.write("int port(int, int, int, int, int, int);\nvoid libcaller(void)\n{\n    port(1, 2, 3, 4, 5, 6);\n}\n")
        got = py(self.tmp, "S = {'libcaller': [('port', 3)]}\nfor r in protocheck.scan_lost_words(stack_sites_of=S.get, takes_of={'port': 3}.get):\n    print(*r)\n")
        self.assertEqual(got, ['libcaller sdk/lib/b.c port 2 3 3'], 'the SDK\'s C lives in sdk/<library>/ and its calls are read as the game\'s are')

    def test_a_call_through_a_cast_passes_what_the_cast_names(self):
        with open(os.path.join(self.tmp, 'src', 'c.c'), 'w') as fp:
            fp.write("extern int openport();\nint viacast(int a4)\n{\n    int v;\n"
                     "    v = ((((int (*)(int, int, int, int, int, int))(openport))(a4, 1, 2, 3, 4, (signed char)v)));\n    return v;\n}\n")
        got = py(self.tmp, "S = {'viacast': [('openport', 5), ('openport', 3)]}\n"
                           "for r in protocheck.scan_lost_words(stack_sites_of=S.get, takes_of={'openport': protocheck.EVERY_WORD}.get):\n    print(*r)\n")
        self.assertEqual(got, ['viacast src/c.c openport 2 3 3'],
                         'six integers through the cast are two stack words; the original writes at least three (Jet Set Radio mwSbOpenPort)')

    def test_calls_are_matched_one_to_one_when_their_number_agrees(self):
        with open(os.path.join(self.tmp, 'src', 'd.c'), 'w') as fp:
            fp.write("extern int openport();\nint both(int a4)\n{\n    int v;\n"
                     "    v = ((((int (*)(int, int, int, int, int, int))(openport))(a4, 1, 2, 3, 4, 5)));\n"
                     "    v = ((((int (*)(int, int, int, int, int, int))(openport))(a4, 1, 2, 3, 4, 5)));\n    return v;\n}\n")
        got = py(self.tmp, "S = {'both': [('openport', 2), ('openport', 3)]}\n"
                           "for r in protocheck.scan_lost_words(stack_sites_of=S.get, takes_of={'openport': protocheck.EVERY_WORD}.get):\n    print(*r)\n")
        self.assertEqual(got, ['both src/d.c openport 2 3 3'],
                         'the first call gives what its original pushes, the second is one word short (Jet Set Radio mwSbOpenPort: mono and stereo)')

    def test_a_structure_result_takes_a_word_the_c_does_not_write(self):
        with open(os.path.join(self.tmp, 'src', 'e.c'), 'w') as fp:
            fp.write("typedef struct { float x, y, z; } Vec;\nVec sr(float *, float);\nfloat usev(float *e)\n{\n    Vec v;\n    v = sr(e, 1.0f);\n    return v.x;\n}\n")
        got = py(self.tmp, "S = {'usev': [('sr', 1)]}\nfor r in protocheck.scan_lost_words(stack_sites_of=S.get, takes_of={'sr': 1}.get):\n    print(*r)\n")
        self.assertEqual(got, [], 'the pushed word is where the structure goes (Jet Set Radio FUN_8c079034 calling FUN_8c06e028)')

    def test_no_executable_lists_nothing(self):
        self.assertEqual(py(self.tmp, "print(len(protocheck.scan_lost_words()))\n"), ['0'])

    def test_words_written_before_a_call_in_the_original(self):
        binary, functions = exe()
        with open(os.path.join(self.tmp, '1ST_READ.BIN'), 'wb') as fp:
            fp.write(binary)
        with open(os.path.join(self.tmp, 'BASE'), 'w') as fp:
            fp.write('8c010000\n')
        with open(os.path.join(self.tmp, 'functions.txt'), 'w') as fp:
            fp.write(functions)
        got = py(self.tmp, "for n in ('f_push', 'f_store', 'f_saved', 'f_late', 'f_around', 'f_paths'):\n    print(n, protocheck.stack_sites(n))\n")
        self.assertEqual(got, ["f_around [('g', 1)]", "f_late [('g', 1)]", "f_paths [('g', 1)]", "f_push [('g', 2)]", "f_saved [('g', 0)]", "f_store [('g', 0)]"])

    def test_lost_prints_them(self):
        binary, functions = exe()
        with open(os.path.join(self.tmp, '1ST_READ.BIN'), 'wb') as fp:
            fp.write(binary)
        with open(os.path.join(self.tmp, 'BASE'), 'w') as fp:
            fp.write('8c010000\n')
        with open(os.path.join(self.tmp, 'functions.txt'), 'w') as fp:
            fp.write(functions)
        with open(os.path.join(self.tmp, 'src', 'a.c'), 'w') as fp:
            fp.write("int g(int, int, int, int, int);\nvoid f_push(void)\n{\n    g(1, 2, 3, 4, 5);\n}\n")
        r = subprocess.run([sys.executable, '-c', PRE + "protocheck._takes = lambda n: 2\nprotocheck.main(['protocheck.py', '--lost'])\n"],
                           cwd=self.tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertIn('f_push: src/a.c calls g with 1 stack word(s), the original pushes 2 before the call', r.stdout)
        self.assertEqual(r.returncode, 1)


if __name__ == '__main__':
    unittest.main()
