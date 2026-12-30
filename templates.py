"""Ready-made channel lists. Sources and rules are in docs/channels.md."""

# title, note shown when the list is added, and channels: 4 character name, 6 character name, MHz, transmit MHz if different
_LISTS = [
    ("Hunting, Sweden", "Transmitting is only allowed in Sweden.", [
        ("Sv01", "SVE 1", "155.425"), ("Sv02", "SVE 2", "155.475"), ("Sv03", "SVE 3", "155.500"),
        ("Sv04", "SVE 4", "155.525"), ("Sv05", "SVE 5", "156.000"), ("Sv06", "SVE 6", "155.400"),
        ("Sv07", "SVE 7", "155.450")]),
    ("Hunting, Norway", "Transmitting requires the hunting radio licence from NJFF.", [
        ("No01", "JAKT 1", "143.900"), ("No02", "JAKT 2", "139.400"), ("No03", "JAKT 3", "143.350"),
        ("No04", "JAKT 4", "138.850"), ("No05", "JAKT 5", "143.250"), ("No06", "JAKT 6", "138.750")]),
    ("Maritime VHF", "Transmitting requires a maritime radio licence and a certificate. "
                     "Channel 16 is for distress and calling.", [
        ("MA16", "VHF 16", "156.800"), ("MA12", "VHF 12", "156.600"), ("MA06", "VHF 06", "156.300"),
        ("L 01", "VHF L1", "155.500"), ("L 02", "VHF L2", "155.525"), ("L 03", "VHF L3", "155.650")]),
    ("Sikringsradio direct, Norway", "Transmitting is only for registered radios with a subscription. "
                                     "This radio cannot send the emergency call.", [
        ("Si03", "SIK 3", "139.225"), ("Si04", "SIK 4", "143.725"), ("Si06", "SIK 6", "139.375"),
        ("Si09", "SIK 9", "143.775")]),
    ("Sikringsradio via base station, Norway", "Only useful within range of a base station. Transmitting is only for registered "
                                               "radios with a subscription. This radio cannot send the emergency call.", [
        ("Si02", "SIK 2", "143.800", "139.300"), ("Si05", "SIK 5", "143.700", "139.200"),
        ("Si07", "SIK 7", "143.750", "139.250"), ("Si08", "SIK 8", "143.775", "139.275"),
        ("Si10", "SIK 10", "143.675", "139.175"), ("Si11", "SIK 11", "143.550", "139.050"),
        ("Si12", "SIK 12", "143.850", "139.350"), ("S12A", "SIK12A", "143.625", "139.125"),
        ("S12B", "SIK12B", "143.825", "139.325"), ("S12C", "SIK12C", "143.575", "139.075"),
        ("Si13", "SIK 13", "143.525", "139.025")]),
    ("Sanking (livestock gathering), Norway", "Transmitting is only for registered radios with a subscription.", [
        ("SA01", "SANK 1", "143.125"), ("SA02", "SANK 2", "138.625")]),
]


def for_radio(name_length):
    return [{"title": title, "note": note, "channels": [
                {"name": short if name_length < 6 else long, "rx": rx, "tx": (tx or [rx])[0]}
                for short, long, rx, *tx in channels]} for title, note, channels in _LISTS]
