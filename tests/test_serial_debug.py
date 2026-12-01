#!/usr/bin/env python3
"""The serial payload's protocol code (scripts/tools/9-runtime/serial_payload), built for this computer, against serial_debug.py over a
real pseudo-terminal. No console, no game data. Stdlib and a C compiler.
"""
import os
import pty
import shutil
import struct
import subprocess
import sys
import tempfile
import tty
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), 'scripts', 'tools', '9-runtime')
PAYLOAD = os.path.join(TOOLS, 'serial_payload')
sys.path.insert(0, TOOLS)
import serial_debug as sd  # noqa: E402

CC = shutil.which('cc') or shutil.which('gcc')
BASE = 0x8C000000


@unittest.skipUnless(CC, 'no C compiler on this computer')
class Payload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.exe = os.path.join(cls.tmp, 'fake')
        subprocess.check_call([CC, '-std=c89', '-Wall', '-Werror', '-o', cls.exe, os.path.join(PAYLOAD, 'payload.c'),
                               os.path.join(PAYLOAD, 'fake_hw.c')])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def setUp(self):
        master, slave = pty.openpty()
        tty.setraw(slave)
        tty.setraw(master)
        self.proc = subprocess.Popen([self.exe], stdin=slave, stdout=slave)
        os.close(slave)
        self.dbg = sd.Debugger(sd.Link(master), timeout=5.0)
        self.addCleanup(self._end, master)

    def _end(self, fd):
        self.proc.kill()
        self.proc.wait()
        os.close(fd)

    def test_the_hello_sent_at_boot_is_heard(self):
        self.assertEqual(self.dbg.hello(5.0), sd.VERSION)

    def test_only_a_write_is_longer_than_the_serial_fifo_and_it_stops_the_game_around_itself(self):
        sent = []
        real = self.dbg.link.send
        self.dbg.link.send = lambda d: (sent.append(bytes(d)), real(d))[1]
        self.dbg.ping()
        self.dbg.read(BASE, 8)
        self.dbg.crc(BASE, 8)
        self.assertTrue(all(len(d) <= 16 for d in sent), [len(d) for d in sent])
        del sent[:]
        self.dbg.write(BASE, b'x' * 40)
        cmds = [d[2] for d in sent]
        self.assertEqual(cmds, [sd.PING, sd.STOP, sd.WRITE, sd.CONT])
        self.assertFalse(self.dbg.ping()['stopped'])

    def test_ping_says_version_and_that_the_game_runs(self):
        p = self.dbg.ping()
        self.assertEqual(p['version'], sd.VERSION)
        self.assertFalse(p['stopped'])

    def test_write_then_read_gives_the_bytes_back_in_any_mirror(self):
        data = bytes(range(256)) * 12                                  # longer than one frame: the host splits it
        self.dbg.write(BASE + 0x1000, data)
        self.assertEqual(self.dbg.read(BASE + 0x1000, len(data)), data)
        self.assertEqual(self.dbg.read(0x0C001000, 8), data[:8])
        self.assertEqual(self.dbg.read(0xAC001001, 7), data[1:8])      # unaligned

    def test_an_address_outside_ram_is_refused_and_the_link_goes_on(self):
        for addr in (0x00000000, 0xFF200000, 0x8CFFFFFE):
            with self.assertRaises(sd.TargetError):
                self.dbg.read(addr, 4)
        self.assertEqual(self.dbg.ping()['version'], sd.VERSION)

    def test_crc_matches_the_bytes(self):
        self.dbg.write(BASE + 0x2000, b'123456789')
        self.assertEqual(self.dbg.crc(BASE + 0x2000, 9), 0xCBF43926)   # the standard check value of CRC-32

    def test_stop_holds_the_game_until_continue(self):
        self.dbg.stop()
        a = self.dbg.ping()
        b = self.dbg.ping()
        self.assertTrue(a['stopped'] and b['stopped'])
        self.assertEqual(a['frames'], b['frames'])                     # no frame goes by while stopped
        self.dbg.cont()
        self.assertFalse(self.dbg.ping()['stopped'])
        self.assertGreater(self.dbg.ping()['frames'], b['frames'])

    def test_registers_come_back_by_name(self):
        r = self.dbg.regs()
        self.assertEqual(r['r0'], 0x1000)
        self.assertEqual(r['r15'], 0x8C00F000)
        self.assertEqual(r['pc'], 0x8C010100)
        self.assertEqual(r['pr'], 0x8C010200)

    def test_noise_and_a_broken_frame_are_ignored(self):
        self.dbg.link.send(b'\x00\xffboot text\r\n')
        self.dbg.link.send(b'\xdc\x5d\x01\x09\x00\x00\x00\x00')       # a ping with a wrong checksum
        self.assertEqual(self.dbg.ping()['version'], sd.VERSION)


class Names(unittest.TestCase):
    def test_an_address_is_named_and_says_whether_it_is_built_from_c(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        path = os.path.join(tmp, 'game.map')
        with open(path, 'w') as f:
            f.write("  _alpha            H'8C010000     ENT\n  _beta             H'8C010040     DAT\n")
        names = sd.Names(path)
        self.assertEqual(names.name(0x8C010010), 'alpha+0x10 [C]')
        self.assertEqual(names.name(0x8C010040), 'beta [original]')
        self.assertEqual(names.name(0x8C000000), '8C000000')

    def test_the_stack_gives_only_words_that_follow_a_call(self):
        code = bytearray(b'\x09\x00' * 32)
        code[0x10:0x12] = struct.pack('<H', 0x400B)                    # jsr @r0 at +0x10: returns to +0x14
        words = struct.pack('<4I', 0x8C010014, 0x8C010020, 0x12345678, 0x8C000000)
        self.assertEqual(sd.return_addresses(words, bytes(code), 0x8C010000), [0x8C010014])
        self.assertEqual(sd.code_addresses(words, bytes(code), 0x8C010000), [0x8C010014, 0x8C010020])


if __name__ == '__main__':
    unittest.main()
