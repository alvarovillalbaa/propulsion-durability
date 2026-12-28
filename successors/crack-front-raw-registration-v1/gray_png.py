"""Read a bounded region from the publisher's 8-bit grayscale PNG format."""

import struct
import zlib

SIGNATURE = b"\x89PNG\r\n\x1a\n"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def paeth(left, above, diagonal):
    p = left + above - diagonal
    a, b, c = abs(p - left), abs(p - above), abs(p - diagonal)
    if a <= b and a <= c:
        return left
    return above if b <= c else diagonal


def unfilter(mode, row, above):
    if mode == 0:
        return row
    if mode == 2:
        return bytes((a + b) & 255 for a, b in zip(row, above, strict=True))
    result = bytearray(row)
    for x in range(len(row)):
        left = result[x - 1] if x else 0
        top_left = above[x - 1] if x else 0
        if mode == 1:
            correction = left
        elif mode == 3:
            correction = (left + above[x]) // 2
        elif mode == 4:
            correction = paeth(left, above[x], top_left)
        else:
            raise ValueError("unknown PNG filter")
        result[x] = (result[x] + correction) & 255
    return bytes(result)


def crop(path, size, region):
    raw = path.read_bytes()
    need(raw.startswith(SIGNATURE), "literal PNG signature")
    index = len(SIGNATURE)
    blocks = []
    width, height = size
    found_end = False
    while index < len(raw):
        need(index + 12 <= len(raw), "complete PNG chunk header")
        (length,) = struct.unpack_from(">I", raw, index)
        stop = index + 8 + length
        need(stop + 4 <= len(raw), "complete PNG chunk body")
        kind = raw[index + 4:index + 8]
        need(zlib.crc32(raw[index + 4:stop]) == struct.unpack_from(">I", raw, stop)[0], "PNG chunk CRC")
        if index == len(SIGNATURE):
            need(kind == b"IHDR" and raw[index + 8:stop] == struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0),
                 "frozen noninterlaced grayscale format")
        elif kind == b"IDAT":
            blocks.append(raw[index + 8:stop])
        elif kind == b"IEND":
            need(length == 0 and stop + 4 == len(raw), "complete PNG terminator")
            found_end = True
        index = stop + 4
    expected = height * (width + 1)
    decompressor = zlib.decompressobj()
    data = decompressor.decompress(b"".join(blocks), expected + 1)
    need(found_end and len(data) == expected and decompressor.eof and not decompressor.unused_data,
         "exact bounded PNG raster")
    x0, y0, x1, y1 = region
    need(0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height, "registered image crop")
    rows, above = [], bytes(width)
    for y in range(y1):
        start = y * (width + 1)
        above = unfilter(data[start], data[start + 1:start + 1 + width], above)
        if y >= y0:
            rows.append(above[x0:x1])
    return rows
