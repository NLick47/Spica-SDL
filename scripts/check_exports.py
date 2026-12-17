#!/usr/bin/env python3
"""Verify that a built SDL3 binary exports every symbol SpicaUI requires."""

import argparse
import struct
import subprocess
import sys


def read_macos_exports(binary):
    out = subprocess.check_output(["nm", "-gU", binary], text=True)
    exports = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[-2] in ("T", "D", "B", "S"):
            exports.add(parts[-1].lstrip("_"))
    return exports


def read_linux_exports(binary):
    out = subprocess.check_output(["nm", "-D", "--defined-only", binary], text=True)
    exports = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[-2] in ("T", "D", "B", "R", "W"):
            exports.add(parts[-1].split("@")[0])
    return exports


def read_c_string(data, offset):
    end = data.index(b"\0", offset)
    return data[offset:end].decode("ascii", errors="replace")


def read_windows_exports(binary):
    with open(binary, "rb") as f:
        data = f.read()

    if data[:2] != b"MZ":
        raise ValueError("not a PE file")
    pe_offset = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe_offset:pe_offset + 4] != b"PE\0\0":
        raise ValueError("missing PE signature")
    coff = pe_offset + 4
    section_count = struct.unpack_from("<H", data, coff + 2)[0]
    optional_size = struct.unpack_from("<H", data, coff + 16)[0]
    optional = coff + 20
    magic = struct.unpack_from("<H", data, optional)[0]
    if magic == 0x20B:  # PE32+
        data_dir = optional + 112
    elif magic == 0x10B:  # PE32
        data_dir = optional + 96
    else:
        raise ValueError(f"unknown PE magic 0x{magic:x}")
    export_rva, export_size = struct.unpack_from("<II", data, data_dir)
    if export_rva == 0 or export_size == 0:
        raise ValueError("PE has no export table")

    sections = []
    sec = optional + optional_size
    for _ in range(section_count):
        virtual_size, virtual_addr, raw_size, raw_ptr = struct.unpack_from("<IIII", data, sec + 8)
        sections.append((virtual_addr, max(virtual_size, raw_size), raw_ptr))
        sec += 40

    def rva_to_offset(rva):
        for va, size, raw in sections:
            if va <= rva < va + size:
                return raw + (rva - va)
        raise ValueError(f"RVA 0x{rva:x} outside sections")

    exp = rva_to_offset(export_rva)
    number_of_names = struct.unpack_from("<I", data, exp + 24)[0]
    names_rva = struct.unpack_from("<I", data, exp + 32)[0]
    names_off = rva_to_offset(names_rva)
    exports = set()
    for i in range(number_of_names):
        name_rva = struct.unpack_from("<I", data, names_off + i * 4)[0]
        exports.add(read_c_string(data, rva_to_offset(name_rva)))
    return exports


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
    print(f"{args.platform}: {len(exports)} exported, {len(required)} required")
    if missing:
        print("missing symbols:")
        for name in missing:
            print("  " + name)
        return 1
    print("all required symbols are exported")
    return 0


if __name__ == "__main__":
    sys.exit(main())
