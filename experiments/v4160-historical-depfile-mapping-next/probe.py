#!/usr/bin/env python3
"""Bounded diagnostic mapping of four pinned historical depfiles; not a replay."""
import hashlib
import json
import re
from pathlib import Path

LIVE = Path(__file__).resolve().parents[2]
SNAP = Path(r'C:\Users\locky\AppData\Local\Temp\tsl9-historical-639e1100217f4152b878d7ab7fd13734')
RESOURCE = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\lib\clang\18')
REL = Path('experiments/tsl9-event-word-table-integration/build/data-v1')
RECEIPT_PIN = '68cd7d86d0c7c834e3bb8e4b8d2c808597e8f236cf5e69ba996c5758d44fa32c'

def need(condition, message):
    if not condition: raise ValueError(message)

def digest(data): return hashlib.sha256(data).hexdigest()

def map_source(path, variant):
    need(variant in ('origin', 'curated'), 'unsupported variant')
    path = path.resolve()
    allowed = (LIVE / ('experiments' if variant == 'origin' else 'src')).resolve()
    need(path.is_relative_to(allowed), 'source outside original scope')
    target = (SNAP / path.relative_to(LIVE)).resolve()
    need(target.is_relative_to((SNAP / allowed.relative_to(LIVE)).resolve()), 'mapped source outside snapshot')
    return target

def main():
    receipt_bytes = (SNAP / REL / 'measurement.json').read_bytes()
    need(digest(receipt_bytes) == RECEIPT_PIN, 'receipt pin mismatch')
    receipt = json.loads(receipt_bytes)
    checks = []
    for mode in ('c', 'cpp'):
        for variant in ('origin', 'curated'):
            base = SNAP / REL / mode / variant
            row = receipt['modes'][mode][variant]
            artifacts = {}
            for name in ('unit.d', 'unit.o', 'compile.log'):
                data = (base / name).read_bytes(); pin = row['artifacts'][name]
                need(len(data) == pin['bytes'] and digest(data) == pin['sha256'], 'artifact pin '+name)
                artifacts[name] = data
            text = artifacts['unit.d'].decode('utf-8').replace('\r\n', '\n').replace('\\\n', ' ')
            target, sep, tail = text.partition(':')
            need(sep and target == 'unit.o', 'depfile target')
            paths = [Path(re.sub(r'\\(.)', r'\1', x)).resolve() for x in re.findall(r'(?:\\.|[^\s])+', tail)]
            need(paths, 'empty depfile')
            need(len(paths) == len(set(paths)), 'duplicate dependency')
            seen = {}
            for path in paths:
                if path.is_relative_to(RESOURCE.resolve()):
                    key = '${CLANG_RESOURCE}\\' + str(path.relative_to(RESOURCE.resolve()))
                    data = path.read_bytes()
                else:
                    mapped = map_source(path, variant)
                    data = path.read_bytes(); mapped_bytes = mapped.read_bytes()
                    need(data == mapped_bytes, 'mapped source bytes differ')
                    key = '${PROJECT_ROOT}\\' + str(path.relative_to(LIVE))
                need(key not in seen, 'duplicate dependency')
                seen[key] = digest(data)
            need(seen == row['dependencies'], 'dependency receipt mismatch')
            checks.append(mode+'/'+variant)
    try: map_source(LIVE / 'src/invalid.c', 'origin')
    except ValueError as exc: need(str(exc) == 'source outside original scope', 'wrong negative rejection')
    else: raise ValueError('accepted out-of-scope source')
    try: map_source(LIVE / 'src/invalid.c', 'unknown')
    except ValueError as exc: need(str(exc) == 'unsupported variant', 'wrong variant rejection')
    else: raise ValueError('accepted unknown variant')
    print(json.dumps({'status':'MAPPED_DEPFILES_ONLY','variants':checks,'artifact_pins_per_variant':3,'outside_scope_rejected':True}))

if __name__ == '__main__': main()
