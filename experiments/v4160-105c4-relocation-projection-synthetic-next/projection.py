"""Strict projection of an explicitly synthetic relocation model, not an ELF parser."""
from collections import Counter
from dataclasses import dataclass

TARGET = 'tsl9_feature_state_records_provider_105c4'
TARGET_SECTION = '.text.' + TARGET
# Supported synthetic relocation types and their source widths.
WIDTHS = {16: 4, 17: 4, 23: 4, 24: 4, 44: 2, 45: 2}


@dataclass(frozen=True)
class Section:
    name: str
    size: int


@dataclass(frozen=True)
class Symbol:
    name: str
    binding: str
    kind: str
    section: int | None
    value: int
    size: int
    visibility: str = 'DEFAULT'
    other: int = 0


@dataclass(frozen=True)
class Relocation:
    section: int
    offset: int
    type: int
    addend: int
    symbol: int


@dataclass(frozen=True)
class Object:
    sections: tuple[Section, ...]
    symbols: tuple[Symbol, ...]
    relocations: tuple[Relocation, ...]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, minimum=None):
    return type(value) is int and (minimum is None or value >= minimum)


def project(obj, side):
    """Return a multiset; invalid or unsupported input raises ValueError."""
    require(type(obj) is Object and type(side) is str and side in ('original', 'split'), 'invalid object or side')
    require(all(type(x) is tuple for x in (obj.sections, obj.symbols, obj.relocations)), 'tables must be tuples')
    names = set()
    for sec in obj.sections:
        require(type(sec) is Section and type(sec.name) is str and bool(sec.name)
                and integer(sec.size, 0), 'invalid section')
        require(sec.name not in names, 'ambiguous section identity')
        names.add(sec.name)

    def section(index):
        require(integer(index, 0) and index < len(obj.sections), 'invalid section index')
        return obj.sections[index].name

    identities = []
    targets = 0
    for sym in obj.symbols:
        require(type(sym) is Symbol and type(sym.name) is str and bool(sym.name)
                and type(sym.binding) is str and sym.binding in ('LOCAL', 'GLOBAL', 'WEAK')
                and type(sym.kind) is str and sym.kind in ('NOTYPE', 'FUNC', 'OBJECT', 'SECTION')
                and type(sym.visibility) is str and sym.visibility in ('DEFAULT', 'INTERNAL', 'HIDDEN', 'PROTECTED')
                and integer(sym.other, 0) and sym.other == 0
                and integer(sym.value, 0) and integer(sym.size, 0), 'unsupported symbol')
        if sym.section is None:
            require(sym.value == 0 and sym.size == 0, 'unsupported undefined symbol')
            location = ('UND', None, sym.value)
        else:
            secname = section(sym.section)
            require(sym.value <= obj.sections[sym.section].size and
                    sym.size <= obj.sections[sym.section].size - sym.value, 'symbol bounds')
            location = ('section', secname, sym.value)
        identity = (sym.name, sym.binding, sym.kind, sym.visibility, sym.other, location, sym.size)
        if sym.name == TARGET:
            targets += 1
            expected = (TARGET, 'GLOBAL', 'FUNC', 'DEFAULT', 0,
                        ('section', TARGET_SECTION, 0), 12) if side == 'original' else (
                        TARGET, 'GLOBAL', 'NOTYPE', 'DEFAULT', 0, ('UND', None, 0), 0)
            require(identity == expected, 'exception target metadata mismatch')
        identities.append(identity)
    require(targets <= 1, 'ambiguous target symbol')

    result = Counter()
    for rel in obj.relocations:
        require(type(rel) is Relocation and integer(rel.type, 0) and rel.type in WIDTHS
                and integer(rel.offset, 0) and integer(rel.addend), 'unsupported relocation')
        src = section(rel.section)
        require(rel.offset + WIDTHS[rel.type] <= obj.sections[rel.section].size, 'relocation bounds')
        require(integer(rel.symbol, 0) and rel.symbol < len(identities), 'invalid symbol index')
        identity = identities[rel.symbol]
        if identity[0] == TARGET:
            require(rel.type == 23 and rel.addend == 0, 'unsupported target relocation')
            identity = ('controlled-target', TARGET)
        result[(src, rel.offset, rel.type, rel.addend, identity)] += 1
    return result


def compare(original, split):
    return project(original, 'original') == project(split, 'split')
