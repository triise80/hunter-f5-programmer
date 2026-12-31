# Hunter F5 programmer

Program the hunting radio Hunter F5 140/155 MHz from your own computer, with an Arduino Uno as the cable.
You do not need to open the radio. Works on macOS, Windows and Linux.

**New to this?** Follow [the step-by-step guide](docs/step-by-step.md). It takes no experience.

![The program window](docs/window.jpg)

- Read the radio, with a backup every time
- Add, change and remove channels, up to 99
- High or low power per channel, and a separate transmit frequency if you need one
- Tones (CTCSS and DCS) per channel, for receiving and transmitting
- Ready-made lists: hunting (Sweden and Norway), maritime VHF, sikringsradio and sanking
- Restore the channels from a backup

This is a hobby project. It is not connected to Hunter, and you use it at your own risk.

## Parts

| Qty | Part | Notes |
|---|---|---|
| 1 | Arduino Uno R3 | A 5 V Nano with ATmega328P has the same pins, but has not been tried |
| 1 | USB cable for the Uno | USB A to B |
| 1 | 3.5 mm stereo plug (three contacts: tip, ring, sleeve) | With screw terminals, or cut a stereo cable in half |
| 2 | Jumper wires | For A2 and GND |

No resistors are needed. A multimeter is useful for finding the ring and the sleeve in a cut cable.

## Wiring

![Wiring diagram](docs/wiring.svg)

| Uno | 3.5 mm plug |
|---|---|
| A2 | ring |
| GND | sleeve |
| – | tip, not connected (speaker) |

**Leave the 2.5 mm socket empty.** A plug there can make the radio transmit with 5 W.

## Set up the Uno

Do this once, with the plug out of the radio. Open [arduino/radio-cable/radio-cable.ino](arduino/radio-cable/radio-cable.ino) in the
Arduino IDE, choose “Arduino Uno” and press Upload. Close the IDE afterwards, so it does not hold the port.

The same Uno program also works for the Biltema 49-260, with [other wires](https://github.com/triise80/biltema-49-260-programmer/blob/main/docs/uno-cable.md).
Both sets of wires can stay on the Uno, but connect only one radio at a time.

## Start the program

You need [Python](https://www.python.org/downloads/) 3.9 or newer. Download this repository, and then:

- **Windows:** double-click `start.bat`
- **macOS and Linux:** run `./start.sh` in a terminal

The first start downloads [pyserial](https://pypi.org/project/pyserial/) into the folder `.venv`. The window opens in your
browser, but everything runs on your own computer. To look around without a radio, add `--demo`.

On Linux your user may need access to the port: `sudo usermod -aG dialout $USER`, then log out and in.

## Program the radio

1. Plug the Uno into USB.
2. Put the 3.5 mm plug into the radio, turn it on, and press **Read from radio**.
3. Change the list, or pick a **Channel list** and press **Add these channels**. Names can be four characters. Capital letters and
   digits are easiest to read in the display.
4. Press **Write to radio**. Leave the radio and the plug alone until it says “Done”.
5. Turn the radio off and on.

If something goes wrong, open the latest backup in the window and write it to the radio.

## Tones

Tones let a radio ignore others on the same frequency. Each channel can have one of 50 CTCSS tones (`67.0`) or 104 DCS codes (`D023N`, or
`D023I` for inverted), and they can differ for receiving and transmitting. Pick from the list or type it. Empty means none.

**With a receive tone, the radio stays silent unless the other radio sends the same tone.** You can still disturb others, and be
disturbed by them.

The green light on the F5 comes on whenever something is on the channel, also when the tone keeps the speaker silent. If it blinks for no
reason, noise is opening the squelch: hold the squelch key for two seconds, turn the channel knob to a higher level, and hold the key
again to save. The F5 can also set the tone itself: hold the battery key for two seconds.

## How it protects the radio

Every write does the same steps, and stops at the first mismatch:

1. Read the whole memory twice, and save a backup when both reads are equal.
2. Write the radio's own bytes back and verify. If that fails, nothing new has been written.
3. Write only the channels you changed, and verify the whole memory.

Only channels and names are written, never settings or calibration.

## What has been tested

| | |
|---|---|
| Reading and writing | Works on a real F5, from a Mac. The Uno program has since been extended to also support the Biltema 49-260. That version has read an F5, but not written one yet |
| Low power | **Not confirmed.** The bit was found in the software of a related radio. The F5 manual lists 1 W and 5 W in the specifications, but also says the power is fixed at 5 W |
| Windows and Linux | Automatic tests only, not with a radio connected |
| Tones (CTCSS/DCS) | CTCSS works on the air: with 67.0, the F5 was silent for a radio with no tone and for one with 100.0, and opened for 67.0. DCS has not been tried |
| Receive only | Not supported yet |

The protocol and the memory map are described in [docs/protocol.md](docs/protocol.md).

## Rules

Being able to program a frequency does not mean you may transmit on it. In Norway, for example, the hunting channels require a
licence, and maritime VHF requires a licence and a certificate. The Norwegian “sikringsradio” channels are for registered users,
and transmitting there can disturb emergency calls. Sources for the lists and who may use them are in
[docs/channels.md](docs/channels.md). Check the rules where you are.

## Development

```
python3 -m unittest discover -s tests
```

`programmer.py`, `common.py`, `templates.py` and `window.html` are identical in the
[Biltema 49-260 programmer](https://github.com/triise80/biltema-49-260-programmer). Only `radio.py` and `demo.py` differ.

## License

[GPL-3.0-or-later](LICENSE)
