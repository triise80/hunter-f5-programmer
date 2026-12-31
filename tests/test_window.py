"""What both radios share: reading, backups, safe writing and the server behind the window."""

import json
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import demo  # noqa: E402
import programmer  # noqa: E402
import radio  # noqa: E402
import templates  # noqa: E402
from common import CTCSS, DCS, TONES, RadioError, to_hz, to_mhz, to_tone  # noqa: E402

radio.PAUSE = 0


def post(address, action, key, data=None):
    request = urllib.request.Request(f"{address}/api/{action}", json.dumps(data or {}).encode(), {"X-Key": key})
    try:
        with urllib.request.urlopen(request, timeout=10) as answer:
            return answer.status, json.load(answer)
    except urllib.error.HTTPError as e:
        with e:
            return e.code, json.load(e)


class Window(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.radio = demo.FakeRadio()
        self.program = programmer.Programmer(Path(folder.name) / "backups", self.radio)

    def test_read_change_and_write(self):
        factory = bytes(self.radio.memory)
        channels = self.program.read(None)["channels"]
        self.assertEqual([c["name"] for c in channels], [n for n, _ in demo.FACTORY])
        channels[2]["power"] = "low"
        del channels[0]
        channels.append({"number": 30, "name": "New1", "rx": "143,8", "tx": "139.3", "power": "high"})
        answer = self.program.write(None, channels)
        now = radio.read_channels(bytes(self.radio.memory))
        self.assertEqual(now, answer["channels"])
        self.assertEqual([c["number"] for c in now if c["power"] == "low"], [3])
        self.assertEqual((now[-1]["number"], now[-1]["rx"], now[-1]["tx"]), (30, "143.800", "139.300"))
        self.assertNotIn(1, [c["number"] for c in now])
        outside = set(range(radio.SIZE)) - {a + i for a in radio.WRITABLE for i in range(radio.BLOCK)}
        self.assertFalse([i for i in outside if self.radio.memory[i] != factory[i]])
        # the backup is the radio as it was, and can be written back
        self.program.write(None, self.program.open_backup(answer["backup"])["channels"])
        self.assertFalse(programmer.differences(self.radio.memory, factory))

    def test_unchanged_list_writes_nothing(self):
        self.assertEqual(self.program.write(None, self.program.read(None)["channels"])["changed"], 0)
        self.assertEqual(self.radio.written, [])

    def test_stops_when_the_radio_does_not_store(self):
        channels = self.program.read(None)["channels"]
        channels[0]["rx"] = channels[0]["tx"] = "150.000"
        new = radio.apply(bytes(self.radio.memory), channels)
        self.radio.drops = next(a for a in radio.WRITABLE
                                if new[a:a + radio.BLOCK] != self.radio.memory[a:a + radio.BLOCK])
        with self.assertRaisesRegex(RadioError, "Verification found"):
            self.program.write(None, channels)

    def test_mistakes_stop_before_the_radio_is_touched(self):
        good = {"number": 1, "name": "A", "rx": "150", "tx": "150", "power": "high"}
        for change in ({"number": 0}, {"number": radio.CHANNELS + 1}, {"name": "Å"}, {"name": "x" * 9}, {"rx": "90"},
                       {"rx": "abc"}, {"rx": "nan"}, {"tx": "500"}, {"power": "?"}, {"raw": "00"},
                       {"rx_tone": "67.1"}, {"tx_tone": "D024N"}, {"tx_tone": "D023"}):
            with self.assertRaises(RadioError, msg=change):
                self.program.write(None, [{**good, **change}])
        with self.assertRaisesRegex(RadioError, 'Slot 1: "67.1" is not a tone'):
            self.program.write(None, [{**good, "rx_tone": "67.1"}])
        for channels in ([], [good, good]):
            with self.assertRaises(RadioError):
                self.program.write(None, channels)
        self.assertEqual(self.radio.written, [])
        self.assertEqual(self.program.list_backups(), [])

    def test_lost_cable_is_a_plain_message(self):
        for error in programmer.CABLE_ERRORS:
            def broken(*_, error=error):
                raise error(22, "Invalid argument")
            self.radio.reset_input_buffer = broken
            with self.assertRaisesRegex(RadioError, "Lost contact"):
                self.program.handle("read", {})
            self.assertFalse(self.program.lock.locked())

    def test_ready_made_lists_fit_the_radio(self):
        channels = [c for t in templates.for_radio(radio.NAME_LENGTH[1]) for c in t["channels"]]
        self.assertEqual(len({c["name"] for c in channels}), len(channels))
        numbered = [{"number": i, "power": "high", **c} for i, c in enumerate(channels, 1)]
        self.program.write(None, numbered)
        self.assertEqual([(c["name"], c["rx"], c["tx"]) for c in radio.read_channels(bytes(self.radio.memory))],
                         [(c["name"], c["rx"], c["tx"]) for c in channels])

    def test_frequencies(self):
        self.assertEqual([to_mhz(to_hz(t)) for t in ("155.425", "155,5", " 143.90625 ")],
                         ["155.425", "155.500", "143.90625"])

    def test_every_tone_survives_the_radio(self):
        self.assertEqual((len(set(CTCSS)), len(set(DCS)), len(set(TONES))), (50, 104, 258))
        base = self.program.read(None)["channels"][0]
        for rx, tx in zip(TONES, reversed(TONES)):
            image = radio.apply(bytes(self.radio.memory), [{**base, "rx_tone": rx, "tx_tone": tx}])
            self.assertEqual([(c["rx_tone"], c["tx_tone"]) for c in radio.read_channels(image)], [(rx, tx)])

    def test_tones_can_be_typed_in_several_ways(self):
        self.assertEqual([to_tone(t) for t in ("67", "100,0", " d023i ", "", None)], ["67.0", "100.0", "D023I", "", ""])

    def test_server_needs_the_key(self):
        server = programmer.make_server(self.program, "secret")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        address = f"http://127.0.0.1:{server.server_port}"
        self.assertEqual(post(address, "read", "wrong")[0], 403)
        self.assertEqual(post(address, "read", "")[0], 403)
        self.assertEqual(len(post(address, "read", "secret")[1]["channels"]), len(demo.FACTORY))
        self.assertEqual(post(address, "open", "secret", {"file": "../radio.py"})[0], 400)

    def test_program_starts(self):
        with subprocess.Popen([sys.executable, str(ROOT / "programmer.py"), "--demo", "--no-browser"],
                              stdout=subprocess.PIPE, text=True) as p:
            try:
                address, key = p.stdout.readline().split(": ", 1)[1].strip().split("/#")
                self.assertEqual(post(address, "info", key)[1]["name"], radio.NAME)
                with urllib.request.urlopen(address, timeout=10) as page:
                    self.assertIn(b"<title>", page.read())
            finally:
                p.kill()


if __name__ == "__main__":
    unittest.main()
