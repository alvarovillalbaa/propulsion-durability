"""Bounded decoding of the publisher's truecolor PNG rasters."""

import struct
import zlib

from gray_png import SIGNATURE, need, paeth, unfilter


def rgb_rows(path, width, height):
    with path.open("rb") as f:
        need(f.read(8) == SIGNATURE, "literal PNG signature")
        packed = []
        first = True
        while True:
            prefix = f.read(8)
            need(len(prefix) == 8, "complete PNG chunk")
            size, kind = struct.unpack(">I4s", prefix)
            need(size <= 2_000_000, "bounded publisher PNG chunk")
            payload = f.read(size)
            trailer = f.read(4)
            need(len(payload) == size and len(trailer) == 4 and
                 zlib.crc32(kind + payload) == int.from_bytes(trailer, "big"), "publisher PNG checksum")
            if first:
                need(kind == b"IHDR" and payload == struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0),
                     "noninterlaced 8-bit RGB format")
                first = False
            elif kind == b"IDAT":
                packed.append(payload)
            elif kind == b"IEND":
                need(not payload and not f.read(1), "terminal PNG record")
                break
    stride = width * 3
    decompress = zlib.decompressobj()
    expected = height * (stride + 1)
    encoded = decompress.decompress(b"".join(packed), expected + 1)
    need(decompress.eof and not decompress.unused_data and len(encoded) == expected, "complete bounded RGB raster")
    rows, previous = [], bytes(stride)
    for y in range(height):
        start = y * (stride + 1)
        mode = encoded[start]
        row = encoded[start + 1:start + 1 + stride]
        if mode in (0, 2):
            previous = unfilter(mode, row, previous)
        else:
            previous = reconstruct_row(mode, row, previous)
        rows.append(previous)
    return rows


def reconstruct_row(mode, row, above):
    decoded = bytearray(row)
    need(mode in (1, 3, 4), "recognized three-byte PNG filter")
    for x, value in enumerate(row):
        left = decoded[x - 3] if x >= 3 else 0
        diagonal = above[x - 3] if x >= 3 else 0
        if mode == 1:
            term = left
        elif mode == 3:
            term = (left + above[x]) // 2
        else:
            term = paeth(left, above[x], diagonal)
        decoded[x] = (value + term) & 255
    return bytes(decoded)
