"""Shared by the window and the radio module: errors, and checks on the channels sent from the window."""

from collections import namedtuple
from decimal import Decimal, InvalidOperation


class RadioError(Exception):
    """Something the user should read as plain text."""


Channel = namedtuple("Channel", "number name rx tx power raw")  # rx and tx in Hz; tx is None for receive only


def to_hz(text):
    try:
        return int(Decimal(str(text).strip().replace(",", ".")) * 1_000_000)
    except (InvalidOperation, ValueError, OverflowError):
        raise RadioError(f'"{text}" is not a frequency. Write it like 155.425.') from None


def to_mhz(hz):
    whole, rest = divmod(hz, 1_000_000)
    return f"{whole}.{f'{rest:06d}'.rstrip('0').ljust(3, '0')}"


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
        rx = to_hz(c.get("rx"))
        tx = None if c.get("tx") is None else to_hz(c["tx"])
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
        yield Channel(number, name, rx, tx, c["power"], raw)
