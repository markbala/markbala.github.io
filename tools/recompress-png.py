#!/usr/bin/env python3
"""Recompress PNG image data without changing pixels or ancillary chunks."""
import argparse
import struct
import zlib
from pathlib import Path

SIGNATURE = b'\x89PNG\r\n\x1a\n'


def chunks(data):
    if not data.startswith(SIGNATURE):
        raise ValueError('not a PNG')
    offset = len(SIGNATURE)
    while offset < len(data):
        size = struct.unpack_from('>I', data, offset)[0]
        kind = data[offset + 4:offset + 8]
        payload = data[offset + 8:offset + 8 + size]
        crc = struct.unpack_from('>I', data, offset + 8 + size)[0]
        if zlib.crc32(kind + payload) != crc:
            raise ValueError('invalid PNG chunk CRC')
        yield kind, payload
        offset += size + 12


def pack(kind, payload):
    return (struct.pack('>I', len(payload)) + kind + payload
            + struct.pack('>I', zlib.crc32(kind + payload)))


def recompress(original):
    parts = list(chunks(original))
    pixels = zlib.decompress(b''.join(data for kind, data in parts if kind == b'IDAT'))
    compressed = zlib.compress(pixels, level=9)
    result = bytearray(SIGNATURE)
    written = False
    for kind, data in parts:
        if kind == b'IDAT':
            if written:
                continue
            data, written = compressed, True
        result.extend(pack(kind, data))
    return bytes(result) if len(result) < len(original) else original


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('images', nargs='+', type=Path)
    for path in parser.parse_args().images:
        original = path.read_bytes()
        result = recompress(original)
        if result != original:
            path.write_bytes(result)
        print(f'{path}: {len(original)} -> {len(result)} bytes')


if __name__ == '__main__':
    main()
