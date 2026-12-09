"""Version dieser Hangar-Installation (Agents melden sie dem Dashboard; ein Code-Update vergleicht damit)."""
VERSION = "0.2.18"


def parse(v):
    try:
        return tuple(int(x) for x in str(v).split("-")[0].split("."))
    except ValueError:
        return ()
