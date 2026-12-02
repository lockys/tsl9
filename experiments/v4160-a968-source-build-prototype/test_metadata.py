#!/usr/bin/env python3
"""Exercise the copied verifier on a disposable sibling tree only."""
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
from unittest.mock import patch

RUN = Path(__file__).resolve().parent
BASE = RUN / 'tree'


def verifier(tree):
    return runpy.run_path(str(tree / 'scripts/verify-curated-source.py'))['metadata']


def rejected(call, reason):
    try:
        call()
    except ValueError as exc:
        if type(exc) is not ValueError or str(exc) != reason:
            raise AssertionError(f'expected ValueError({reason!r}), got {exc!r}') from exc
        print('PASS rejected:', reason)
    else:
        raise AssertionError('accepted: ' + reason)


def main():
    with tempfile.TemporaryDirectory(dir=RUN, prefix='test-') as tmp:
        tree = Path(tmp)
        shutil.copytree(BASE, tree, dirs_exist_ok=True)
        metadata = verifier(tree)
        with patch('subprocess.run', side_effect=AssertionError('replay invoked compiler')):
            metadata(mode='replay')
        print('PASS replay metadata does not invoke compiler')
        rejected(lambda: metadata(mode='unknown'), 'Unknown metadata mode')
        # Exercise the CLI dispatch as well as metadata: the existing object audit
        # and receipt equality still run, with the compiler unavailable.
        namespace = metadata.__globals__
        receipt = tree / 'replay-test.json'
        receipt.write_text(json.dumps({'artifacts': ['retained'], 'results': ['audited']}))
        with patch('subprocess.run', side_effect=AssertionError('replay invoked compiler')), \
             patch.object(sys, 'argv', ['verify-curated-source.py', '--replay', str(receipt)]), \
             patch.dict(namespace, {'inventory': lambda base: ['retained'],
                                    'audit': lambda base, record, manifest: ['audited']}):
            namespace['main']()
            receipt.write_text(json.dumps({'artifacts': ['retained'], 'results': ['different']}))
            rejected(namespace['main'], 'Read-only replay equality')
        receipt.unlink()
        # Invalid CLI arguments take precedence over metadata and any compiler.
        with patch.object(sys, 'argv', ['verify-curated-source.py', '--build-root', 'unused']), \
             patch('subprocess.run', side_effect=AssertionError('invalid CLI invoked compiler')) as compiler:
            rejected(namespace['main'], '--build-root requires --tool-dir')
            if compiler.called:
                raise AssertionError('invalid CLI invoked compiler')
            with patch.dict(namespace, {'metadata': lambda **kwargs: (_ for _ in ()).throw(AssertionError('invalid CLI invoked metadata'))}):
                rejected(namespace['main'], '--build-root requires --tool-dir')
        import subprocess
        with patch('subprocess.run', wraps=subprocess.run) as compiler:
            manifest = metadata(mode='full')
        calls = compiler.call_args_list
        jobs = [(Path(call.args[0][-3]).stem, next((arg for arg in call.args[0] if arg in ('-std=c11', '-std=c++17')), None)) for call in calls]
        if len(jobs) != 6 or set(jobs) != {(name, std) for name in ('original', 'derived', 'split') for std in ('-std=c11', '-std=c++17')}:
            raise AssertionError(f'expected six original/derived/curated C/C++ compilations: {jobs!r}')
        print('PASS full metadata compiles all three variants in C/C++')
        print('PASS actual metadata:', len(manifest['files']), 'records,', len(manifest['native_units']), 'units')
        files = {
            'original': (tree / 'experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c', 'A968 original pinned'),
            'derived': (tree / 'experiments/a968-derived/derived-origin.c', 'derived origin must be exact replay'),
            'curated': (tree / 'src/native/receive/state_leaf_reads.c', 'curated must be exact derived origin'),
            'schema': (tree / 'experiments/a968-derived/schema.json', 'schema differs from pinned original record or authorized provenance'),
        }
        for label, (path, reason) in files.items():
            before = path.read_bytes()
            try:
                if label == 'schema':
                    doc = json.loads(before)
                    doc['provenance']['new'] = 'tampered'
                    path.write_bytes(json.dumps(doc).encode())
                else:
                    path.write_bytes(before + b'\n/* mutation */\n')
                rejected(metadata, reason)
                rejected(lambda: metadata(mode='replay'), reason)
            finally:
                path.write_bytes(before)
        schema_path = files['schema'][0]
        before = schema_path.read_bytes()
        try:
            schema_path.write_bytes(b'{"schema":"a","schema":"b"}')
            rejected(metadata, 'Duplicate JSON key: schema')
            schema_path.write_bytes(json.dumps({**json.loads(before), 'extra': True}).encode())
            rejected(metadata, 'schema differs from pinned original record or authorized provenance')
        finally:
            schema_path.write_bytes(before)

        mp = tree / 'src/source-manifest.json'
        original_manifest = mp.read_bytes()
        doc = json.loads(original_manifest)
        item = next(x for x in doc['files'] if x['destination'] == 'src/native/init_mask/init_mask.c')
        origin, dest = tree / item['origin'], tree / item['destination']
        original_origin, original_dest = origin.read_bytes(), dest.read_bytes()
        try:
            origin.write_bytes(original_origin + b'\n/* synchronized mutation */\n')
            dest.write_bytes(original_dest + b'\n/* synchronized mutation */\n')
            item['origin_sha256'] = hashlib.sha256(origin.read_bytes()).hexdigest()
            item['sha256'] = hashlib.sha256(dest.read_bytes()).hexdigest()
            mp.write_bytes(json.dumps(doc).encode())
            rejected(metadata, 'Pinned source manifest')
        finally:
            origin.write_bytes(original_origin)
            dest.write_bytes(original_dest)
            mp.write_bytes(original_manifest)

        # Pin is intentionally overridden only in memory to reach strict parsing;
        # production always rejects modified bytes before parsing.
        duplicate = original_manifest.replace(b'"destination":', b'"destination":"duplicate", "destination":', 1)
        try:
            mp.write_bytes(duplicate)
            rejected(metadata, 'Pinned source manifest')
            old_pin = metadata.__globals__['MANIFEST_SHA']
            metadata.__globals__['MANIFEST_SHA'] = hashlib.sha256(duplicate).hexdigest()
            try:
                rejected(metadata, 'Duplicate JSON key: destination')
            finally:
                metadata.__globals__['MANIFEST_SHA'] = old_pin
        finally:
            mp.write_bytes(original_manifest)

        # Identical bytes outside src must not make an escaping destination valid.
        dest = files['curated'][0]
        original_dest = dest.read_bytes()
        outside = tree / 'experiments/a968-identical-bytes'
        outside.write_bytes(original_dest)
        dest.unlink()
        try:
            try:
                dest.symlink_to(outside)
            except OSError as exc:
                # Windows may deny symlink creation. Simulate only this resolve result,
                # retaining a real identical destination for inventory and reading.
                print('NOTE symlink unavailable; simulating Path.resolve:', exc)
                dest.write_bytes(original_dest)
                real_resolve = Path.resolve
                def resolve(path, *args, **kwargs):
                    return outside if path == dest else real_resolve(path, *args, **kwargs)
                with patch.object(Path, 'resolve', resolve):
                    rejected(metadata, 'Bounded source paths')
            else:
                rejected(metadata, 'Bounded source paths')
        finally:
            dest.unlink()
            dest.write_bytes(original_dest)
            outside.unlink()
        metadata()
        print('PASS restored metadata')


if __name__ == '__main__':
    main()
