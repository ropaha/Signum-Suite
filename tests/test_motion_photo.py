"""Motion Photo metadata must not cause quadratic scans."""
import struct
from tb2.structure_modern import motion_photo_size


def box(kind, payload=b""):
    return struct.pack(">I4s", 8 + len(payload), kind) + payload


def test_valid_motion_photo():
    video = box(b"ftyp", b"isom" + bytes(4)) + box(b"mdat") + box(b"moov")
    item = (b'<rdf:li Item:Semantic="MotionPhoto" Item:Mime="video/mp4" '
            + f'Item:Length="{len(video)}"'.encode() + b'></rdf:li>')
    data = b"\xff\xd8\xff" + b'GCamera:MotionPhoto="1"' + item + b"\xff\xd9" + video
    assert motion_photo_size(data, 0, len(data)) == len(video)
    duplicate = data.replace(item, item + item)
    assert motion_photo_size(duplicate, 0, len(duplicate)) is None


def test_unclosed_motion_photo_items():
    data = b'GCamera:MotionPhoto="1"' + b'<rdf:li>' * 32768
    assert motion_photo_size(data, 0, len(data)) is None
    data = b'GCamera:MotionPhoto="1"' + b'<rdf:li ' * 32768 + b'</rdf:li>'
    assert motion_photo_size(data, 0, len(data)) is None
