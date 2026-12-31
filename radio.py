"""Hunter F5 140/155 MHz: protocol and memory. docs/protocol.md says what has been confirmed on a radio."""

import struct
import time
from contextlib import contextmanager

from common import NO_TONE, TONES, UNKNOWN_TONE, RadioError, check, to_mhz

NAME, SHORT_NAME = "Hunter F5", "f5"
CABLE = "the Arduino Uno"
BAUD, STARTUP = 9600, 2.0  # the Uno restarts when the port is opened
PAUSE = 2.5                  # between two sessions. The radio does not answer for the first 1.5 to 2 seconds
CHANNELS, NAME_LENGTH, MHZ = 99, (1, 4), (136, 174)
RECEIVE_ONLY = False         # the format is not known

SIZE = 0x2000
READ_BLOCK, BLOCK = 64, 16
NAMES = 0x1000               # channel n is at n*16, its name at 0x1000 + n*16
WRITABLE = [base + n * BLOCK for base in (0, NAMES) for n in range(1, CHANNELS + 1)]
VOLATILE = {0x0800}          # selected channel. The radio writes it by itself, also while being programmed
EMPTY = b"\xff" * 4
BLANK = EMPTY * 3 + bytes.fromhex("003000ff")  # no tones, 25 kHz, high power, like the factory channels
POWER = 0x60                 # bits 5-6 of byte 13: 0 is low, 1 is high
HIGH = 0x20
ACK = b"\x06"


def _ask(port, data, count):
    port.write(data)
    return port.read(count)


def _empty(port):
    """While the plug is out, the cable sends zeros. They pile up in the computer, where reset_input_buffer does not reach them all."""
    port.reset_input_buffer()
    end = time.monotonic() + 5
    while port.in_waiting and time.monotonic() < end:
        port.read(port.in_waiting)
        time.sleep(0.02)


@contextmanager
def session(port):
    """The radio is in programming mode inside the block, and is released whatever happens."""
    for _ in range(4):
        _empty(port)
        if _ask(port, b"SXOGZAO", 1) == ACK:
            break
    else:
        raise RadioError("The radio did not answer. Is it on, and is the 3.5 mm plug all the way in?")
    try:
        ident = _ask(port, b"\x02", 8)
        if not ident.startswith(b"P32073"):
            raise RadioError(f"This is not a Hunter F5 (it answered {ident.hex(' ') or 'nothing'}).")
        if _ask(port, ACK, 1) != ACK:
            raise RadioError("The radio stopped answering. Turn it off and on, and try again.")
        yield
    finally:
        port.write(b"E")
        time.sleep(PAUSE)


def read(port, progress):
    data = b""
    with session(port):
        for address in range(0, SIZE, READ_BLOCK):
            head = struct.pack(">HB", address, READ_BLOCK)
            answer = _ask(port, b"R" + head, 4 + READ_BLOCK)
            if len(answer) != 4 + READ_BLOCK or answer[:4] != b"W" + head or _ask(port, ACK, 1) != ACK:
                raise RadioError(f"Reading stopped at 0x{address:04X}. Check the plug and try again.")
            data += answer[4:]
            progress(len(data) / SIZE)
    if data[NAMES:] == data[:NAMES]:  # writing names would then overwrite the channels
        raise RadioError("This radio has a different memory than the F5. The program will not write to it.")
    return data


def write_block(port, address, data):
    if address not in WRITABLE:
        raise RadioError(f"0x{address:04X} must not be written.")
    if _ask(port, struct.pack(">cHB", b"W", address, BLOCK) + data, 1) != ACK:
        raise RadioError(f"The radio did not confirm 0x{address:04X}.")


def _parse_frequency(field):
    digits = field[::-1].hex()  # BCD in units of 10 Hz, least significant pair first
    return int(digits) * 10 if digits.isdigit() else None


def _pack_frequency(hz):
    return bytes.fromhex(f"{hz // 10:08d}")[::-1]


def _pack_tone(tone):
    """CTCSS is the tone times ten, DCS is the octal code plus 0x2800, or 0xA800 when inverted. Least significant byte first."""
    if not tone:
        return NO_TONE
    value = int(tone[1:4], 8) + (0xA800 if tone[4] == "I" else 0x2800) if tone[0] == "D" else int(tone.replace(".", ""))
    return value.to_bytes(2, "little")


_TONE_NAMES = {_pack_tone(tone): tone for tone in ("", *TONES)}


def read_channels(image):
    channels = []
    for number in range(1, CHANNELS + 1):
        raw = image[number * BLOCK:(number + 1) * BLOCK]
        if raw[:4] == EMPTY:
            continue
        rx, tx = _parse_frequency(raw[:4]), _parse_frequency(raw[4:8])
        if rx is None or tx is None and raw[4:8] != EMPTY:
            raise RadioError(f"Slot {number} has a format this program does not know.")
        name = image[NAMES + number * BLOCK:][:BLOCK]
        channels.append({"number": number, "name": "".join(chr(b) for b in name if 32 <= b < 127).rstrip(),
                         "rx": to_mhz(rx), "tx": None if tx is None else to_mhz(tx),
                         "power": "high" if raw[13] & POWER else "low",
                         "rx_tone": _TONE_NAMES.get(raw[8:10], UNKNOWN_TONE),
                         "tx_tone": _TONE_NAMES.get(raw[10:12], UNKNOWN_TONE), "raw": raw.hex()})
    return channels


def apply(image, channels):
    """A new memory image with exactly the channels in the list. Everything else is as in `image`."""
    new = bytearray(image)
    for number in range(1, CHANNELS + 1):
        new[number * BLOCK:(number + 1) * BLOCK] = b"\xff" * BLOCK
        new[NAMES + number * BLOCK:NAMES + (number + 1) * BLOCK] = bytes(BLOCK)
    for c in check(channels, CHANNELS, NAME_LENGTH, MHZ, BLANK):
        raw = bytearray(c.raw)  # flags we do not touch are kept
        if c.tx is None and raw[4:8] != EMPTY:
            raise RadioError(f"Slot {c.number}: receive only is not supported on the F5 yet.")
        raw[:8] = _pack_frequency(c.rx) + (EMPTY if c.tx is None else _pack_frequency(c.tx))
        for start, tone in ((8, c.rx_tone), (10, c.tx_tone)):
            if tone != UNKNOWN_TONE:
                raw[start:start + 2] = _pack_tone(tone)
        if (c.power == "high") != bool(raw[13] & POWER):
            raw[13] = raw[13] & ~POWER | (HIGH if c.power == "high" else 0)
        new[c.number * BLOCK:(c.number + 1) * BLOCK] = raw
        new[NAMES + c.number * BLOCK:NAMES + (c.number + 1) * BLOCK] = c.name.encode().ljust(BLOCK, b"\0")
    return bytes(new)
