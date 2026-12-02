"""Experimental synthetic-only ordered addrsig projection; real run is disabled."""
import hashlib
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'probe': ('experiments/v4160-105c4-addrsig-remap-next/probe.py', '2d2694fe76a4bf82c6e647b776fc47ffce17e4b064ad846bcd9ed5f9314dc529'),
    'adapter': ('experiments/v4160-105c4-addrsig-strict-local/adapter.py', 'd5e4c8f8ca5fa7f2055ca6e541b6e79d64828e51d12f5ea75af6228c2f3434d2'),
    'oracle': ('experiments/v4160-105c4-r2-addrsig-oracle-local/oracle.py', '512a7b43dfde25a56b55c5452e31f23d05a74ed774576e49b1292ae34fc5bb1b'),
    'capture': ('experiments/v4160-105c4-real-oracle-capture-next/capture.py', '71bb262d1d7a59eb2dacfeb1ed046eae1381aed96846366107a87b09a5f09084'),
}

def checked_bytes(name):
    path, expected = PINS[name]
    data = (ROOT / path).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(name + ' pin mismatch')
    return data

def load(name):
    path = ROOT / PINS[name][0]
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(checked_bytes(name), str(path), 'exec'), module.__dict__)
    return module

def strict_projection(data, probe, adapter):
    parsed = probe.inspect(data)
    if parsed['sha256'] != hashlib.sha256(data).hexdigest():
        raise ValueError('object digest mismatch')
    result = []
    for _, table, index, metadata in adapter.identities(parsed):
        name, value, size, bind, typ, other, shndx, _section = metadata
        result.append((table, index, name.encode('utf-8').hex(), value, size, (bind << 4) | typ, other, shndx))
    return tuple(result)

def oracle_projection(parsed):
    table = parsed['symtab_index']
    result = []
    for entry in parsed['entries']:
        index = entry['index']
        s = parsed['symbols'][index]
        result.append((table, index, s['name_hex'], s['value'], s['size'], s['info'], s['other'], s['shndx']))
    return tuple(result)

def compare_synthetic(data):
    """Decode locally, without r2: useful for tests, never evidence of r2 agreement."""
    probe, adapter, oracle = (load(n) for n in ('probe', 'adapter', 'oracle'))
    left = strict_projection(data, probe, adapter)
    right = oracle_projection(oracle.decode(data))
    for name in PINS:
        checked_bytes(name)
    if left != right:
        raise ValueError('projection mismatch')
    return left

if __name__ == '__main__':
    raise SystemExit('INCOMPLETE_FAIL_CLOSED: safe one-shot r2 lifecycle not implemented; no real capture performed')
