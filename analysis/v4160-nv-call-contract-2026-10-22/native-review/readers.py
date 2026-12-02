"""Portable access to immutable original/native field readers, without replay verdicts."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
PRIOR_SEAL = '5c181678de6496edf38ba409dadb4bc93fdd520bd870c36073db2c08397683f4'


def need(value, why):
    if not value:
        raise ValueError(why)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def locate(root, name):
    path = root / name
    if name.startswith('analysis/') and not path.exists():
        path = root / ('apk-analysis/tsl9-' + name.removeprefix('analysis/'))
    elif name.startswith('apk-analysis/tsl9-') and not path.exists():
        path = root / ('analysis/' + name.removeprefix('apk-analysis/tsl9-'))
    return path


def module(path):
    spec = importlib.util.spec_from_file_location('nv_call_' + path.parent.name + path.stem, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def context(root):
    prior = locate(root, 'analysis/v4160-nv-write-2026-10-22/native-review')
    need(sha(prior / 'seal.json') == PRIOR_SEAL, 'Immutable prior independent native source review')
    frozen = read(prior / 'seal.json')
    for name, pin in frozen['members'].items():
        need(sha(prior / name) == pin, 'Immutable prior independent member ' + name)
    for name, pin in frozen['external_inputs'].items():
        need(sha(locate(root, name)) == pin, 'Immutable prior independent input ' + name)
    source = module(prior / 'source.py')
    typed = module(prior / 'native_fields.py')
    native = module(locate(root, 'analysis/v4160-adc-config-2026-10-22/model-review/native.py'))
    reader, (old, fields, llvm, ctx) = native.context(root)
    fields, llvm, ctx = typed.attach(root, source, fields, llvm, ctx)
    return reader, fields, llvm, ctx, module(prior / 'ir.py')


def normalized_ir(text):
    source_ids = set(re.findall(r'!srcloc !(\d+)', text))
    lines = []
    for line in text.splitlines():
        if line.startswith(('; ModuleID =', 'source_filename =')):
            continue
        definition = re.match(r'!(\d+)\s*=\s*(.*)', line)
        if definition and definition[1] in source_ids:
            need(re.fullmatch(r'!\{i64 \d+\}', definition[2]) is not None, 'Only scalar source-location metadata is normalized')
            continue
        lines.append(re.sub(r', !srcloc !\d+', '', line))
    return '\n'.join(lines).strip() + '\n'
