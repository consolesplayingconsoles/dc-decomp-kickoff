#!/usr/bin/env python3
"""Step 5's batch check checks every function it is given (scripts/tools/5-generated/gen_equiv/gen_pipe.py run_file_robust), with no
game data and no compiler: the generator modules and the checker are stand-ins. Stdlib only.

    check.py      a batch where two functions declare the same callee with different prototypes:
                    deferred  the second could not share the first's scratch file and was handed back as "deferred", which no caller
                              checked or recorded: no C, no result row (Virtua Tennis --regen: 13 of 92 functions drawn were never
                              checked, and got their old C back). Each one must come back passed or failed
                    verdicts  a deferred function that differs is failed, not passed
                    definition a function defined in the batch (e(int a4, float f4)) and a caller that declares it otherwise (int e(int))
                              go to separate files: in one, the head declares the definition and the call has too few arguments
                              (Zombie Revenge FUN_0c0de230: "Scalar required" on return FUN_0c0de850(a4))
                    linkfail  a batch that fails as a whole (a link error: one function's C needs a helper the repo does not name) is
                              split until the failing function is found: it is dropped with the error, every other one gets its verdict
                              (Zombie Revenge: 456 functions in 15 batches got no verdict at all, "undefined _quick_evn_mvn")
                    groups    the passed functions are written in groups whose prototypes agree, one file each: written together, a
                              head declaring the callee one way broke the file for the function proven against the other (Virtua Tennis
                              gen_ek.c: motionRootFirst against the old vecMake, 15 proven functions in a file that did not compile)
                    written   a function that fails the check of the file it was just written to is named for removal (Virtua
                              Tennis hudFadeNearPlayers: passed in its batch while --regen had its callee's definition out, then
                              differed in gen_ic.c against the new one, and stayed there), and write_batch removes it
                    retkind   a function that differs in its return value alone is checked again with each other return kind (r0,
                              fr0, void), not only void (cpuSglAimTable, Virtua Tennis: returns 100.0 in r0, the retry tried void only)
                    empty     a batch whose only function does not compile is dropped with the error and the batch returns: dropping
                              it left nothing to check and the runner crashed (IndexError on gs[0]; Virtua Tennis and Zombie Revenge
                              --regen: cpuSglHitCheck alone in batch 4, 127 functions never drawn; ZR's last 24 never checked); the
                              compiler's message is kept whole (it was cut at 100 characters)
"""
import unittest
from unittest import mock
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, '5-generated', 'gen_equiv'))
import toolpath  # noqa: E402,F401

DIFFER = set()


def fake_run(cmd, capture_output=True, text=True):
    t = open(cmd[-1]).read()
    if 'int cbad(void)' in t:
        ln = t.split('\n').index('int cbad(void)') + 2
        return types.SimpleNamespace(stdout='compile failed\nsrc/gen_tmp0.c(%d) : Undeclared name "q"%s\n' % (ln, ' (long)' * 40), stderr='', returncode=1)
    if 'int linkbad(void)' in t:
        return types.SimpleNamespace(stdout='[ERROR] link: undefined _quick_evn_mvn (name them in functions.txt)\n', stderr='', returncode=1)
    names = re.findall(r'^int (\w+)\(void\)\n\{', t, re.M)
    out = ''.join('%-28s %s\n' % (n, 'DIFFERS     case 1: out' if n in DIFFER else 'EQUIVALENT  1 case') for n in names)
    return types.SimpleNamespace(stdout=out, stderr='', returncode=0)


def item(n, protos):
    return (n, 'int %s(void)\n{\n    return 0;\n}' % n, [{'r4': 0}], protos)


class TestDeferred(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        environ = mock.patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        snapshot = self._snapshot_modules()
        self.addCleanup(self._restore_modules, snapshot)
        drv = types.ModuleType('gen_drv')
        drv.head_protos = lambda use: '\n'.join(sorted({v for it in use for v in it[3].values()}))
        drv.ASMW = dict.fromkeys(('iaFscaS', 'iaFscaC', 'iaFsrra', 'iaOcbi', 'iaOcbp', 'iaOcbwb', 'iaMovca'))      # gen_drv's helper names
        drv.INTRIN = dict.fromkeys(('iaFscaS', 'iaFscaC', 'iaFsrra'))
        core = types.ModuleType('gen_core')
        core.Skip = type('Skip', (Exception,), {})
        sys.modules['gen_drv'] = drv
        sys.modules['gen_core'] = core
        sys.modules.pop('gen_pipe', None)
        global gen_pipe
        import gen_pipe

    @staticmethod
    def _snapshot_modules():
        tools = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts')
        modules = dict(sys.modules)
        state = {}
        for name, mod in modules.items():
            if (getattr(mod, '__file__', None) or '').startswith(tools):
                state[name] = dict(vars(mod))
        return modules, state

    @staticmethod
    def _restore_modules(snapshot):
        modules, state = snapshot
        for name in list(sys.modules):
            if name not in modules:
                del sys.modules[name]
        sys.modules.update(modules)
        for name, saved in state.items():
            vars(modules[name]).clear()
            vars(modules[name]).update(saved)

    def test_deferred(self):
        tmp = tempfile.mkdtemp()
        cwd = os.getcwd()
        bad = []
        real = subprocess.run
        try:
            os.chdir(tmp)
            os.makedirs('src'); os.makedirs('tests')
            open('compiler_scan.txt', 'w').write('default game shc 5.1r13\ndefault sdk shc 5.1r13\n')
            patcher = mock.patch.object(gen_pipe, '_equiv', lambda args: (lambda r: r.stdout + r.stderr)(fake_run(['python3', 'tools/sim/equiv.py'] + args)))
            patcher.start()
            self.addCleanup(patcher.stop)
            items = [item('a', {'x': 'int x(int);'}), item('b', {'x': 'int x(void);'}), item('c', {'y': 'int y(void);'}),
                     item('d', {'x': 'float x(int);'})]
            passed, failed, deferred, dropped, err = gen_pipe.run_file_robust('gen_tmp0', items)
            if sorted(passed) != ['a', 'b', 'c', 'd'] or deferred:
                bad.append('deferred: passed %s, deferred %s; want a, b, c, d passed and nothing deferred' % (sorted(passed), [i[0] for i in deferred]))
            DIFFER.add('b')
            passed, failed, deferred, dropped, err = gen_pipe.run_file_robust('gen_tmp0', items)
            if failed != ['b'] or sorted(passed) != ['a', 'c', 'd']:
                bad.append('verdicts: passed %s failed %s; want b failed, a c d passed' % (sorted(passed), failed))
            e = ('e', 'int e(int a4, float f4)\n{\n    return a4;\n}', [{'r4': 0}], {})
            f = item('f', {'e': ('int',)})
            dg = gen_pipe.compatible_groups([e, f])
            if len(dg) != 2:
                bad.append('definition: %s; want e and its caller f in separate groups' % [[i[0] for i in g] for g in dg])
            DIFFER.clear()
            lk = [item('l%d' % k, {}) for k in range(5)] + [item('linkbad', {})] + [item('m%d' % k, {}) for k in range(4)]
            passed, failed, deferred, dropped, err = gen_pipe.run_file_robust('gen_tmp0', lk)
            if sorted(passed) != sorted(['l%d' % k for k in range(5)] + ['m%d' % k for k in range(4)]) or dropped != ['linkbad']:
                bad.append('linkfail: passed %s dropped %s; want the nine others passed and linkbad dropped' % (sorted(passed), dropped))
            elif 'undefined' not in gen_pipe.LAST.get('why', {}).get('linkbad', ''):
                bad.append('linkfail: linkbad dropped without its error: %r' % gen_pipe.LAST.get('why', {}).get('linkbad'))
            try:
                r = gen_pipe.run_file_robust('gen_tmp0', [item('cbad', {})])
                if r[0] or r[1] or r[2] or r[3] != ['cbad']:
                    bad.append('empty: %s; want cbad dropped and nothing else' % (r[:4],))
                elif ' (long)' * 40 not in gen_pipe.LAST.get('why', {}).get('cbad', ''):
                    bad.append('empty: cbad dropped without its whole error: %r' % gen_pipe.LAST.get('why', {}).get('cbad'))
            except IndexError as e:
                bad.append('empty: the batch crashed once its only function was dropped (IndexError: %s)' % e)
            out_w = ('ok1                          EQUIVALENT  3 cases\nbadfn                        DIFFERS     case 1: calls: x\n'
                     'nocomp                       did not compile\n1 EQUIVALENT, 1 DIFFERS, 0 without cases or not compiled\n')
            if sorted(gen_pipe.failed_in(out_w, ['ok1', 'badfn', 'nocomp', 'absent'])) != ['absent', 'badfn', 'nocomp']:
                bad.append('written: failed_in names %s; want absent, badfn, nocomp' % sorted(gen_pipe.failed_in(out_w, ['ok1', 'badfn', 'nocomp', 'absent'])))
            if "functions written, %d EQUIVALENT, %d not'" not in open(os.path.join(TOOLS, '5-generated', 'gen_equiv', '__main__.py')).read():
                bad.append('written: the log line of a written file does not count its results (it showed one function line instead)')
            main_ = open(os.path.join(TOOLS, '5-generated', 'gen_equiv', '__main__.py')).read()
            if "for kind_ in ('r0','fr0','void')" not in main_:
                bad.append('retkind: a return value difference is retried as void only')
            if 'gen_pipe.failed_in(' not in open(os.path.join(TOOLS, '5-generated', 'gen_equiv', '__main__.py')).read():
                bad.append('written: write_batch does not remove what fails the check of the file it wrote')
            gs = gen_pipe.compatible_groups(items)
            if sorted(sorted(i[0] for i in g) for g in gs) != [['a', 'c'], ['b'], ['d']]:
                bad.append('groups: %s; want a+c, b, d' % [[i[0] for i in g] for g in gs])
            ka = [item('ocb', {'iaOcbwb': ('void *',)}), item('sin', {'iaFscaS': ('int',)}), item('p1', {}), item('p2', {})]
            kg = sorted(sorted(i[0] for i in g) for g in gen_pipe.compatible_groups(ka))
            if kg != [['ocb', 'p1', 'p2'], ['sin']]:
                bad.append('asmkind: %s; want an inline-assembly helper and an fsca intrinsic in separate files (ocb p1 p2, sin)' % kg)
            main_src = open(os.path.join(TOOLS, '5-generated', 'gen_equiv', '__main__.py')).read()
            if 'gen_pipe.compatible_groups(keep)' not in main_src:
                bad.append('groups: write_batch does not split the passed functions with gen_pipe.compatible_groups')
            if [f for f in os.listdir('src') if f != 'gen_tmp0.c'] or [d for d in os.listdir('tests') if d != 'gen_tmp0']:
                bad.append('scratch: the deferred rounds left %s %s' % (os.listdir('src'), os.listdir('tests')))
        finally:
            os.chdir(cwd)
            shutil.rmtree(tmp, ignore_errors=True)
        if bad:
            self.fail("[ERROR] deferred check failed:\n" + "\n".join(bad))


if __name__ == '__main__':
    unittest.main()
