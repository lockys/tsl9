"""Local synthetic W frames only. Not device authorization; never transmit or flash.

Input must be the immutable bytes returned by ota_verified_bytes_offline.verify_and_read.
The local SHA pin is a regression guard, not proof of origin or device compatibility.
The frame profile follows tests/test_ota_full_image_contract.py, not captured traffic.
"""
import hashlib

SIZE = 76800
PAGE_SIZE = 1024
COUNT = 75
SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'


def _image(data):
    if type(data) is not bytes or len(data) != SIZE or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('expected immutable pinned verified image bytes')


def generate(verified_bytes):
    """Return 75 immutable synthetic frames; no paths or transports are accepted."""
    _image(verified_bytes)
    frames = []
    for i in range(COUNT):
        payload = i.to_bytes(2, 'big') + verified_bytes[i * PAGE_SIZE:(i + 1) * PAGE_SIZE]
        body = b'\x57' + len(payload).to_bytes(2, 'big') + payload
        frames.append(b'\x55\x7f' + body + bytes([sum(body) & 255]))
    return tuple(frames)


def reassemble(frames, verified_bytes):
    """Validate every frame and exact content against the verified snapshot."""
    _image(verified_bytes)
    frames = tuple(frames)
    if len(frames) != COUNT:
        raise ValueError('frame count')
    pages = []
    for i, frame in enumerate(frames):
        if (type(frame) is not bytes or len(frame) != 1032 or frame[:5] != b'\x55\x7f\x57\x04\x02'
                or frame[5:7] != i.to_bytes(2, 'big') or sum(frame[2:-1]) & 255 != frame[-1]):
            raise ValueError('invalid frame, index or checksum')
        pages.append(frame[7:-1])
    result = b''.join(pages)
    if result != verified_bytes:
        raise ValueError('frame contents differ from verified bytes')
    return result
