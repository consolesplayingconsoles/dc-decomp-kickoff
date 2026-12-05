#!/usr/bin/env python3
"""The manual-only flag (scripts/tools/common/consistency.py manual, manual_names): a function written by hand carries a comment
`/* manual: <reason> */` just above its definition, and the tools that write C (shrink.py, hoist.py, the generator's
recheck and rebuild in keep.py) leave it alone. No game data, no compiler. Stdlib only.

    check.py      a temp repo with src/ files:
                    marked     the comment right above the definition: the reason is found, and manual_names lists it
                    unmarked   a function without the comment, or one whose comment belongs to the function before it: None
                    multiline  a reason over two lines is found whole
                    declared   declarations between the comment and the definition: the definition is the one marked, not
                               a function the file only declares (its own C elsewhere was refused as written by hand)
                    tools      shrink.py, hoist.py and keep.py ask consistency.manual_names() and skip what it lists
"""
import unittest
from unittest import mock
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools')
sys.path.insert(0, TOOLS)
import toolpath  # noqa: E402,F401
import consistency  # noqa: E402

SRC = ('int helper(int a)\n{\n    return a;\n}\n\n'
       '/* manual: written by hand from the port */\nint rewritten(int mode)\n{\n    return mode + 1;\n}\n\n'
       'int plain(int a)\n{\n    return a * 2;\n}\n\n'
       '/* manual: a hand fix,\n   kept over two lines */\nint fixed(void)\n{\n    return 0;\n}\n')


class TestManual(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        saved_path = list(sys.path)
        self.addCleanup(sys.path.__setitem__, slice(None), saved_path)
        environ = mock.patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        snapshot = self._snapshot_modules()
        self.addCleanup(self._restore_modules, snapshot)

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

    def test_manual(self):
        bad = []
        if consistency.manual(SRC, 'rewritten') != 'written by hand from the port':
            bad.append('marked: %r' % consistency.manual(SRC, 'rewritten'))
        for n in ('helper', 'plain'):
            if consistency.manual(SRC, n) is not None:
                bad.append('unmarked %s: %r' % (n, consistency.manual(SRC, n)))
        if 'kept over two lines' not in (consistency.manual(SRC, 'fixed') or ''):
            bad.append('multiline: %r' % consistency.manual(SRC, 'fixed'))
        tmp = tempfile.mkdtemp()
        cwd = os.getcwd()
        try:
            os.makedirs(os.path.join(tmp, 'src'))
            open(os.path.join(tmp, 'src', 'a.c'), 'w').write(SRC)
            os.chdir(tmp)
            got = consistency.manual_names()
            if sorted(got) != ['fixed', 'rewritten']:
                bad.append('manual_names: %s' % got)
        finally:
            os.chdir(cwd)
            shutil.rmtree(tmp, ignore_errors=True)
        for rel in ('7-reduction/shrink.py', '7-reduction/hoist.py', '5-generated/gen_equiv/keep.py'):
            if 'manual_names()' not in open(os.path.join(TOOLS, rel)).read():
                bad.append('tools: %s does not ask manual_names()' % rel)
        if bad:
            self.fail('[ERROR] manual check failed:\n' + '\n'.join(bad))

    def test_a_declaration_after_the_comment_is_not_the_marked_function(self):
        text = '/* manual: by hand */\nchar *alloc(int);\nint other(void);\n\nint saver(int a)\n{\n    return alloc(a) != 0;\n}\n'
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        os.makedirs(os.path.join(tmp, 'src'))
        with open(os.path.join(tmp, 'src', 'a.c'), 'w') as f:
            f.write(text)
        os.chdir(tmp)
        self.assertEqual(sorted(consistency.manual_names()), ['saver'], 'the definition is marked, not the functions it declares')


if __name__ == '__main__':
    unittest.main()
