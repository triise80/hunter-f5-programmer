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

    def test_tones(self):
        channels = radio.read_channels(demo.factory_image())
        channels[0].update(rx_tone="67.0", tx_tone="254.1")
        channels[1].update(rx_tone="D023N", tx_tone="D754I")
        image = radio.apply(demo.factory_image(), channels)
        self.assertEqual(image[0x18:0x1C].hex(" "), "9e 02 ed 09")  # 670 and 2541
        self.assertEqual(image[0x28:0x2C].hex(" "), "13 28 ec a9")  # 0x2800 + octal 023, 0xA800 + octal 754
        self.assertEqual(radio.read_channels(image), radio.read_channels(radio.apply(image, radio.read_channels(image))))
        self.assertEqual([(c["rx_tone"], c["tx_tone"]) for c in radio.read_channels(image)[:3]],
                         [("67.0", "254.1"), ("D023N", "D754I"), ("", "")])

    def test_power_changes_only_its_own_bits_and_unknown_tones_are_kept(self):
        image = bytearray(demo.factory_image())
        image[0x18:0x20] = bytes.fromhex("0670067005b10140")
        channels = radio.read_channels(bytes(image))
        self.assertEqual((channels[0]["rx_tone"], channels[0]["tx_tone"]), ("?", "?"))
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

    def test_answers_after_the_plug_has_been_out(self):
        fake = demo.FakeRadio()
        fake.zeros = 100_000
        self.assertEqual(radio.read(fake, lambda share: None), fake.memory)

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
