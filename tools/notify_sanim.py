"""Lossless SAN export for the gallery's monochrome notification frames."""
from itertools import groupby
import struct

# Glyph dimensions used in NotifyAnims.cpp. Matrix varies the intensity
# within a cell, so it uses pixel runs even though it looks like text.
CELLS = {'openai_ascii': (5, 5), 'aperture': (5, 6), 'donut': (6, 8), 'ascii_cube': (6, 8)}


def runs(frame):
    result = bytearray()
    for level, group in groupby(frame.tobytes()):
        remaining = sum(1 for _ in group)
        while remaining:
            count = min(remaining, 8 if level else 128)
            result.append(128 + (count - 1) * 16 + level - 1 if level else count - 1)
            remaining -= count
    if len(result) > 6144:
        raise ValueError('SAN frame exceeds the pixel run limit')
    return result


def text_frames(frames, width, height):
    dictionary = {}
    rows = []
    for frame in frames:
        for y in range(0, frame.height, height):
            row = []
            for x in range(0, frame.width, width):
                tile = frame.crop((x, y, x + width, y + height)).tobytes()
                if len(set(tile) - {0}) > 1:
                    raise ValueError('SAN glyph has more than one brightness')
                mask = [sum(bool(px) << i for i, px in enumerate(tile[j:j+width]))
                        for j in range(0, len(tile), width)]
                glyph = bytes([max(tile)] + mask).ljust(9, b'\0')
                row.append(dictionary.setdefault(glyph, len(dictionary)))
            rows.append(row)
    count = len(dictionary)
    bits = 2 if count <= 4 else 4 if count <= 16 else 8
    stride = (len(rows[0]) * bits + 7) // 8
    data = b''.join(sum(v << (i * bits) for i, v in enumerate(row)).to_bytes(stride, 'little')
                    for row in rows)
    return count, b''.join(dictionary) + data


def encode(name, frames, period):
    if period % 5:
        raise ValueError(f'{name} has a duration inexact in SAN ticks')
    tw, th = CELLS.get(name, (0, 0))
    if tw:
        count, data = text_frames(frames, tw, th)
    else:
        count = 0
        parts = [runs(frame) for frame in frames]
        data = b''.join(struct.pack('<H', len(part)) for part in parts) + b''.join(parts)
    w, h = frames[0].size
    header = struct.pack('<4s16s7B27x', b'SAN\0', name.encode('ascii'), len(frames),
                         period // 5, w, h, tw, th, count)
    return header + data
