"""Run via pw-jack in a user session. Never start a separate JACK server."""
import ctypes as c
from pathlib import Path
import sys

jack = c.CDLL("libjack.so.0")
expected = Path(sys.argv[1]).resolve().parent.parent / "lib/libjack.so.0"
if not expected.is_file() or not any(
    line.rstrip().endswith(" " + str(expected.resolve()))
    for line in Path("/proc/self/maps").read_text().splitlines()
):
    sys.exit("Loaded JACK library does not match the PipeWire wrapper")

jack.jack_client_open.argtypes = [c.c_char_p, c.c_uint, c.POINTER(c.c_uint)]
jack.jack_client_open.restype = c.c_void_p
for name in ("jack_activate", "jack_deactivate", "jack_client_close", "jack_get_sample_rate"):
    getattr(jack, name).argtypes = [c.c_void_p]
status = c.c_uint()
client = jack.jack_client_open(b"nixos-jack-check", 1, c.byref(status))  # JackNoStartServer
if not client:
    sys.exit(f"JACK connection failed, status {status.value:#x}")
try:
    if jack.jack_activate(client):
        sys.exit("JACK activation failed")
    rate = jack.jack_get_sample_rate(client)
    if rate <= 0 or jack.jack_deactivate(client):
        sys.exit("Invalid JACK sample rate or deactivation failure")
    print(f"PipeWire JACK client active at {rate} Hz")
finally:
    if jack.jack_client_close(client):
        sys.exit("JACK client close failed")
