# Hunter F5: protocol and memory

Confirmed on one Hunter F5 140/155 MHz in December 2026, both reading and writing, unless a line says otherwise.
The start word comes from the PC software of a related radio, the Argut A-24 LED. That software was only read, never run.

## Connection

- 3.5 mm socket: sleeve is ground, ring is data, tip is the speaker.
- 9600 baud, 8N1. The ring carries both directions. The radio holds it at 3.3 V, and the cable only pulls it to ground.
- The 2.5 mm socket is microphone and PTT, held at 5 V. The Biltema 40-979 cable makes the F5 transmit when it is plugged in there.

## Messages

| Computer sends | Radio answers |
|---|---|
| `SXOGZAO` | `06` |
| `02` | `50 33 32 30 37 33 F8 FF` (`P32073`) |
| `06` | `06` |
| `52`, address (two bytes, high first), `40` | `57`, the same address and length, 64 bytes. The computer confirms with `06`, and the radio answers `06` |
| `57`, address, `10`, 16 bytes | `06` |
| `45` (`E`) | leaves programming mode |

After `E` the radio does not answer the start word for 1.5 to 2 seconds, so the program waits 2.5 seconds between two sessions.

**Never send `Erase` or `End`.** The related software uses those words to replace the firmware.

## Memory, 8192 bytes

| Address | Content | Written by this program |
|---|---|---|
| `0x0010` + 16 × (channel − 1) | channels 1–99 | yes |
| `0x0720`–`0x0768` | settings, not mapped | no |
| `0x0750` | start-up text, 16 bytes padded with `00`. `F5` from the factory | no |
| `0x0780` | band limits, 136–174 MHz | no |
| `0x07A0`–`0x07DF` | probably calibration | never |
| `0x0800` | selected channel, counted from 0. The radio changes it by itself, so verification skips it | no |
| `0x1010` + 16 × (channel − 1) | channel names, 16 bytes padded with `00`. The display shows four characters | yes |

## Channel, 16 bytes

| Byte | Content |
|---|---|
| 0–3 | receive frequency, BCD in units of 10 Hz, least significant pair first: `00 25 54 15` is 155.425 MHz |
| 4–7 | transmit frequency, same format |
| 8–9 | receive tone, least significant byte first. `FF FF` is none. CTCSS is the tone times ten: `9E 02` is 670, or 67.0 Hz. DCS is the octal code plus `0x2800`, or `0xA800` when inverted: `13 28` is D023N. Read from the related software. CTCSS has been confirmed on the air, with the same tone in both fields |
| 10–11 | transmit tone, same format |
| 12 | `00` from the factory |
| 13 | bits 5–6: power, 0 is low and 1 is high. Bit 4: 0 is 12.5 kHz, 1 is 25 kHz. `30` from the factory. **Read from the related software, not measured on the air** |
| 14–15 | `00 FF` from the factory. Bit 0 of byte 14 is probably “include in scan” |

An empty channel is only `FF`.
