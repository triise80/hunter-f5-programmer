"""Memory format and protocol of the Hunter F5."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import demo  # noqa: E402
import radio  # noqa: E402
from common import RadioError  # noqa: E402

radio.PAUSE = 0


class HunterF5(unittest.TestCase):
    def test_bytes_match_a_real_radio(self):
        image = demo.factory_image()
        self.assertEqual(image[0x10:0x20].hex(), "0025541500255415ffffffff003000ff")
        self.assertEqual(image[0x1010:0x1020], b"S 01" + bytes(12))
        self.assertEqual(radio.apply(image, radio.read_channels(image)), image)

    def test_power_changes_only_its_own_bits_and_tones_are_kept(self):
        image = bytearray(demo.factory_image())
        image[0x18:0x20] = bytes.fromhex("0670067005b10140")
        channels = radio.read_channels(bytes(image))
        self.assertEqual(channels[0]["tone"], "yes")
        channels[0]["power"] = "low"
        new = radio.apply(bytes(image), channels)
        self.assertEqual([(i, a, b) for i, (a, b) in enumerate(zip(image, new)) if a != b], [(0x1D, 0xB1, 0x91)])

    def test_channels_need_a_name(self):
        image = demo.factory_image()
        with self.assertRaisesRegex(RadioError, "1-4 characters"):
            radio.apply(image, [{**radio.read_channels(image)[0], "name": ""}])

    def test_never_writes_outside_the_channels(self):
        fake = demo.FakeRadio()
        with radio.session(fake), self.assertRaises(RadioError):
            radio.write_block(fake, 0x07A0, bytes(16))
        self.assertEqual(fake.written, [])

    def test_rejects_mirrored_memory_and_silence(self):
        fake = demo.FakeRadio()
        fake.memory[0x1000:] = fake.memory[:0x1000]
        with self.assertRaisesRegex(RadioError, "different memory"):
            radio.read(fake, lambda share: None)
        fake.write = lambda d: None
        with self.assertRaisesRegex(RadioError, "did not answer"):
            with radio.session(fake):
                pass


if __name__ == "__main__":
    unittest.main()
