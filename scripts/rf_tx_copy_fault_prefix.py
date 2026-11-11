"""Finite synthetic byte-map fault prefixes, not a target fault model."""
from dataclasses import dataclass

END = 1 << 32


@dataclass(frozen=True)
class Result:
    memory: dict
    stores: tuple
    fault: tuple | None  # (operation, address), or None on normal finish
    offset: int  # next copy iteration; zero during prefix stores
    byte_register: int | None  # last successful copy load


def copy_prefix(memory, p, source, length, packet_type):
    """Execute against a validated private byte map; absent bytes fault on access.

    Arguments and every supplied entry are validated before execution. No address
    wraps, and this finite model intentionally does not simulate MMIO or traps.
    """
    if any(type(v) is not int or not 0 <= v < END for v in (p, source, length, packet_type)):
        raise ValueError('arguments must be u32 integers')
    if not source or p + 2 >= END or p + 2 + length > END or source + length > END:
        raise ValueError('null source or wrapping range')
    result = dict(memory)
    if any(type(a) is not int or not 0 <= a < END or type(b) is not int or not 0 <= b <= 255
           for a, b in result.items()):
        raise ValueError('invalid synthetic byte map')
    stores = []
    offset = 0
    byte_register = None

    def store(address, value):
        if address not in result:
            return False
        result[address] = value
        stores.append((address, value))
        return True

    for address, value in ((p, packet_type & 255), (p + 1, length & 255)):
        if not store(address, value):
            return Result(result, tuple(stores), ('store', address), offset, byte_register)
    for offset in range(length):
        address = source + offset
        if address not in result:
            return Result(result, tuple(stores), ('load', address), offset, byte_register)
        byte_register = result[address]
        address = p + 2 + offset
        if not store(address, byte_register):
            return Result(result, tuple(stores), ('store', address), offset, byte_register)
    return Result(result, tuple(stores), None, length, byte_register)
