"""A fake Hunter F5 with the factory channels. Used by the tests and by `programmer.py --demo`."""

import radio

FACTORY = ([(f"S {i:02d}", f) for i, f in enumerate(
                ("155.425", "155.475", "155.500", "155.525", "156.000", "155.400", "155.450"), 1)]
           + [(f"n {i:02d}", f) for i, f in enumerate(
                ("143.900", "139.400", "143.350", "138.850", "143.250", "138.750"), 1)])


def factory_image():
    image = bytearray(b"\xff" * radio.SIZE)
    image[0x07A0:0x07E0] = bytes(range(64))  # stands in for calibration, which is unique to each radio
    image[0x0800] = 0
    return radio.apply(bytes(image), [
        {"number": i, "name": name, "rx": f, "tx": f, "power": "high"} for i, (name, f) in enumerate(FACTORY, 1)])


class FakeRadio:
    """Has the methods of serial.Serial that we use, and answers like a real F5."""

    def __init__(self, drops=None):
        self.memory, self.out, self.inside = bytearray(factory_image()), b"", False
        self.drops, self.written = drops, []  # drops: an address that is confirmed but not stored
        self.zeros = 0                        # what piled up while the plug was out

    @property
    def in_waiting(self):
        return min(self.zeros, 4096) or len(self.out)

    def reset_input_buffer(self):
        self.out, self.zeros = b"", max(0, self.zeros - 4096)

    def read(self, count):
        if self.zeros:
            count = min(count, self.zeros)
            self.zeros -= count
            return bytes(count)
        data, self.out = self.out[:count], self.out[count:]
        return data

    def write(self, d):
        if d == b"SXOGZAO":
            self.inside, self.out = True, b"\x06"
        elif not self.inside:
            pass
        elif d == b"\x02":
            self.out = b"P32073\xf8\xff"
        elif d == b"\x06":
            self.out = b"\x06"
        elif d == b"E":
            self.inside = False
        elif d[:1] == b"R":
            a = int.from_bytes(d[1:3], "big")
            self.out = b"W" + d[1:] + bytes(self.memory[a:a + d[3]])
        elif d[:1] == b"W" and len(d) == 4 + d[3]:
            a = int.from_bytes(d[1:3], "big")
            if a != self.drops:
                self.memory[a:a + d[3]] = d[4:]
            self.written.append(a)
            self.memory[0x0800] = 0
            self.out = b"\x06"
