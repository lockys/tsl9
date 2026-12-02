"""Extract only explicitly mapped diagnostic sections; never a firmware image."""
import hashlib

RANGES = [(0x8000, 0x14056), (0x14c8a, 0x1a69c), (0x1a6a0, 0x1ac00)]


def collect(elf, source, placements):
    rows = []
    outputs = set()
    for name, (output, address) in placements.items():
        if output in outputs or name not in source.byname or output not in elf.byname:
            raise ValueError('Missing or duplicate mapped section: ' + name)
        outputs.add(output)
        section, original = elf.byname[output], source.byname[name]
        size = original['size']
        if (not size or section['address'] != address or section['size'] != size or
                section['type'] != 1 or not section['flags'] & 2):
            raise ValueError('Mapped address, length or type mismatch: ' + name)
        data = elf.data(section)
        if len(data) != size:
            raise ValueError('Truncated mapped section: ' + name)
        rows.append((address, size, data))
    rows.sort(key=lambda row: (row[0], row[1]))
    spans, payload = [], bytearray()
    for address, size, data in rows:
        end = address + size
        if not any(lo <= address < end <= hi for lo, hi in RANGES):
            raise ValueError('Section outside selected ranges')
        if spans and address < spans[-1][1]:
            raise ValueError('Overlapping mapped sections')
        if spans and address == spans[-1][1]:
            spans[-1] = (spans[-1][0], end)
        else:
            spans.append((address, end))
        payload.extend(data)
    if spans != RANGES or len(payload) != 73672:
        raise ValueError('Selected coverage incomplete')
    return bytes(payload)


def compare(actual, baseline, digest, artifact=None):
    if actual != baseline:
        raise ValueError('Replay selected bytes differ from baseline ELF')
    if hashlib.sha256(actual).hexdigest() != digest:
        raise ValueError('Selected bytes digest differs')
    if artifact is not None and actual != artifact:
        raise ValueError('Selected bytes differ from build-source-spans artifact')
