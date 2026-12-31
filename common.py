"""Shared by the window and the radio module: errors, and checks on the channels sent from the window."""

from collections import namedtuple
from decimal import Decimal, InvalidOperation


class RadioError(Exception):
    """Something the user should read as plain text."""


Channel = namedtuple("Channel", "number name rx tx power rx_tone tx_tone raw")  # rx, tx in Hz; tx is None: receive only

NO_TONE = b"\xff\xff"
UNKNOWN_TONE = "?"  # the radio holds something that is not in TONES. It is kept as it is
CTCSS = """67.0 69.3 71.9 74.4 77.0 79.7 82.5 85.4 88.5 91.5 94.8 97.4 100.0 103.5 107.2 110.9 114.8 118.8 123.0 127.3
    131.8 136.5 141.3 146.2 151.4 156.7 159.8 162.2 165.5 167.9 171.3 173.8 177.3 179.9 183.5 186.2 189.9 192.8 196.6 199.5
    203.5 206.5 210.7 218.1 225.7 229.1 233.6 241.8 250.3 254.1""".split()
DCS = """023 025 026 031 032 036 043 047 051 053 054 065 071 072 073 074 114 115 116 122 125 131 132 134 143 145 152 155 156
    162 165 172 174 205 212 223 225 226 243 244 245 246 251 252 255 261 263 265 266 271 274 306 311 315 325 331 332 343 346
    351 356 364 365 371 411 412 413 423 431 432 445 446 452 454 455 462 464 465 466 503 506 516 523 526 532 546 565 606 612
    624 627 631 632 654 662 664 703 712 723 731 732 734 743 754""".split()
TONES = CTCSS + [f"D{code}{polarity}" for polarity in "NI" for code in DCS]  # N is normal, I is inverted


def to_hz(text):
    try:
        return int(Decimal(str(text).strip().replace(",", ".")) * 1_000_000)
    except (InvalidOperation, ValueError, OverflowError):
        raise RadioError(f'"{text}" is not a frequency. Write it like 155.425.') from None


def to_mhz(hz):
    whole, rest = divmod(hz, 1_000_000)
    return f"{whole}.{f'{rest:06d}'.rstrip('0').ljust(3, '0')}"


def to_tone(text):
    tone = str(text or "").strip().upper().replace(",", ".")
    tone += ".0" if tone.isdecimal() else ""
    if tone not in ("", UNKNOWN_TONE, *TONES):
        raise RadioError(f'"{text}" is not a tone. Use CTCSS like 67.0, or DCS like D023N or D023I.')
    return tone


def check(channels, count, name_length, mhz, blank):
    """Validates the list from the window and yields Channels. Everything after this can trust the values."""
    used = set()
    for c in channels:
        number, name = c.get("number"), str(c.get("name", ""))
        if not isinstance(number, int) or not 1 <= number <= count:
            raise RadioError(f"Slot {number} does not exist. Use 1-{count}.")
        if number in used:
            raise RadioError(f"Slot {number} is used twice.")
        used.add(number)
        if not (name.isascii() and name.isprintable() and name_length[0] <= len(name.strip())
                and len(name) <= name_length[1]):
            raise RadioError(f"Slot {number}: the name must be {name_length[0]}-{name_length[1]} characters, A-Z and 0-9.")
        try:
            rx = to_hz(c.get("rx"))
            tx = None if c.get("tx") is None else to_hz(c["tx"])
            rx_tone, tx_tone = to_tone(c.get("rx_tone")), to_tone(c.get("tx_tone"))
        except RadioError as e:
            raise RadioError(f"Slot {number}: {e}") from None
        for hz in (rx, tx):
            if hz is not None and (not mhz[0] * 1_000_000 <= hz <= mhz[1] * 1_000_000 or hz % 10):
                raise RadioError(f"Slot {number}: {to_mhz(hz)} MHz is outside {mhz[0]}-{mhz[1]} MHz.")
        if c.get("power") not in ("high", "low"):
            raise RadioError(f"Slot {number}: choose high or low power.")
        try:
            raw = bytes.fromhex(c.get("raw") or blank.hex())
        except (TypeError, ValueError):
            raw = b""
        if len(raw) != len(blank):
            raise RadioError(f"Slot {number} is damaged. Read the radio again.")
        yield Channel(number, name, rx, tx, c["power"], rx_tone, tx_tone, raw)
