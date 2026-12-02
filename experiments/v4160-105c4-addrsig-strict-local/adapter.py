"""Fail-closed adapter for trusted probe.inspect parsed ELF32 ET_REL output."""

from collections import Counter

FIELDS = ('name', 'value', 'size', 'bind', 'type', 'other', 'shndx', 'section')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value, maximum):
    return type(value) is int and 0 <= value <= maximum


def identities(obj):
    """Return object-scoped identities in addrsig order, or raise ValueError.

    Input must be the unmodified output of inspect on an ET_REL; this function
    validates its relevant consistency, not the original ELF bytes.
    """
    try:
        return _identities(obj)
    except (KeyError, TypeError, IndexError, OverflowError) as exc:
        raise ValueError('missing or malformed metadata') from exc


def _identities(obj):
    require(type(obj) is dict, 'parsed object')
    digest = obj['sha256']
    require(type(digest) is str and len(digest) == 64 and all(c in '0123456789abcdef' for c in digest), 'object digest')
    sections, symbols, sig = obj['sections'], obj['symbols'], obj['addrsig']
    require(type(sections) is list and type(symbols) is list and type(sig) is dict, 'inventories')
    for i, sec in enumerate(sections):
        require(type(sec) is dict and type(sec['index']) is int and sec['index'] == i and type(sec['name']) is str and number(sec['type'], 0xffffffff), 'section metadata')
    ti = obj['symtab_index']
    require(number(ti, len(sections)-1) and ti != 0, 'symtab index')
    require([s['index'] for s in sections if s['type'] == 2] == [ti], 'symtab inventory')
    tab = sections[ti]
    require(tab['entsize'] == 16 and type(tab['entsize']) is int and type(tab['size']) is int and tab['size'] == 16 * len(symbols), 'symtab size')
    require(number(tab['link'], len(sections)-1) and sections[tab['link']]['type'] == 3, 'symtab link')
    si = sig['section']
    require(number(si, len(sections)-1), 'addrsig section')
    candidates = [s['index'] for s in sections if s['type'] == 0x6fff4c03 or s['name'] == '.llvm_addrsig']
    require(candidates == [si], 'addrsig inventory')
    sec = sections[si]
    require(sec['type'] == 0x6fff4c03 and sec['name'] == '.llvm_addrsig', 'addrsig type')
    require(type(sig['link']) is int and sig['link'] == ti and type(sec['link']) is int and sec['link'] == ti, 'addrsig link')
    raw = sig['raw']
    require(type(raw) is str and len(raw) % 2 == 0 and all(c in '0123456789abcdef' for c in raw) and sec['raw'] == raw, 'addrsig raw')
    data = bytes.fromhex(raw)
    require(type(sec['size']) is int and sec['size'] == len(data), 'addrsig size')
    keys = []
    for i, symbol in enumerate(symbols):
        require(type(symbol) is dict and type(symbol['index']) is int and symbol['index'] == i, 'symbol index')
        require(type(symbol['name']) is str and type(symbol['section']) is str, 'symbol strings')
        for field, maximum in (('value', 0xffffffff), ('size', 0xffffffff), ('bind', 15), ('type', 15), ('other', 255), ('shndx', 65535)):
            require(number(symbol[field], maximum), 'symbol metadata')
        idx = symbol['shndx']
        require(idx < len(sections) or idx in (0xfff1, 0xfff2), 'symbol section index')
        section = sections[idx]['name'] if idx < len(sections) else {0xfff1: 'SHN_ABS', 0xfff2: 'SHN_COMMON'}[idx]
        require(symbol['section'] == section, 'symbol section')
        keys.append(tuple(symbol[f] for f in FIELDS))
    counts = Counter(keys)
    entries = sig['entries']
    require(type(entries) is list, 'entries')
    decoded = []
    pos = 0
    while pos < len(data):
        start = pos
        value = 0
        for n in range(5):
            require(pos < len(data), 'ULEB truncated')
            b = data[pos]; pos += 1
            require(n != 4 or b <= 15, 'ULEB32 overflow')
            value |= (b & 127) << (7*n)
            if b < 128:
                break
        else:
            raise ValueError('ULEB32 overflow')
        decoded.append((start, data[start:pos].hex(), value))
    require(len(decoded) == len(entries), 'entry count')
    result = []
    for entry, (offset, encoded, index) in zip(entries, decoded):
        require(type(entry) is dict and type(entry['offset']) is int and entry['offset'] == offset and entry['bytes'] == encoded and type(entry['index']) is int and entry['index'] == index, 'entry metadata')
        require(index < len(symbols), 'addrsig index')
        candidate = entry['numeric_symtab_candidate']
        symbol = symbols[index]
        require(type(candidate) is dict and all(type(candidate[f]) is type(symbol[f]) for f in ('index', *FIELDS)) and candidate == symbol and entry['resolution'] == 'linked', 'entry resolution')
        require(counts[keys[index]] == 1, 'ambiguous symbol metadata')
        result.append((digest, ti, index, keys[index]))
    return tuple(result)
