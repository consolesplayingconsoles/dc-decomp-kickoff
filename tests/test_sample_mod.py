"""The template's sample mod (template/examples/sample-mod): a mod is a copy of the decomp with layer.patch applied, built by the
decomp's own make into a disc named after your disc's file and the mod. The sample has an empty patch, so it builds the base game; a fork fills
the patch in. The decomp itself is never changed by a mod's build."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE = os.path.join(ROOT, 'template', 'examples', 'sample-mod')

MAKEFILE = ('all:\n\t@echo MATCH\n'
            'disc:\n\t@mkdir -p build/disc-cbuild && cp src/a.c build/disc-cbuild/A.BIN && echo "$(GDI)" > build/disc-cbuild/disc.gdi\n')
PATCH = ('--- a/src/a.c\n+++ b/src/a.c\n@@ -1 +1 @@\n-int speed = 1;\n+int speed = 2;\n')


class TestSampleMod(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = os.path.join(tmp.name, 'game-decomp')
        os.makedirs(os.path.join(self.repo, 'src'))
        with open(os.path.join(self.repo, 'src', 'a.c'), 'w') as f:
            f.write('int speed = 1;\n')
        with open(os.path.join(self.repo, 'Makefile'), 'w') as f:
            f.write(MAKEFILE)
        with open(os.path.join(self.repo, '.env'), 'w') as f:
            f.write('SDK_PATH="/nowhere"\n')
        open(os.path.join(self.repo, '1ST_READ.BIN'), 'w').close()
        self.gdi = os.path.join(tmp.name, 'Some Game.gdi')
        open(self.gdi, 'w').close()
        self.mod = os.path.join(self.repo, 'examples', 'sample-mod')
        if os.path.isdir(SAMPLE):
            shutil.copytree(SAMPLE, self.mod)

    def build(self):
        return subprocess.run(['bash', os.path.join(self.mod, 'build.sh'), self.gdi], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True)

    def test_sample_mod_is_in_the_template(self):
        for name in ('build.sh', 'config.json', 'layer.patch', 'README.md'):
            self.assertTrue(os.path.isfile(os.path.join(SAMPLE, name)), 'template/examples/sample-mod/%s is wanted' % name)
        self.assertEqual(os.path.getsize(os.path.join(SAMPLE, 'layer.patch')), 0, 'the sample mod changes nothing')
        with open(os.path.join(SAMPLE, 'config.json')) as f:
            self.assertEqual(json.load(f)['name'], 'Sample Mod')

    def test_sample_mod_builds_the_base_game_named_after_the_mod(self):
        r = self.build()
        self.assertEqual(r.returncode, 0, r.stdout)
        out = os.path.join(self.mod, 'build', 'Some Game [Sample Mod]')
        self.assertTrue(os.path.isfile(os.path.join(out, 'Some Game [Sample Mod].gdi')), 'the disc is named after the mod: ' + r.stdout)
        with open(os.path.join(out, 'A.BIN')) as f:
            self.assertEqual(f.read(), 'int speed = 1;\n', 'an empty layer builds the base game')

    def test_layer_changes_the_copy_and_never_the_decomp(self):
        with open(os.path.join(self.mod, 'layer.patch'), 'w') as f:
            f.write(PATCH)
        r = self.build()
        self.assertEqual(r.returncode, 0, r.stdout)
        with open(os.path.join(self.mod, 'build', 'Some Game [Sample Mod]', 'A.BIN')) as f:
            self.assertEqual(f.read(), 'int speed = 2;\n', 'the layer is in the built game')
        with open(os.path.join(self.repo, 'src', 'a.c')) as f:
            self.assertEqual(f.read(), 'int speed = 1;\n', 'the decomp keeps its own source')
        self.assertFalse(os.path.exists(os.path.join(self.repo, 'build')), 'nothing is built in the decomp itself')

    def test_layer_written_from_the_changed_copy(self):
        self.assertEqual(self.build().returncode, 0)
        with open(os.path.join(self.mod, 'build', 'tree', 'src', 'a.c'), 'w') as f:
            f.write('int speed = 3;\n')
        r = subprocess.run(['bash', os.path.join(self.mod, 'build.sh'), '--layer'], stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        with open(os.path.join(self.mod, 'layer.patch')) as f:
            self.assertIn('+int speed = 3;', f.read(), 'the layer holds the change made in the copy')
        shutil.rmtree(os.path.join(self.mod, 'build'))
        r = self.build()
        self.assertEqual(r.returncode, 0, 'the written layer applies to a fresh copy: ' + r.stdout)
        with open(os.path.join(self.mod, 'build', 'Some Game [Sample Mod]', 'A.BIN')) as f:
            self.assertEqual(f.read(), 'int speed = 3;\n', 'the layer alone is the whole mod')

    def test_layer_that_does_not_apply_stops_the_build(self):
        with open(os.path.join(self.mod, 'layer.patch'), 'w') as f:
            f.write(PATCH.replace('speed = 1', 'speed = 7'))
        r = self.build()
        self.assertNotEqual(r.returncode, 0, 'a layer that does not apply is an error')
        self.assertIn('does not apply', r.stdout)


if __name__ == '__main__':
    unittest.main()
