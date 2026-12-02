import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest import mock

script = Path(__file__).with_name('observe.py')
spec = importlib.util.spec_from_file_location('observe', script)
observe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observe)

assert observe.parse_depfile('unit.o: C:/cash$$box/a\\ b.c C:/cash$$box/stdint.h') == ('unit.o', ['C:/cash$box/a b.c', 'C:/cash$box/stdint.h'])
assert observe.trace_path('\\\\server\\share\\file') == '//server/share/file'
assert observe.trace_path('\\server\\share\\file') == '/server/share/file'
for text in ('unit.o: a$b', 'unit.o: a$', 'unit.o: a\\$b', 'unit.o: a\\q'):
    try:
        observe.parse_depfile(text)
    except ValueError:
        pass
    else:
        raise RuntimeError('accepted malformed dependency: ' + text)

# All compiler writes are under the test's private parent, including -O and controls.
with tempfile.TemporaryDirectory(prefix='pilot parent $ ') as parent:
    for optimized in (False, True):
        for negative in (None, 'hosted', 'missing-header', 'foreign-dep', 'environment'):
            env = os.environ.copy()
            env.update(TEMP=parent, TMP=parent, TMPDIR=parent)
            cmd = [sys.executable, '-B'] + (['-O'] if optimized else []) + [str(script)]
            if negative == 'environment':
                env['CPATH'] = 'injected'
            elif negative:
                cmd += ['--negative', negative]
            proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=180)
            report = json.loads(proc.stdout)
            if proc.returncode != 1 or report['passed']:
                raise RuntimeError((negative, proc.returncode, report))
            if negative:
                if report['source_preprocess_checks_passed'] or report['fresh_objects_built'] or 'error' not in report:
                    raise RuntimeError((negative, report))
            else:
                if not report['source_preprocess_checks_passed'] or not report['fresh_objects_built'] or 'error' in report:
                    raise RuntimeError(report.get('error'))
                for mode in ('c', 'cpp'):
                    compile_result = report['modes'][mode]['compile']
                    if compile_result['exit'] != 0 or not isinstance(compile_result['matches_historical_object'], bool):
                        raise RuntimeError(compile_result)
                    for flag in ('-c', '-nostdinc', '-isystem', '-o', '-MF'):
                        if flag not in compile_result['argv']:
                            raise RuntimeError(compile_result['argv'])
            print('optimized' if optimized else 'normal', negative or 'positive', 'ok')

    real_tempdir = tempfile.TemporaryDirectory
    real_run = subprocess.run
    def private_tempdir(*args, **kwargs):
        kwargs['dir'] = parent
        return real_tempdir(*args, **kwargs)
    def fail_compile(cmd, **kwargs):
        if '-c' in cmd:
            return subprocess.CompletedProcess(cmd, 1, b'', b'compile sentinel')
        return real_run(cmd, **kwargs)
    with mock.patch.object(observe.tempfile, 'TemporaryDirectory', side_effect=private_tempdir), mock.patch.object(observe.subprocess, 'run', side_effect=fail_compile):
        report = observe.run()
    if not report['source_preprocess_checks_passed'] or report['fresh_objects_built'] or 'compile sentinel' not in report.get('error', '') or report['modes']['c']['compile']['stderr'] != 'compile sentinel':
        raise RuntimeError(report)

    # Corrupt exactly the final snapshot or post-input read, after both real compiles.
    read_bytes = Path.read_bytes
    for failure, expected in (('temp-source', 'snapshot changed'), ('post-source', 'input changed during observation')):
        compiles = []
        injected = []
        affected_reads = []
        def track_compile(cmd, **kwargs):
            result = real_run(cmd, **kwargs)
            if '-c' in cmd:
                compiles.append(cmd)
            return result
        def corrupt_final_read(path):
            data = read_bytes(path)
            affected = (path.name == 'unit.c' and path.parent.name.startswith('tsl9-preprocess-')) if failure == 'temp-source' else path == observe.SOURCE
            if len(compiles) == 2 and affected and not injected:
                affected_reads.append(path)
                # The first temp-source read is the C++ compile's snapshot_post;
                # inject into the subsequent final snapshot verification instead.
                if failure != 'temp-source' or len(affected_reads) == 2:
                    injected.append(path)
                    return data + b' changed'
            return data
        with mock.patch.object(observe.tempfile, 'TemporaryDirectory', side_effect=private_tempdir), mock.patch.object(observe.subprocess, 'run', side_effect=track_compile), mock.patch.object(Path, 'read_bytes', corrupt_final_read):
            report = observe.run()
        if len(compiles) != 2 or not injected or report.get('error') != expected or report['fresh_objects_built']:
            raise RuntimeError((failure, len(compiles), injected, report))

    # Alter each actual historical object in an isolated copy, never the repository.
    historical_dir = Path('experiments/tsl9-feature-state-records/build/native-v1')
    for mode in ('c', 'cpp'):
        with real_tempdir(dir=parent) as injected_root:
            root = Path(injected_root)
            for item in ('c', 'cpp'):
                relative = historical_dir / item / 'unit.o'
                destination = root / relative
                destination.parent.mkdir(parents=True)
                data = (observe.ROOT / relative).read_bytes()
                destination.write_bytes(data + (b' changed' if item == mode else b''))
            with mock.patch.object(observe, 'ROOT', root), mock.patch.object(observe.subprocess, 'run') as execute:
                report = observe.run()
            if report.get('error') != 'pinned input mismatch' or report['fresh_objects_built'] or execute.called:
                raise RuntimeError((mode, report))

# Pinned inputs must be rejected before JSON or compiler execution.
read_bytes = Path.read_bytes
for name in ('SOURCE', 'BASELINE', 'CURATED', 'RECEIPT', 'CLANG', 'HEADER'):
    changed = getattr(observe, name)
    def mutated(path, _changed=changed):
        data = read_bytes(path)
        return data + b' ' if path == _changed else data
    with mock.patch.object(Path, 'read_bytes', mutated), mock.patch.object(observe.json, 'loads') as parse, mock.patch.object(observe.subprocess, 'run') as execute:
        report = observe.run()
    if report['passed'] or report['fresh_objects_built'] or parse.called or execute.called:
        raise RuntimeError((name, report))
