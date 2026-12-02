#!/usr/bin/env python3
"""Offline selected-window diagnostic using raw-BIN-decoded external witnesses."""
import argparse
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import types

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REFERENCE = ROOT / 'experiments/v4160-b0b0-combined-reference-link/verify.py'
REFERENCE_SHA = '31dd22ea5252bdbc3b631a32a94a297cd0ef0d1cc77fb67a49f10f6be3fddf3c'
DECODER = ROOT / 'experiments/v4160-record-helper-reference-targets/verify.py'
DECODER_SHA = '53da1b9827c055d9c0f4e078aa26bab279146c659868a797f925a36b58b99b65'
STRICT_SHA = 'b064147def4b10a016108c834174720572708a9ac11941863c32502827cfb1c1'
EXTERNAL = frozenset('''tsl9_callback_external_9124 tsl9_callback_provider_entry_13d48 tsl9_callback_table_entry_90b0 tsl9_feature_external_82a8 tsl9_feature_external_f1c2 tsl9_output_builder_provider_d810 tsl9_record_dispatch_provider_1811a tsl9_record_helpers_provider_1a430 tsl9_record_helpers_provider_1a454 tsl9_record_helpers_provider_1a478 tsl9_record_helpers_provider_a3cc tsl9_record_helpers_provider_bd46 tsl9_record_helpers_provider_bd50 tsl9_record_helpers_provider_edf2 tsl9_record_helpers_provider_ee30 tsl9_record_helpers_provider_ee9a tsl9_record_helpers_provider_eee0 tsl9_rom_driver_external_9792'''.split())


def need(ok, message):
    if not ok:
        raise ValueError(message)


def load_pinned(path, sha, name):
    data = path.read_bytes()
    need(hashlib.sha256(data).hexdigest() == sha, name + ' SHA-256 mismatch')
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module


def decoded_witness(result, spec_witness, external=EXTERNAL):
    """Compare old assumptions, but return exclusively decoded addresses plus destination."""
    need(type(external) is frozenset and len(external) == 18 and 'destination' not in external,
         'external inventory or destination collision')
    need(type(result) is dict and result.get('passed') is True, 'decoder did not pass')
    targets = result.get('external_targets')
    need(type(targets) is dict and set(targets) == external, 'decoded target inventory mismatch')
    need(type(spec_witness) is dict and set(spec_witness) == external | {'destination'},
         'spec witness inventory mismatch')
    decoded = {}
    for name in external:
        item = targets[name]
        need(type(item) is dict, 'invalid decoded target: ' + name)
        addr = item.get('address')
        need(type(addr) is int and 0 <= addr <= 0xffffffff, 'invalid decoded address: ' + name)
        old = spec_witness[name]
        need(type(old) is int and addr == old, 'spec/decoded mismatch: ' + name)
        decoded[name] = addr
    dest = spec_witness['destination']
    need(type(dest) is int and 0 <= dest <= 0xffffffff, 'invalid destination')
    decoded['destination'] = dest
    need(len(set(decoded.values())) == 19, 'duplicate witness address')
    return decoded


def run(clang, lld):
    # Do not execute even a single byte of the historical replay if its identity differs.
    ref = load_pinned(REFERENCE, REFERENCE_SHA, 'reference_link')
    decoder = load_pinned(DECODER, DECODER_SHA, 'reference_targets')
    need(ref.EXTERNAL == EXTERNAL and ref.STRICT_SHA == STRICT_SHA, 'reference identities differ')
    strict = load_pinned(ref.STRICT, STRICT_SHA, 'strict')
    q = strict.load(strict.PARTIAL, strict.PARTIAL_SHA, 'partial')
    layout = strict.load(strict.LAYOUT, strict.LAYOUT_SHA, 'layout')
    p = q.load_previous()
    # Verify all local guard code before launching any compiler/linker. It will be
    # loaded from freshly checked bytes again by the original compare machinery.
    q.checked(q.COMMENT_GUARD.read_bytes(), q.COMMENT_GUARD_SHA, 'comment guard')
    p.checked(p.RELA_GUARD.read_bytes(), p.RELA_GUARD_SHA, 'RELA guard')
    q.tool(clang, q.CLANG_SHA); q.tool(lld, q.LLD_SHA)
    src = (ROOT / p.SOURCE).read_bytes()
    unit = p.manifest_check(layout.parse_spec(p.MANIFEST.read_bytes()), src, (ROOT / p.ORIGIN).read_bytes())
    split = p.split(src)
    leaf = q.checked(q.LEAF.read_bytes(), q.LEAF_SHA, 'leaf')
    # One snapshot of each input is passed to both independent validators.
    spec_data, image = layout.SPEC_PATH.read_bytes(), layout.BIN_PATH.read_bytes()
    result = decoder.verify(spec_data, image)
    layout.verify(spec_data, src, image)
    spec = decoder.parse_spec(spec_data)
    regions = layout.validate_windows(spec['regions'], image, layout.BASE)
    need(len(regions) == 68 and sum(r['bytes'] for r in regions) == 910, 'window inventory mismatch')
    names = set(layout.source_inventory(src, regions))
    # The old function independently computes destination from b0b0 BIN bytes;
    # its 18 spec values are only a cross-check, never used as output addresses.
    old_witness = ref.witnesses(spec, image, layout.BASE)
    witness = decoded_witness(result, old_witness)
    flags = p.load_pinned(p.FLAGS_SCRIPT, p.FLAGS_SHA, 'flags').flags
    pinned_reader = p.load_pinned(p.PARSER, p.PARSER_SHA, 'reader').ELF
    reader = lambda path: ref.parse_elf(pinned_reader, path)
    print('18 external values decoded from pinned BIN; old spec-derived values checked only. '
          'destination separately decoded from b0b0.', flush=True)
    print('Note: the unmodified historical run_mode prints its old spec-assumption message; '
          'this invocation passes decoded witnesses instead.', flush=True)
    with tempfile.TemporaryDirectory(prefix='.decoded-reference-', dir=HERE) as tmp:
        root = Path(tmp)
        env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'PATH') if k in os.environ}
        env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        failed = ref.run_modes(lambda mode: ref.run_mode(mode, root, env, q, strict, p, reader,
            flags, unit, src, split, leaf, names, regions, image, layout.BASE, witness, clang, lld))
    print('Temporary files cleaned; reference-only, no firmware/ABI equivalence.', flush=True)
    need(not failed, 'one or more modes failed')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--clang', required=True, type=Path)
    ap.add_argument('--lld', required=True, type=Path)
    args = ap.parse_args()
    try:
        run(args.clang, args.lld)
    except (OSError, ValueError, KeyError, TypeError, IndexError, UnicodeError, struct.error, subprocess.TimeoutExpired) as exc:
        print('FAIL: ' + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
