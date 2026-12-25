"""Offline regression tests. No real device, registry writes or GUI."""
import runpy
import struct
import unittest
from pathlib import Path
from unittest.mock import patch

APP = runpy.run_path(str(Path(__file__).resolve().parents[1] / "LogiLED-GHUB.pyw"))


class Mouse:
    pid = 0xC547

    def __init__(self):
        self.mode = 2
        self.dpi = 800
        self.name = b"PRO X SUPERLIGHT 2 SE"
        self.history = []
        self.closed = False
        self.reject = False

    def close(self):
        self.closed = True

    def call(self, index, function, *args):
        self.history.append((index, function, *args))
        if (index, function) == (0, 1):
            return bytes((4, 2, 90))
        if (index, function) == (0, 0):
            feature = int.from_bytes(bytes(args), "big")
            return bytes([{5: 3, 0x2202: 9, 0x8100: 13}[feature]])
        if index == 3:
            if function == 2:
                return bytes([3])
            if function == 0:
                return bytes([len(self.name)])
            return self.name[args[0]:args[0]+16]
        if (index, function) == (13, 2):
            return bytes([self.mode])
        if (index, function) == (13, 1):
            self.mode = args[0]
            return bytes(16)
        if (index, function) == (9, 1):
            return bytes([0, 5, 15])
        if (index, function) == (9, 5):
            return struct.pack(">BHHHHB", 0, self.dpi, 800, self.dpi, 800, 2)
        if (index, function) == (9, 7):
            if self.reject and args[2] == 2:
                raise RuntimeError("LED command rejected")
            return bytes(16)
        raise AssertionError(self.history[-1])


class TestLogiLED(unittest.TestCase):
    def setUp(self):
        self.mouse = Mouse()
        self.session = APP["Session"](self.mouse)
        mock_sleep = patch("time.sleep")
        mock_sleep.start()
        self.addCleanup(mock_sleep.stop)

    def test_on_and_off_preserve_original_mode(self):
        self.session.start(5)
        self.assertEqual(self.session.orig, (800, 800))
        self.assertEqual(self.mouse.mode, 2)
        self.session.restore()
        self.assertEqual(self.mouse.mode, 2)
        self.assertTrue(self.mouse.closed)
        self.assertEqual([x for x in self.mouse.history if x[:2] == (9, 7)],
                         [(9, 7, 0, 5, 2, 1), (9, 7, 0, 5, 3, 1)])

    def test_waits_when_onboard(self):
        self.mouse.mode=1
        with self.assertRaises(OSError):
            self.session.start(1)
        self.assertFalse(any(c[:2] in ((13, 1), (9, 7)) for c in self.mouse.history))

    def test_other_model_ignored(self):
        self.mouse.name = b"OTHER"
        with self.assertRaises(RuntimeError):
            self.session.start(5)
        self.assertFalse(any(c[:2] in ((13, 1), (9, 7)) for c in self.mouse.history))

    def test_rejected_light_can_restore(self):
        self.mouse.reject = True
        with self.assertRaises(RuntimeError):
            self.session.start(5)
        self.session.restore()
        self.assertEqual(self.mouse.mode, 2)

    def test_detects_dpi_change(self):
        self.mouse.mode = 2
        self.session.start(1)
        self.mouse.dpi = 1200
        with self.assertRaises(OSError):
            self.session.refresh(2)
        self.session.restore()
        self.assertEqual(self.mouse.mode, 2)
        self.assertNotIn((9, 7, 0, 2, 2, 1), self.mouse.history)

    def test_effects(self):
        expected = {0: [5]*5, 1: [5, 1, 2, 3, 4], 3: [5, 0, 5, 0, 5], 4: [5, 1, 5, 1, 5]}
        for mode, sequence in expected.items():
            values = [APP["effect"]((5, mode, 3, 1, 0), i) for i in range(5)]
            self.assertEqual([slot if on else 0 for slot, on, delay in values], sequence)
        for previous in range(1, 6):
            slot, _, _ = APP["effect"]((5, 2, 3, 1, 0), 1, previous)
            self.assertNotEqual(slot, previous)

    def test_wire_format(self):
        for pid, address in [(0xC547, 1), (0xC09B, 255)]:
            p = APP["Port"](None, pid)
            frames = []
            def transfer(data, timeout):
                if data:
                    frames.append(data)
                return frames[-1]
            p.io = transfer
            p.call(9, 7, 0, 5, 2, 1)
            self.assertEqual(frames, [bytes([17, address, 9, 0x79, 0, 5, 2, 1])+bytes(12)])

    def test_unrelated_autostart_is_not_recognized(self):
        self.assertEqual(APP["known_startup"]("other.exe", "expected"), "unknown")


    def tearDown(self):
        for c in self.mouse.history:
            self.assertNotIn(c[:2],[(9,6),(13,1)])

    def test_worker_long_run(self):
        import queue,threading
        events=queue.Queue()
        mouse=self.mouse
        stop=threading.Event()
        rearm=threading.Event()
        class Clock:
            now=0
            def get_nowait(this):raise queue.Empty
            def get(this,timeout):
                this.now+=timeout
                if this.now==60:mouse.dpi=1600
                if this.now==180:mouse.mode=1
                if this.now==375:rearm.set()
                if this.now>=900:stop.set()
                raise queue.Empty
        clock=Clock()
        def wait(t):
            clock.now+=t
            if mouse.mode==1:mouse.mode=2
            return stop.is_set()
        stop.wait=wait
        w=APP['worker']
        with patch.dict(w.__globals__,connect=lambda:APP['Session'](mouse)),patch('time.monotonic',side_effect=lambda:clock.now):
            w(events,stop,clock,False,APP['DEFAULTS'],rearm)
        log=list(events.queue)
        self.assertEqual(log[-1][0],'done')
        self.assertGreater(len([x for x in log if x[0]=='active']),285)
        self.assertEqual(len([x for x in log if x[0]=='status']),2)
        self.assertIn('1600 / 1600',log[-2][1][-1])
        self.assertEqual(mouse.history.count((9,7,0,5,3,1)),2)
        self.assertTrue(mouse.closed)

    def test_stop_after_dpi_shift_during_write(self):
        fn=self.mouse.call
        def ask(*args):
            if args[:2]==(9,7):self.mouse.dpi=1200
            return fn(*args)
        self.session.ask=ask
        with self.assertRaisesRegex(RuntimeError,'during the LED command'):
            self.session.start(5)
        self.session.restore()

    def test_rearm(self):
        import threading
        self.session.start(5)
        self.session.rearm(5,threading.Event())
        self.session.restore()
        self.assertEqual([x[4] for x in self.mouse.history if x[:2]==(9,7)],[2,3,2,3])

    def test_import_settings_and_separate_storage(self):
        import json
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, LOCALAPPDATA=tmp):
            path = APP['prefpath']()
            path.parent.mkdir()
            old = path.with_name('paleta.json')
            preview = path.with_name('ghub-test.json')
            old.write_text(json.dumps([2, 0, 3, 1, 0]))
            self.assertEqual(APP['load']()[0], 2)
            preview.write_text(json.dumps([4, 0, 3, 1, 0]))
            self.assertEqual(APP['load']()[0], 4)
            APP['save'](APP['DEFAULTS'])
            self.assertEqual(APP['load']()[0], 5)
            self.assertEqual(json.loads(old.read_text())[0], 2)
            self.assertEqual(json.loads(preview.read_text())[0], 4)

    def test_switch_edition_at_sign_in(self):
        standalone = runpy.run_path(str(Path(__file__).resolve().parents[1] / "LogiLED-Tray.pyw"))
        classic = r'C:\Python\pythonw.exe C:\Apps\LogiLED-Tray.pyw --start --host'
        companion = r'C:\Python\pythonw.exe C:\Apps\LogiLED-GHUB.pyw --start'
        for app, other, current in [(APP, classic, companion), (standalone, companion, classic)]:
            self.assertEqual(app['known_startup'](other, current), 'old')
            self.assertEqual(app['known_startup'](current, current), 'on')
            self.assertEqual(app['known_startup'](other+' --other', current), 'unknown')
