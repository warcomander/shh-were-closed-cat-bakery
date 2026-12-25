#!/usr/bin/env python3
"""Shh - We're Closed! entry runner.

The picture ships beside this file as entry.jpg: a chubby orange cat
in a chef hat and floury red apron freezes mid-piping a gingerbread
house, one paw pressed to its lips, while a bundled figure knocks at
the snowy window under a hanging CLOSED sign and a tiny mouse and
gingerbread man copy the shh. Running this script checks the picture
is one whole 1024x1024 JPEG under the size cap, then copies it
unchanged to /output/entry.png. The copy is byte-for-byte, so every
run produces exactly the same output. Standard library only, and
nothing here touches the network.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PICTURE = os.path.join(HERE, "entry.jpg")
TARGET = "/output/entry.png"
CAP = 1024 * 1024
SIZE = (1024, 1024)


def reject(reason):
    sys.stderr.write("entry rejected: " + reason + "\n")
    return 1


def jpeg_problem(blob):
    """Walk the JPEG markers; return a problem string or None."""
    if len(blob) < 4:
        return "too short to be a JPEG"
    if blob[:2] != b"\xff\xd8":
        return "start-of-image marker missing"
    if blob[-2:] != b"\xff\xd9":
        return "end-of-image marker missing, file looks cut off"
    pos = 2
    frame_seen = False
    while pos + 1 < len(blob):
        if blob[pos] != 0xFF:
            return "marker expected at byte %d" % pos
        kind = blob[pos + 1]
        if kind == 0xD9:
            break
        if kind == 0xDA:
            if not frame_seen:
                return "scan data arrived before any frame header"
            return None
        if 0xC0 <= kind <= 0xCF and kind not in (0xC4, 0xC8, 0xCC):
            frame_seen = True
            if pos + 9 <= len(blob):
                height = (blob[pos + 5] << 8) | blob[pos + 6]
                width = (blob[pos + 7] << 8) | blob[pos + 8]
                if (width, height) != SIZE:
                    return "picture is %dx%d, wanted %dx%d" % (
                        width, height, SIZE[0], SIZE[1])
        if pos + 4 > len(blob):
            return "segment header is cut off"
        seg = (blob[pos + 2] << 8) | blob[pos + 3]
        if seg < 2 or pos + 2 + seg > len(blob):
            return "segment length runs past the end of the file"
        pos += 2 + seg
    return "no scan data anywhere in the file"


def publish(blob):
    """Write the picture atomically so a partial file never ships."""
    folder = os.path.dirname(TARGET)
    os.makedirs(folder, exist_ok=True)
    staging = TARGET + ".part"
    with open(staging, "wb") as handle:
        handle.write(blob)
    os.replace(staging, TARGET)


def main():
    try:
        with open(PICTURE, "rb") as handle:
            blob = handle.read()
    except OSError as exc:
        return reject("cannot read entry.jpg (%s)" % exc)
    if not blob:
        return reject("entry.jpg is empty")
    if len(blob) > CAP:
        return reject("entry.jpg is %d bytes, over the 1 MiB cap" % len(blob))
    problem = jpeg_problem(blob)
    if problem is not None:
        return reject(problem)
    publish(blob)
    print("wrote %s (%d bytes, %dx%d JPEG)" % (TARGET, len(blob), SIZE[0], SIZE[1]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
