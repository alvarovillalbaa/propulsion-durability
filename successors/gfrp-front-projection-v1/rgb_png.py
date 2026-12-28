"""Read the publisher's bounded, noninterlaced 8-bit RGB PNGs."""

import struct
import zlib

from gray_png import SIGNATURE,need,paeth


def unfilter_rgb(mode,data,above):
    if mode == 0:
        return data
    recovered = bytearray(data)
    for k,value in enumerate(data):
        x = recovered[k-3] if k >= 3 else 0
        y = above[k]
        z = above[k-3] if k >= 3 else 0
        if mode == 1:
            predictor = x
        elif mode == 2:
            predictor = y
        elif mode == 3:
            predictor = (x+y)//2
        elif mode == 4:
            predictor = paeth(x,y,z)
        else:
            raise ValueError("known PNG filter")
        recovered[k] = (value+predictor)&255
    return bytes(recovered)


def rows(path,size):
    payload = path.read_bytes()
    need(payload.startswith(SIGNATURE),"literal PNG signature")
    w,h = size
    offset = len(SIGNATURE)
    chunks = []
    finished = False
    while offset < len(payload):
        length,kind = struct.unpack_from(">I4s",payload,offset)
        start = offset+8
        end = start+length
        data = payload[start:end]
        crc, = struct.unpack_from(">I",payload,end)
        need(zlib.crc32(kind+data) == crc,"valid RGB PNG chunk")
        if offset == len(SIGNATURE):
            need(kind == b"IHDR" and data == struct.pack(">IIBBBBB",w,h,8,2,0,0,0),"native RGB raster")
        elif kind == b"IDAT":
            chunks.append(data)
        elif kind == b"IEND":
            need(not length and end+4 == len(payload),"exact RGB PNG terminator")
            finished = True
        offset = end+4
    span = 3*w+1
    dec = zlib.decompressobj()
    pixels = dec.decompress(b"".join(chunks),h*span+1)
    need(finished and dec.eof and not dec.unused_data and len(pixels) == h*span,"exact bounded native raster")
    above = bytes(span-1)
    for index in range(0,len(pixels),span):
        above = unfilter_rgb(pixels[index],pixels[index+1:index+span],above)
        yield above
