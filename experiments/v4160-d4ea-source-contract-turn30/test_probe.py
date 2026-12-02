import probe


def rejected(fn, data, reason):
    try:
        fn(data)
    except ValueError as exc:
        if str(exc) == reason:
            return
        raise RuntimeError('wrong rejection: ' + str(exc))
    raise RuntimeError('mutation accepted: ' + reason)


def main():
    before = probe.snapshot(); probe.pins(before); probe.analyze(before)
    for old, new in [(b'1412u', b'1413u'), (b'volatile uint16_t', b'volatile uint32_t'), (b'CALL_PORT("ret");\n    __builtin_unreachable();', b'CALL_PORT("nop");\n    __builtin_unreachable();')]:
        mutated = dict(before)
        block = probe.BLOCK.replace(old, new, 1)
        if block == probe.BLOCK: raise RuntimeError('mutation not applied')
        mutated[probe.SRC] = before[probe.SRC].replace(probe.BLOCK, block, 1)
        rejected(probe.analyze, mutated, 'd4ea definition mismatch')
        rejected(probe.pins, mutated, 'pin mismatch: ' + probe.SRC)
    mutated = dict(before); raw=bytearray(before[probe.BIN]); raw[0x54ea] ^= 1; mutated[probe.BIN]=bytes(raw)
    rejected(probe.analyze, mutated, 'binary window mismatch')
    rejected(probe.pins, mutated, 'pin mismatch: ' + probe.BIN)
    if probe.snapshot()!=before: raise RuntimeError('inputs changed')
    print('mutation rejection and pre/post: OK')

if __name__ == '__main__': main()
