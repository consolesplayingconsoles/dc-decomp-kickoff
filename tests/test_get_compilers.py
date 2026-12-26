"""The compiler fetch and the releases a decomp names (template/get_compilers.py). A unit may be compiled with another SHC
release than the build's (`@shc <release>` in its header, or a range of compiler_scan.txt): the fetch takes each release the
decomp names from the archive, checked against its SHA-256, into the folder the tools look for it in (shc-v<release>/bin under
DC_SDK_ROOT), and writes DC_SDK_ROOT into the decomp's .env without replacing one that is there. No network: the downloads
are made up."""
import hashlib
import importlib.util
import io
import os
import re
import tarfile
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_fetcher():
    spec = importlib.util.spec_from_file_location('get_compilers', os.path.join(ROOT, 'template', 'get_compilers.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def archive(members):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w:gz') as tar:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


class Pins(unittest.TestCase):
    def test_every_release_the_tools_know_has_an_archive_and_a_checksum(self):
        module = load_fetcher()
        known = set()
        with open(os.path.join(ROOT, 'scripts', 'tools', 'common', 'shc-releases.tsv')) as f:
            for line in f:
                if line.strip() and not line.startswith('#'):
                    known.add(line.split('\t')[0])
        self.assertEqual(set(module.RELEASES), known, 'one archive for each release of shc-releases.tsv')
        for release, digest in module.RELEASES.items():
            self.assertTrue(re.match(r'[0-9a-f]{64}$', digest), '%s is pinned by a SHA-256' % release)

    def test_the_builds_own_archives_carry_the_same_checksum(self):
        module = load_fetcher()
        for name, digest, _ in module.ARCHIVES:
            self.assertEqual(module.RELEASES[name[len('shc-v'):-len('.tar.gz')]], digest, name)


class Named(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = tmp.name
        self.module = load_fetcher()

    def write(self, path, text):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w') as f:
            f.write(text)

    def test_the_releases_of_the_ranges_file(self):
        self.write('compiler_scan.txt', '# ranges\n0c010000 0c020000 shc 5.1r13\n0c020000 0c030000 shc 5.0r26 -speed   # a library\n'
                                        '0c030000 0c040000 codewarrior r9\n')
        self.assertEqual(self.module.named(self.repo), ['5.0r26', '5.1r13'], 'the SHC releases, and CodeWarrior is not one')

    def test_the_releases_of_the_unit_headers(self):
        self.write('src/a/one.c', '/* @unit 0C010000-0C010040 @shc 5.1r08 -speed */\nint f(void) { return 1; }\n')
        self.write('src/two.c', '/* @unit 0C010040-0C010080 */\nint g(void) { return 2; }\n')
        self.write('src/three.c', 'int h(void) { return 3; }   /* @shc 5.0r10 is said here, and this is no header */\n')
        self.assertEqual(self.module.named(self.repo), ['5.1r08'])

    def test_a_decomp_that_names_none(self):
        self.assertEqual(self.module.named(self.repo), [])


class Fetch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.repo = os.path.join(self.tmp, 'decomp')
        os.makedirs(self.repo)
        self.module = load_fetcher()
        base = archive({'bin/SHC.EXE': b'shc', 'bin/ASMSH.EXE': b'asm'})
        self.downloads = {'base.tar.gz': base}
        self.module.ARCHIVES = (('base.tar.gz', hashlib.sha256(base).hexdigest(), None),)
        self.module.RELEASES = {}
        for release in ('5.0r26', '5.1r08', '5.1r13'):
            data = archive({'bin/SHC.EXE': b'shc ' + release.encode(), 'bin/shccom.exe': b'pass', 'bin/include/x.h': b'h', 'readme.txt': b'no'})
            self.downloads['shc-v%s.tar.gz' % release] = data
            self.module.RELEASES[release] = hashlib.sha256(data).hexdigest()
        self.asked = []
        patch = mock.patch.object(self.module, 'fetch', side_effect=self._fetch)
        patch.start()
        self.addCleanup(patch.stop)

    def _fetch(self, name, digest):
        self.asked.append(name)
        data = self.downloads[name]
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('%s has the wrong SHA-256' % name)
        return data

    def run_fetch(self, *words):
        with mock.patch('sys.stdout', new=io.StringIO()) as out:
            self.module.main(['get_compilers.py', os.path.join(self.tmp, 'compilers')] + list(words))
        return out.getvalue()

    def names(self, text):
        with open(os.path.join(self.repo, 'compiler_scan.txt'), 'w') as f:
            f.write(text)

    def env(self):
        with open(os.path.join(self.repo, '.env')) as f:
            return f.read()

    def test_a_release_the_decomp_names_is_put_where_the_tools_look(self):
        self.names('0c010000 0c020000 shc 5.0r26\n')
        self.run_fetch(self.repo)
        folder = os.path.join(self.tmp, 'compilers-releases', 'shc-v5.0r26', 'bin')
        with open(os.path.join(folder, 'SHC.EXE'), 'rb') as f:
            self.assertEqual(f.read(), b'shc 5.0r26')
        self.assertTrue(os.path.exists(os.path.join(folder, 'include', 'x.h')), 'the folders of bin/ too')
        self.assertFalse(os.path.exists(os.path.join(self.tmp, 'compilers-releases', 'shc-v5.0r26', 'readme.txt')), 'bin/ and nothing else')
        self.assertEqual(sorted(self.asked), ['base.tar.gz', 'shc-v5.0r26.tar.gz'], 'the releases it does not name are not fetched')

    def test_the_folder_of_releases_is_written_to_the_env(self):
        self.names('0c010000 0c020000 shc 5.0r26\n')
        self.run_fetch(self.repo)
        self.assertIn('DC_SDK_ROOT="%s"\n' % os.path.join(self.tmp, 'compilers-releases'), self.env())

    def test_a_folder_of_releases_named_with_no_value_is_filled_in(self):
        self.names('0c010000 0c020000 shc 5.0r26\n')
        with open(os.path.join(self.repo, '.env'), 'w') as f:
            f.write('SDK_PATH="/sdk"\nDC_SDK_ROOT=""\nSERIAL_DEBUG=0\n')      # as the sample .env has it
        self.run_fetch(self.repo)
        self.assertEqual(self.env().count('DC_SDK_ROOT='), 1)
        self.assertIn('DC_SDK_ROOT="%s"\n' % os.path.join(self.tmp, 'compilers-releases'), self.env())
        self.assertIn('SDK_PATH="/sdk"\n', self.env())
        self.assertTrue(self.env().endswith('SERIAL_DEBUG=0\n'), 'the line is filled where it is')

    def test_a_folder_of_releases_already_named_is_left(self):
        self.names('0c010000 0c020000 shc 5.0r26\n')
        with open(os.path.join(self.repo, '.env'), 'w') as f:
            f.write('DC_SDK_ROOT="/mine"\n')
        self.run_fetch(self.repo)
        self.assertEqual(self.env().count('DC_SDK_ROOT='), 1)
        self.assertIn('DC_SDK_ROOT="/mine"', self.env())

    def test_a_decomp_that_names_no_release_gets_the_builds_own_only(self):
        self.run_fetch(self.repo)
        self.assertEqual(os.listdir(os.path.join(self.tmp, 'compilers')), ['bin'])
        self.assertNotIn('DC_SDK_ROOT', self.env())

    def test_all_fetches_every_release(self):
        self.run_fetch('--all')
        got = sorted(os.listdir(os.path.join(self.tmp, 'compilers-releases')))
        self.assertEqual(got, ['shc-v5.0r26', 'shc-v5.1r08', 'shc-v5.1r13'])
        self.assertEqual(os.listdir(os.path.join(self.tmp, 'compilers')), ['bin'], 'the SDK\'s own tools stay on their own')

    def test_a_release_no_archive_has_ends_the_run_by_name(self):
        self.names('0c010000 0c020000 shc 4.2r01\n')
        with self.assertRaises(SystemExit) as stop:
            self.run_fetch(self.repo)
        self.assertIn('4.2r01', str(stop.exception))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, 'compilers')), 'nothing is written')

    def test_a_release_with_other_bytes_ends_the_run_and_writes_nothing(self):
        self.names('0c010000 0c020000 shc 5.1r08\n')
        self.downloads['shc-v5.1r08.tar.gz'] = archive({'bin/SHC.EXE': b'another'})
        with self.assertRaises(SystemExit):
            self.run_fetch(self.repo)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, 'compilers')), 'nothing is written')


if __name__ == '__main__':
    unittest.main()
