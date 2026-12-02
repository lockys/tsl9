#!/usr/bin/env python3
"""Offline aggregate integration attempt; all changes are made in a private copy."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SRC = 'src/native/receive/state_leaf_reads.c'
LEAF = 'src/native/receive/state_leaf_a968_pic.c'
B3_LEAF = 'src/native/receive/state_leaf_b3e4_pic.c'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'

def digest(b):
    return hashlib.sha256(b).hexdigest()

def replace(path, old, new):
    b = path.read_bytes()
    old, new = old.encode(), new.encode()
    if b.count(old) != 1:
        raise ValueError('unexpected patch location: ' + str(path) + ': ' + repr(old))
    path.write_bytes(b.replace(old, new))

def invoke(cmd, cwd):
    return subprocess.run([str(x) for x in cmd], cwd=cwd, capture_output=True, text=True)

LEAF_SHA = '9011f780da9a96f71e486a46bfa89e0f92f3f93e2197c21d92a5760ccbb58200'
B3_SHA = '5a6c629e291bd2b19e054d6d5b977b984c3bbe9c217482ebe55121f7b1f21a69'
PAIR_SHA = 'b5709554ecc1fe0e530a0f506d396792244b0a87dd6a5acc25944077c6ca5642'
PAIR = {n: f'src/native/receive/state_leaf_{n}_pic.c' for n in ('b3ee', 'b3f8')}
GP = {n: f'src/native/receive/state_leaf_{n}_gp.c' for n in ('d190', 'f992')}
GP_SHA = '1edb57633bc992204eaadd2183a270dbbbae775ec3d63ea3c78c58752078fe3a'
D754 = 'src/native/receive/state_leaf_d754_gp.c'
D754_SHA = '006c12006fe3e77e5f57789c7a8eb7e2d378e6a61265ad9163924f091b9fba53'

def main():
    w = None
    created = False
    stage = 'arguments and input validation'
    try:
        p = argparse.ArgumentParser()
        p.add_argument('--tool-dir', required=True, type=Path)
        p.add_argument('--reference', required=True, type=Path)
        p.add_argument('--work', required=True, type=Path)
        a = p.parse_args()
        w = a.work.resolve()
        if w.parent != HERE or w.exists():
            raise SystemExit('work must be a new direct child')
        ref = a.reference.read_bytes()
        if len(ref) != 76800 or digest(ref) != SHA:
            raise SystemExit('reference size or SHA-256 mismatch')
        w.mkdir()
        created = True
        stage = 'tool provenance'
        tools = {}
        for name in ('clang', 'ld.lld', 'llvm-objcopy'):
            path = a.tool_dir.resolve() / (name + '.exe' if (a.tool_dir.resolve() / (name + '.exe')).is_file() else name)
            record = {'path': str(path)}
            try:
                record['sha256'] = digest(path.read_bytes())
            except Exception as exc:
                record['sha256_error'] = repr(exc)
            try:
                version = subprocess.run([str(path), '--version'], capture_output=True, text=True, errors='replace', timeout=30)
                record.update(version_returncode=version.returncode, version_stdout=version.stdout, version_stderr=version.stderr)
            except Exception as exc:
                record['version_error'] = repr(exc)
            tools[name] = record
        (w / 'tools.json').write_text(json.dumps(tools, indent=2), encoding='utf-8')
        stage = 'copy'
        tree = w / 'tree'
        for name in ('src', 'scripts', 'experiments/tsl9-tx-whole-inline'):
            shutil.copytree(ROOT / name, tree / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.bin', '*.elf', '*.o'))
        (w / 'reference.bin').write_bytes(ref)
        def guard():
            return invoke([sys.executable, '-B', '-c', "import runpy; runpy.run_path('scripts/source-build-support.py')['metadata']()"], tree)
        stage = 'copied guard'
        r = guard()
        if r.returncode:
            raise SystemExit('copied guard failed: ' + r.stderr)
        stage = 'prepare leaf and manifest'
        source = tree / SRC
        b = source.read_bytes()
        start, end = b'/* Original A968..A976 */', b'/* Original A976..A99A */'
        if b.count(start) != 1 or b.count(end) != 1 or b.index(start) >= b.index(end):
            raise ValueError('source markers')
        oldsha = digest(b)
        source.write_bytes(b[:b.index(start)] + b[b.index(end):])
        b = source.read_bytes()
        start = b'/* Original B3E4..B3EE */'
        end = b'/* Original B3EE'
        if b.count(start) != 1 or b.count(end) != 1 or b.index(start) >= b.index(end):
            raise ValueError('B3E4 source markers')
        source.write_bytes(b[:b.index(start)] + b[b.index(end):])
        b = source.read_bytes()
        start, end = b'/* Original B3EE..B3F8 */', b'/* Original C462..C472 */'
        if b.count(start) != 1 or b.count(end) != 1 or b.index(start) >= b.index(end):
            raise ValueError('B3EE/B3F8 source markers')
        source.write_bytes(b[:b.index(start)] + b[b.index(end):])
        for n in GP:
            b = source.read_bytes()
            start = f'/* Original {n.upper()}..'.encode()
            if b.count(start) != 1:
                raise ValueError('GP source marker ' + n)
            pos = b.index(start)
            end = b.find(b'/* Original ', pos + len(start))
            if end < 0:
                raise ValueError('GP end marker ' + n)
            source.write_bytes(b[:pos] + b[end:])
        b = source.read_bytes()
        start, end = b'/* Original D754..D75A */', b'/* Original DEE2..DEEC */'
        if b.count(start) != 1 or b.count(end) != 1 or b.index(start) >= b.index(end):
            raise ValueError('D754 source markers')
        source.write_bytes(b[:b.index(start)] + b[b.index(end):])
        d754 = (ROOT / 'experiments/v4160-d754-pure-c/leaf.c').read_bytes()
        if digest(d754) != D754_SHA:
            raise ValueError('D754 leaf snapshot SHA-256 mismatch')
        d754 = d754.replace(b'witness', b'd754_witness')
        d754 = d754.replace(b'get_d754_witness', b'tsl9_state_leaf_entry_d754')
        d754 = d754.replace(b'".leaf"', b'".leaf_d754"')
        (tree / D754).write_bytes(d754)
        gp_original = (ROOT / 'experiments/v4160-gp-leaf-pure-c-probe/leaf.c').read_bytes()
        if digest(gp_original) != GP_SHA:
            raise ValueError('GP leaf snapshot SHA-256 mismatch')
        gp_sources = {}
        for n, other, func in [('d190', 'f992', 'get_address'), ('f992', 'd190', 'read_byte')]:
            text = gp_original.decode('ascii')
            start = text.index('__attribute__((section(".leaf_' + other + '")')
            end = text.index('\n}', start) + 2
            text = text[:start] + text[end:]
            unused = 'extern volatile unsigned char load_witness VIS;\n' if n == 'd190' else 'extern unsigned char address_witness VIS;\n'
            if text.count(unused) != 1 or text.count(func + '(void)') != 1:
                raise ValueError('GP split mismatch ' + n)
            text = text.replace(unused, '').replace(func + '(void)', 'tsl9_state_leaf_entry_' + n + '(void)')
            text = '#ifdef __cplusplus\nextern "C" {\n#endif\n#define HIDDEN\n' + text + '\n#ifdef __cplusplus\n}\n#endif\n'
            gp_sources[n] = text.encode('ascii')
            (tree / GP[n]).write_bytes(gp_sources[n])
        pair = (ROOT / 'experiments/v4160-b3ee-b3f8-pure-c/leaf.c').read_bytes()
        if digest(pair) != PAIR_SHA:
            raise ValueError('B3EE/B3F8 leaf snapshot SHA-256 mismatch')
        pair_sources = {}
        for n, other in (('b3ee', 'b3f8'), ('b3f8', 'b3ee')):
            text = pair.decode('ascii')
            for line in (f'extern volatile uint16_t witness_{other} __attribute__((visibility("hidden")));\n',
                         f'uint32_t leaf_{other}(void) {{ return witness_{other}; }}\n'):
                if text.count(line) != 1:
                    raise ValueError('pair split mismatch')
                text = text.replace(line, '')
            old, new = f'leaf_{n}(void)', f'tsl9_state_leaf_entry_{n}(void)'
            if text.count(old) != 1:
                raise ValueError('pair rename mismatch')
            text = text.replace(old, new)
            pair_sources[n] = text.encode('ascii')
            (tree / PAIR[n]).write_bytes(pair_sources[n])
        b3 = (ROOT / 'experiments/v4160-b3e4-pure-c/leaf.c').read_bytes()
        if digest(b3) != B3_SHA:
            raise ValueError('B3E4 leaf snapshot SHA-256 mismatch: ' + digest(b3))
        b3 = b3.replace(b'state_byte', b'state_b3e4_byte').replace(b'leaf(void)', b'tsl9_state_leaf_entry_b3e4(void)')
        (tree / B3_LEAF).write_bytes(b3)
        leaf = (ROOT / 'experiments/v4160-a968-pic-split/leaf.c').read_bytes()
        if digest(leaf) != LEAF_SHA:
            raise ValueError('leaf snapshot SHA-256 mismatch: ' + digest(leaf))
        (tree / LEAF).write_bytes(leaf)
        manifest = tree / 'src/source-build-manifest.json'
        old_manifest = digest(manifest.read_bytes())
        data = json.loads(manifest.read_text(encoding='utf-8'))
        files = [x for x in data['files'] if x['destination'] == SRC]
        units = [x for x in data['native_units'] if x['curated_unit'] == SRC]
        if len(files) != 1 or len(units) != 1 or files[0]['sha256'] != oldsha:
            raise ValueError('source manifest entry')
        files[0]['sha256'] = digest(source.read_bytes())
        data['files'].append({'destination': LEAF, 'sha256': digest(leaf)})
        data['files'].append({'destination': B3_LEAF, 'sha256': digest(b3)})
        data['native_units'].append({'curated_unit': LEAF, 'name': 'state-leaf-a968-pic', 'profile': units[0]['profile']})
        data['native_units'].append({'curated_unit': B3_LEAF, 'name': 'state-leaf-b3e4-pic', 'profile': units[0]['profile']})
        for n in PAIR:
            data['files'].append({'destination': PAIR[n], 'sha256': digest(pair_sources[n])})
            data['native_units'].append({'curated_unit': PAIR[n], 'name': f'state-leaf-{n}-pic', 'profile': units[0]['profile']})
        for n in GP:
            data['files'].append({'destination': GP[n], 'sha256': digest(gp_sources[n])})
            data['native_units'].append({'curated_unit': GP[n], 'name': f'state-leaf-{n}-gp', 'profile': units[0]['profile']})
        data['files'].append({'destination': D754, 'sha256': digest(d754)})
        data['native_units'].append({'curated_unit': D754, 'name': 'state-leaf-d754-gp', 'profile': units[0]['profile']})
        manifest.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
        support = tree / 'scripts/source-build-support.py'
        replace(support, old_manifest, digest(manifest.read_bytes()))
        replace(support, 'len(files) != 173', 'len(files) != 180')
        replace(support, "len(data['native_units']) != 125", "len(data['native_units']) != 132")
        replace(support, "return [tools['clang'], *_manifest['code_profiles'][unit['profile']][mode], '-c'", "return [tools['clang'], *_manifest['code_profiles'][unit['profile']][mode], *(['-fpic'] if unit['curated_unit'] in ('" + LEAF + "', '" + B3_LEAF + "', '" + PAIR['b3ee'] + "', '" + PAIR['b3f8'] + "') else []), '-c'")
        replace(support, "else []), '-c'", "else (['-fno-pic', '-Oz', '-mrelax'] if unit['curated_unit'] in " + repr(tuple(GP.values()) + (D754,)) + " else [])), '-c'")
        aggregate = tree / 'scripts/verify-source-aggregate.py'
        replace(aggregate, 'if len(objects) != 140:', 'if len(objects) != 147:')
        replace(aggregate, "helpers = {'ml_port_read8'", "expected.update(('state_byte', 'state_b3e4_byte', 'witness_b3ee', 'witness_b3f8', 'load_witness', 'address_witness', 'd754_witness'))\nhelpers = {'ml_port_read8'")
        stage = 'updated guard'
        r = guard()
        if r.returncode:
            raise SystemExit('updated guard failed: ' + r.stderr)
        stage = 'negative guard checks'
        checks = {}
        for name, path, message in [('source', source, 'Source hash changed'), ('leaf', tree / LEAF, 'Source hash changed'), ('b3_leaf', tree / B3_LEAF, 'Source hash changed'), ('b3ee_leaf', tree / PAIR['b3ee'], 'Source hash changed'), ('b3f8_leaf', tree / PAIR['b3f8'], 'Source hash changed'), ('gp_d190', tree / GP['d190'], 'Source hash changed'), ('gp_f992', tree / GP['f992'], 'Source hash changed'), ('d754', tree / D754, 'Source hash changed'), ('manifest', manifest, 'Pinned source build manifest changed')]:
            original = path.read_bytes()
            try:
                path.write_bytes(original + b'\n')
                r = guard()
                checks[name] = r.returncode != 0 and message in r.stderr
            finally:
                path.write_bytes(original)
        extra = tree / 'src/_negative.c'
        try:
            extra.write_text('/* negative */\n')
            r = guard()
            checks['inventory'] = r.returncode != 0 and 'Source inventory changed' in r.stderr
        finally:
            extra.unlink()
        checks['restored'] = guard().returncode == 0
        (w / 'guard-checks.json').write_text(json.dumps(checks, indent=2), encoding='utf-8')
        if not all(checks.values()):
            raise ValueError('negative guard failed')
        stage = 'aggregate'
        r = None
        with tempfile.TemporaryDirectory(prefix='a968-aggregate-') as temp:
            out = Path(temp) / 'out'
            cmd = [sys.executable, '-B', tree / 'scripts/verify-source-aggregate.py', '--tool-dir', a.tool_dir.resolve(), '--out', out, '--compact-map', '--source-tx']
            r = invoke(cmd, tree)
            if out.exists():
                shutil.copytree(out, w / 'aggregate')
            result = {'command': list(map(str, cmd)), 'returncode': r.returncode, 'stdout': r.stdout, 'stderr': r.stderr, 'reference_sha256': SHA, 'source_sha256': digest(source.read_bytes()), 'leaf_sha256': digest(leaf), 'manifest_sha256': digest(manifest.read_bytes())}
            (w / 'attempt.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
            print(json.dumps(result, indent=2))
            if r.returncode:
                raise SystemExit(r.returncode)
        stage = 'incomplete audit'
        raise SystemExit('aggregate built, but section/relocation and full image validation not implemented')
    except BaseException as exc:
        if created:
            receipt = {'stage': stage, 'error_type': type(exc).__name__, 'error': str(exc)}
            if stage == 'aggregate' and r is not None:
                receipt.update(returncode=r.returncode, stdout=r.stdout, stderr=r.stderr)
            try:
                (w / 'failure.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
            except Exception as receipt_error:
                print('Could not write failure receipt: ' + repr(receipt_error), file=sys.stderr)
        raise

if __name__ == '__main__':
    main()
