#!/usr/bin/env python3
"""Verify that a built static SDL3 archive defines every symbol SpicaUI requires."""

import argparse
import struct
import subprocess
import sys


def read_nm_symbols(command, strip_underscore=False, strip_version=False):
    out = subprocess.check_output(command, text=True)
    exports = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[-2] in ("T", "D", "B", "R", "S", "W"):
            name = parts[-1].lstrip("_") if strip_underscore else parts[-1]
            exports.add(name.split("@")[0] if strip_version else name)
    return exports


def read_macos_exports(binary):
    return read_nm_symbols(["nm", "-gU", binary], strip_underscore=True)


def read_linux_exports(binary):
    return read_nm_symbols(["nm", "-g", "--defined-only", binary], strip_version=True)


def read_windows_exports(binary):
    with open(binary, "rb") as f:
        data = f.read()

    if not data.startswith(b"!<arch>\n"):
        raise ValueError("not a COFF archive")

    pos = 8
    while pos + 60 <= len(data):
        header = data[pos:pos + 60]
        name = header[:16].decode("ascii").strip()
        try:
            size = int(header[48:58].decode("ascii").strip())
        except ValueError as exc:
            raise ValueError("invalid archive member header") from exc
        body = data[pos + 60:pos + 60 + size]
        if name == "/":
            count = struct.unpack_from(">I", body, 0)[0]
            names = body[4 + count * 4:]
            exports = set()
            offset = 0
            for _ in range(count):
                end = names.index(b"\0", offset)
                exports.add(names[offset:end].decode("ascii", errors="replace"))
                offset = end + 1
            return exports
        pos += 60 + size + (size & 1)

    raise ValueError("COFF archive has no linker member")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--platform", choices=("macos", "linux", "windows"), required=True)
    parser.add_argument("--binary", required=True)
    parser.add_argument("--symbols", required=True)
    args = parser.parse_args()

    with open(args.symbols, encoding="utf-8") as f:
        required = [line.strip() for line in f if line.strip() and not line.startswith("#")]

    if args.platform == "macos":
        exports = read_macos_exports(args.binary)
    elif args.platform == "linux":
        exports = read_linux_exports(args.binary)
    else:
        exports = read_windows_exports(args.binary)
    missing = sorted(set(required) - exports)
    print(f"{args.platform}: {len(exports)} defined, {len(required)} required")
    if missing:
        print("missing symbols:")
        for name in missing:
            print("  " + name)
        return 1
    print("all required symbols are defined")
    return 0


if __name__ == "__main__":
    sys.exit(main())
