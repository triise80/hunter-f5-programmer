#!/usr/bin/env python3
"""Reads and programs the radio from a window in your browser. The window is only reachable from this computer.

    python3 programmer.py          use the cable
    python3 programmer.py --demo   try it without a radio
"""

import argparse
import json
import secrets
import sys
import tempfile
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import radio
import templates
from common import TONES, RadioError

try:
    from termios import error as TermiosError  # pyserial lets this one through on macOS and Linux
except ImportError:
    TermiosError = OSError  # Windows
CABLE_ERRORS = (OSError, TermiosError)  # serial.SerialException is an OSError
FOLDER = Path(__file__).resolve().parent


class Programmer:
    def __init__(self, backups, fake=None):
        self.backups, self.fake = backups, fake
        self.lock, self.progress = threading.Lock(), {"text": "", "share": 0}
        self.port, self.path = fake, None

    def ports(self):
        if self.fake:
            return [{"path": "demo", "name": "Demo without a radio"}]
        from serial.tools.list_ports import comports
        found = list(comports())
        return [{"path": p.device, "name": f"{p.device} - {p.description}"}
                for p in [p for p in found if p.vid is not None] or found]

    def _connect(self, path):
        """The port stays open between operations: Prolific cables can lock up when it is reopened."""
        if self.fake or self.port and self.path == path:
            return
        self._disconnect()
        import serial
        if not path:
            raise RadioError(f"No cable found. Is {radio.CABLE} plugged into USB?")
        self.port, self.path = serial.Serial(path, radio.BAUD, timeout=1, write_timeout=2), path
        time.sleep(radio.STARTUP)

    def _disconnect(self):
        if self.port and not self.fake:
            port, self.port = self.port, None
            try:
                port.close()
            except CABLE_ERRORS:
                pass  # the cable is already gone

    def _read(self, text):
        self.progress = {"text": text, "share": 0}
        return radio.read(self.port, lambda share: self.progress.update(share=share))

    def _read_and_back_up(self):
        """Reads twice. Only two equal reads become a backup."""
        image, again = self._read("Reading the radio, 1 of 2"), self._read("Reading the radio, 2 of 2")
        if differences(image, again):
            raise RadioError("The two reads differ. Check the plug and try again.")
        self.backups.mkdir(exist_ok=True)
        file = self.backups / f"{time.strftime('%Y%m%d-%H%M%S')}-{radio.SHORT_NAME}.img"
        file.write_bytes(image)
        return image, file.name

    def read(self, path):
        self._connect(path)
        image, backup = self._read_and_back_up()
        return {"channels": radio.read_channels(image), "backup": backup}

    def write(self, path, channels):
        if not channels:
            raise RadioError("The list is empty. The radio needs at least one channel.")
        radio.apply(bytes(radio.SIZE), channels)  # stops on mistakes in the list before the radio is touched
        self._connect(path)
        original, backup = self._read_and_back_up()
        new = radio.apply(original, channels)
        n = radio.BLOCK
        changed = [a for a in radio.WRITABLE if new[a:a + n] != original[a:a + n]]
        if changed:
            try:
                # The round trip writes the radio's own bytes back. If that fails, nothing new has been written.
                self._write_and_verify("Test write without changes", original, radio.WRITABLE)
                self._write_and_verify("Writing the channels", new, changed)
            except (RadioError, *CABLE_ERRORS) as e:
                if not isinstance(e, RadioError):
                    self._disconnect()
                raise RadioError(f"{e} The radio may be partly written. Turn it off and on, open the backup "
                                 f"{backup} and write it to the radio.") from e
        return {"channels": radio.read_channels(new), "backup": backup, "changed": len(changed)}

    def _write_and_verify(self, text, image, addresses):
        self.progress = {"text": text, "share": 0}
        with radio.session(self.port):
            for i, a in enumerate(addresses, 1):
                radio.write_block(self.port, a, image[a:a + radio.BLOCK])
                self.progress["share"] = i / len(addresses)
        wrong = differences(self._read("Verifying the whole memory"), image)
        if wrong:
            raise RadioError(f"Verification found {len(wrong)} wrong bytes, the first at 0x{wrong[0]:04X}.")

    def list_backups(self):
        return [f.name for f in sorted(self.backups.glob("*.img"), reverse=True)] if self.backups.exists() else []

    def open_backup(self, name):
        if name not in self.list_backups():  # only files in the folder, never a path from outside
            raise RadioError("Backup not found.")
        image = (self.backups / name).read_bytes()
        if len(image) != radio.SIZE:
            raise RadioError(f"{name} is not a complete backup of a {radio.NAME}.")
        return {"channels": radio.read_channels(image), "backup": name}

    def handle(self, action, d):
        if action == "info":
            return {"name": radio.NAME, "channels": radio.CHANNELS, "name_length": radio.NAME_LENGTH[1],
                    "receive_only": radio.RECEIVE_ONLY,
                    "templates": templates.for_radio(radio.NAME_LENGTH[1]), "tones": TONES,
                    "ports": self.ports(), "backups": self.list_backups()}
        if action == "progress":
            return self.progress
        if action == "open":
            return self.open_backup(d.get("file"))
        if action not in ("read", "write"):
            raise RadioError("Unknown action.")
        if not self.lock.acquire(blocking=False):
            raise RadioError("Wait until the current operation has finished.")
        try:
            return self.read(d.get("port")) if action == "read" else self.write(d.get("port"), d["channels"])
        except CABLE_ERRORS as e:
            self._disconnect()
            raise RadioError(f"Lost contact with the cable ({e}). Unplug the USB end, plug it in and try again.") from e
        finally:
            self.lock.release()


def differences(a, b):
    return [i for i in range(radio.SIZE) if a[i] != b[i] and i not in radio.VOLATILE]


def make_server(program, key):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.split("?")[0] != "/":
                return self._send(404, b"", "text/plain")
            self._send(200, (FOLDER / "window.html").read_bytes(), "text/html; charset=utf-8")

        def do_POST(self):
            # The key stops other web pages in the same browser from controlling the radio.
            if not secrets.compare_digest(self.headers.get("X-Key", "").encode(), key.encode()):
                return self._send(403, b"{}")
            try:
                d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                status, answer = 200, program.handle(self.path.rsplit("/", 1)[-1], d)
            except RadioError as e:
                status, answer = 400, {"error": str(e)}
            self._send(status, json.dumps(answer).encode())

        def _send(self, status, data, kind="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_):
            pass

    return ThreadingHTTPServer(("127.0.0.1", 0), Handler)


def main():
    p = argparse.ArgumentParser(description=f"Programmer for {radio.NAME}.")
    p.add_argument("--demo", action="store_true", help="try it without a radio and cable")
    p.add_argument("--no-browser", action="store_true", help="only print the address")
    a = p.parse_args()
    fake, backups = None, FOLDER / "backups"
    if a.demo:
        import demo
        fake, radio.PAUSE, backups = demo.FakeRadio(), 0, Path(tempfile.mkdtemp())
    else:
        try:
            import serial  # noqa: F401
        except ImportError:
            sys.exit("pyserial is missing. Start with start.sh (macOS and Linux) or start.bat (Windows), "
                     "or run: python3 -m pip install pyserial")
    program, key = Programmer(backups, fake), secrets.token_urlsafe(16)
    server = make_server(program, key)
    address = f"http://127.0.0.1:{server.server_port}/#{key}"
    print(f"{radio.NAME}: {address}\nPress Ctrl-C here to quit.", flush=True)
    if not a.no_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        if program.lock.locked():
            print("Waiting for the radio to finish ...", flush=True)
        with program.lock:  # never in the middle of a write
            pass


if __name__ == "__main__":
    main()
